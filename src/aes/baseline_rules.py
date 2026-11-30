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
def pack(pids, values, scale, n_pid):
    """Integer-encode values (value*scale, rounded) into an int32 array indexed by pid; NaN -> MISSING."""
    a = np.full(n_pid, MISSING, dtype=np.int32)
    v = np.asarray(values, dtype=float)
    ok = np.isfinite(v)
    a[np.asarray(pids)[ok]] = np.round(v[ok] * scale).astype(np.int32)
    return base64.b64encode(gzip.compress(a.tobytes(), 9)).decode()


def unpack(s, scale):
    a = np.frombuffer(gzip.decompress(base64.b64decode(s)), dtype=np.int32)
    out = a.astype(float) / scale
    out[a == MISSING] = np.nan
    return out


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


def colab_payload(points_parquet):
    """Everything Colab has to compute, returned as one JSON string of packed arrays."""
    pts = pd.read_parquet(points_parquet)
    n = int(pts.pid.max()) + 1
    s = slope_at_points(pts)
    gj = fetch_national_lines()
    d_all = line_distance(pts, gj)
    d_230 = line_distance(pts, gj, min_kv=230)
    status = pd.Series([str(f["properties"].get("STATUS")) for f in gj["features"]]).value_counts().to_dict()
    return json.dumps({"n_pid": n, "slope_x100": pack(s.index, s.values, 100, n),
                       "line_km_x1000": pack(d_all.index, d_all.values, 1000, n),
                       "line230_km_x1000": pack(d_230.index, d_230.values, 1000, n),
                       "n_lines": len(gj["features"]), "status_counts": status, "retrieved": gj["retrieved"]})
