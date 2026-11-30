"""M2. Rule-based siting baseline ("flat, open, near a line"), as pre-registered in FOLLOWUP2.md.

Feature extraction has two parts that run where the data can be reached:
  * slope_at_points  - Earth Engine (USGS 3DEP 10 m), run in Colab;
  * fetch_national_lines + line_distance - HIFLD lines via ArcGIS, run in Colab (the sandbox cannot reach ArcGIS).
Results are moved out of Colab as a compact base64(gzip(int array)) string ordered by pid (`pack` / `unpack`),
then saved to results/paper/m2_rule_features.csv. Model scoring (no Earth Engine) is in `evaluate`.
"""
import base64, gzip, json, time
import numpy as np, pandas as pd
from . import config as C

OPEN_LAND = [20, 30, 40, 60]
SLOPE_MAX_DEG = 5.0
LINE_MAX_KM = 2.0
NOT_OPERATING = {"NOT IN SERVICE", "OUT OF SERVICE", "INACTIVE", "PROPOSED", "UNDER CONSTRUCTION", "RETIRED", "DECOMMISSIONED"}  # = grid.py
LINES_FS = "https://services1.arcgis.com/Hp6G80Pky0om7QvQ/arcgis/rest/services/Electric_Power_Transmission_Lines/FeatureServer/0"
MISSING = -1  # sentinel for "no value" in packed integer arrays


# ---------- transport out of Colab ----------
# Used on 30 Nov 2026 for the line distances: uint16 in 20 m units (cap 65534 = 1310.68 km; 65535 = missing),
# lzma preset 9, base85. The strings were read from the notebook output and their md5 checked on both sides.
UNIT_M, CAP, MISSING_U16 = 20, 65534, 65535


def pack_km(series, n_pid):
    """series: km indexed by pid -> base85(lzma(uint16[n_pid])) in 20 m units, capped at CAP."""
    import lzma
    a = np.full(n_pid, MISSING_U16, dtype=np.uint16)
    v = np.minimum(np.round(series.values * 1000 / UNIT_M), CAP).astype(np.uint16)
    a[series.index.values] = v
    return base64.b85encode(lzma.compress(a.tobytes(), preset=9)).decode()


def unpack_km(s):
    """Inverse of pack_km; returns (km array indexed by pid, boolean array 'value is at the cap')."""
    import lzma
    a = np.frombuffer(lzma.decompress(base64.b85decode(s)), dtype=np.uint16)
    km = a.astype(float) * UNIT_M / 1000
    km[a == MISSING_U16] = np.nan
    return km, a == CAP


# ---------- Earth Engine: slope ----------
def slope_at_points(pts, batch=2000):
    """Slope in degrees from USGS 3DEP 10 m at each point; NaN where 3DEP has no value."""
    import ee
    slope = ee.Terrain.slope(ee.Image("USGS/3DEP/10m")).rename("slope")
    out = {}
    for i in range(0, len(pts), batch):
        b = pts.iloc[i:i + batch]
        fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]), {"pid": int(r.pid)})
                                   for r in b.itertuples()])
        got = slope.sampleRegions(collection=fc, scale=10, geometries=False).getInfo()["features"]
        for f in got:
            out[f["properties"]["pid"]] = f["properties"].get("slope")
        print("slope batch", i // batch, "returned", len(got), "of", len(b), flush=True)
    return pd.Series([out.get(p, np.nan) for p in pts.pid], index=pts.pid.values, name="slope_deg", dtype=float)


# ---------- lines ----------
def fetch_national_lines(page=2000):
    import requests
    feats, off = [], 0
    while True:
        j = requests.get(LINES_FS + "/query", timeout=180, params={
            "where": "1=1", "outFields": "ID,STATUS,VOLTAGE,VOLT_CLASS", "outSR": 4326, "f": "geojson",
            "resultOffset": off, "resultRecordCount": page, "geometryPrecision": 5}).json()
        got = j.get("features", [])
        feats += got; off += len(got)
        if not got or (len(got) < page and not j.get("exceededTransferLimit")):
            break
    return {"type": "FeatureCollection", "source": LINES_FS, "retrieved": time.strftime("%Y-%m-%d"), "features": feats}


def operating(props):
    return str(props.get("STATUS", "")).upper() not in NOT_OPERATING


def line_distance(pts, lines_gj, min_kv=None):
    """Distance in km from each point to the nearest operating line (EPSG:5070); optional voltage floor."""
    import geopandas as gpd
    fs = [f for f in lines_gj["features"] if f.get("geometry") and operating(f["properties"])]
    if min_kv is not None:
        fs = [f for f in fs if (f["properties"].get("VOLTAGE") or -1) >= min_kv]
    lg = gpd.GeoDataFrame.from_features(fs, crs=4326).to_crs(C.EQUAL_AREA_CRS)[["geometry"]]
    pg = gpd.GeoDataFrame(pts[["pid"]].copy(), geometry=gpd.points_from_xy(pts.lon, pts.lat), crs=4326).to_crs(C.EQUAL_AREA_CRS)
    j = gpd.sjoin_nearest(pg, lg, how="left", distance_col="d_m").drop_duplicates("pid")
    return pd.Series(j.d_m.values / 1000.0, index=j.pid.values, name="line_km")


def colab_lines_payload(points_parquet):
    """What ran in Colab on 30 Nov 2026 (no Earth Engine): national lines -> packed distances + counts."""
    import hashlib
    pts = pd.read_parquet(points_parquet); n = int(pts.pid.max()) + 1
    gj = fetch_national_lines()
    d_all, d_230 = line_distance(pts, gj), line_distance(pts, gj, min_kv=230)
    e1, e2 = pack_km(d_all, n), pack_km(d_230, n)
    status = pd.Series([str(f["properties"].get("STATUS")) for f in gj["features"]]).value_counts().to_dict()
    return {"E1": e1, "E2": e2, "md5": [hashlib.md5(e.encode()).hexdigest()[:8] for e in (e1, e2)],
            "n_lines": len(gj["features"]), "status_counts": status, "retrieved": gj["retrieved"]}


def save_lines(e1, e2, points_parquet, out_csv):
    """Decode the two strings and write results/paper/m2_line_distance.csv (flag rows at the uint16 cap)."""
    pts = pd.read_parquet(points_parquet)
    k1, c1 = unpack_km(e1); k2, c2 = unpack_km(e2)
    out = pd.DataFrame({"pid": pts.pid, "line_km": k1[pts.pid], "line230_km": k2[pts.pid],
                        "line230_capped": c2[pts.pid].astype(int)})
    assert not c1[pts.pid].any(), "an all-line distance hit the cap"
    out.to_csv(out_csv, index=False, float_format="%.2f")
    return out
