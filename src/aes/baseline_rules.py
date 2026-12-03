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


# ---------- scoring (no Earth Engine; FOLLOWUP2.md M2 as amended by deviation D4: no slope) ----------
def rule_features(df, lines_csv, dist_col="line_km"):
    """Rule inputs per row: log(1 + km to a line) and WorldCover one-hot (classes fixed from all points)."""
    d = pd.read_csv(lines_csv).set_index("pid")
    out = pd.DataFrame(index=df.index)
    out["log_line"] = np.log1p(d.loc[df.pid, dist_col].values)
    for c in sorted(df.worldcover.unique()):
        out[f"wc{c}"] = (df.worldcover.values == c).astype(float)
    return out


def rule_scores(df, lines_csv):
    """Untrained rule score (D4): binary open AND <= 2 km, and the 0-2 count of rules met."""
    d = pd.read_csv(lines_csv).set_index("pid").loc[df.pid, "line_km"].values
    is_open = df.worldcover.isin(OPEN_LAND).values
    near = d <= LINE_MAX_KM
    return (is_open & near).astype(float), is_open.astype(float) + near.astype(float)


def _ci(d):
    from scipy import stats
    d = np.asarray(d, float); h = stats.t.ppf(0.975, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))
    return {"mean": float(d.mean()), "ci95": [float(d.mean() - h), float(d.mean() + h)], "per_fold": [float(x) for x in d]}


def evaluate(data_dir="data", res_dir="results", offset=-2):
    """Fit every M2 model on the main study's training rows and score on held-out state folds."""
    import os
    from sklearn.metrics import average_precision_score as AP, roc_auc_score as AUC
    from . import train as T
    df, _, _ = T.load(data_dir, offset)
    frozen = json.load(open(os.path.join(res_dir, "train_meta.json")))["folds"]
    assert T.assign_folds(df) == frozen, "folds differ from the frozen ones"
    df["fold"] = df.p_state.map(frozen)
    lines_csv = os.path.join(res_dir, "paper", "m2_line_distance.csv")
    R = rule_features(df, lines_csv); R230 = rule_features(df, lines_csv, "line230_km")
    E = df[C.EMB_BANDS]
    feats = {"alphaearth": E.values, "rule_logistic": R.values, "rules_alphaearth": pd.concat([E, R], axis=1).values,
             "rule_logistic_230": R230.values, "rules_alphaearth_230": pd.concat([E, R230], axis=1).values}
    rb, rc = rule_scores(df, lines_csv)
    grp = {"all": np.ones(len(df), bool), "open2019_21": df.p_year.between(2019, 2021).values,
           "open2022_24": df.p_year.between(2022, 2024).values}

    def score(y, p, g):
        keep = (y == 0) | g          # this group's positives vs all negatives of the fold
        return AP(y[keep], p[keep]), AUC(y[keep], p[keep]), int((y[keep] == 1).sum())

    rows = []
    for k in range(C.N_FOLDS):
        tr, te = df[df.fold != k], (df.fold == k).values
        y = df.label.values[te]
        for name, s in (("rule_binary", rb), ("rule_count", rc)):
            for gname, g in grp.items():
                ap, auc, npos = score(y, s[te], g[te])
                rows.append(dict(features=name, n_labels=0, fold=k, seed=-1, group=gname, ap=ap, auc=auc, n_pos=npos))
        for n in C.LABEL_SIZES:
            for seed in C.SEEDS:
                idx = T.draw_training_rows(tr, n, np.random.default_rng(100000 * k + 10 * n + seed))
                ytr = df.loc[idx, "label"].values
                for fname, X in feats.items():
                    p = T.models(seed)["logreg"].fit(X[idx], ytr).predict_proba(X[te])[:, 1]
                    for gname, g in grp.items():
                        ap, auc, npos = score(y, p, g[te])
                        rows.append(dict(features=fname, n_labels=n, fold=k, seed=seed, group=gname, ap=ap, auc=auc, n_pos=npos))
        print("fold", k, "done", flush=True)
    runs = pd.DataFrame(rows)
    out_dir = os.path.join(res_dir, "paper"); os.makedirs(out_dir, exist_ok=True)
    runs.to_csv(os.path.join(out_dir, "m2_runs.csv"), index=False, float_format="%.6f")

    # reproduction check (D4): AlphaEarth AP must match the main study's runs within 0.001 per fold and size
    pub = pd.read_csv(os.path.join(res_dir, "label_efficiency_runs.csv"))
    pub = pub[(pub.offset == offset) & (pub.features == "alphaearth") & (pub.model == "logreg")]
    mine = runs[(runs.features == "alphaearth") & (runs.group == "all")]
    m = mine.merge(pub, on=["n_labels", "fold", "seed"], suffixes=("", "_pub"))
    repro = {"n_compared": int(len(m)), "max_abs_diff_run": float((m.ap - m.ap_pub).abs().max()),
             "max_abs_diff_fold_mean": float((m.groupby(["n_labels", "fold"]).ap.mean()
                                              - m.groupby(["n_labels", "fold"]).ap_pub.mean()).abs().max())}
    repro["within_tolerance"] = bool(repro["max_abs_diff_fold_mean"] <= 0.001)

    def fold_mean(f, n, g="all", metric="ap"):
        r = runs[(runs.features == f) & (runs.n_labels == n) & (runs.group == g)]
        return r.groupby("fold")[metric].mean().sort_index().values

    def verdict(c):
        lo, hi = c["ci95"]
        return "beats" if c["mean"] > 0 and lo > 0 else ("loses" if c["mean"] < 0 and hi < 0 else "matches")

    res = {"deviation": "D4 (no slope)", "offset": offset, "n_rows": int(len(df)), "reproduction": repro, "groups": {}}
    for g in grp:
        cmp = {}
        for suf in ("", "_230"):
            rl, ra = "rule_logistic" + suf, "rules_alphaearth" + suf
            c1 = _ci(fold_mean("alphaearth", 1000, g) - fold_mean(rl, 1000, g)); c1["verdict"] = verdict(c1)
            c2 = _ci(fold_mean("alphaearth", 100, g) - fold_mean(rl, 1000, g)); c2["verdict"] = verdict(c2)
            c3 = _ci(fold_mean(ra, 1000, g) - fold_mean("alphaearth", 1000, g))
            c3["adds"] = bool(c3["mean"] > 0.02 and c3["ci95"][0] > 0)
            cmp["primary_ae1000_minus_rl1000" + suf] = c1
            cmp["ae100_minus_rl1000" + suf] = c2
            cmp["rae1000_minus_ae1000" + suf] = c3
        ca = _ci(fold_mean("alphaearth", 1000, g, "auc") - fold_mean("rule_logistic", 1000, g, "auc")); ca["verdict"] = verdict(ca)
        cmp["auc_ae1000_minus_rl1000"] = ca
        for rs in ("rule_binary", "rule_count"):
            c = _ci(fold_mean("alphaearth", 1000, g) - fold_mean(rs, 0, g)); c["verdict"] = verdict(c)
            cmp[f"ae1000_minus_{rs}"] = c
        table = {}
        for f in list(feats) + ["rule_binary", "rule_count"]:
            for n in ([0] if f.startswith("rule_") and f in ("rule_binary", "rule_count") else C.LABEL_SIZES):
                table[f"{f}@{n}"] = {"ap": float(fold_mean(f, n, g).mean()), "auc": float(fold_mean(f, n, g, "auc").mean())}
        npos = runs[(runs.features == "rule_binary") & (runs.group == g)].n_pos.sum()
        pos = df[(df.label == 1) & grp[g]]
        neg_g = df[(df.label == 0) & grp[g]]      # negatives sampled around this group's farms (control)
        wc = {int(k): float(v) for k, v in pos.worldcover.value_counts(normalize=True).items()}
        res["groups"][g] = {"n_pos_test_total": int(npos), "comparisons": cmp, "mean_over_folds": table,
                            "worldcover_share_of_positives": wc,
                            "grass_share_of_negatives_near_group": float((neg_g.worldcover == 30).mean())}
    res["worldcover_share_of_negatives"] = {int(k): float(v) for k, v in
                                            df[df.label == 0].worldcover.value_counts(normalize=True).items()}
    json.dump(res, open(os.path.join(out_dir, "m2_result.json"), "w"), indent=1)
    pd.DataFrame([dict(group=g, model=k.split("@")[0], n_labels=int(k.split("@")[1]), ap_mean_over_folds=round(v["ap"], 4),
                       roc_auc_mean_over_folds=round(v["auc"], 4))
                  for g, G in res["groups"].items() for k, v in G["mean_over_folds"].items()]
                 ).to_csv(os.path.join(out_dir, "m2_table.csv"), index=False)
    return res


if __name__ == "__main__":
    r = evaluate()
    print(json.dumps(r["reproduction"], indent=1))
    for g, v in r["groups"].items():
        print(g, {k: (round(c["mean"], 4), [round(x, 4) for x in c["ci95"]], c.get("verdict", c.get("adds"))) for k, c in v["comparisons"].items()})
