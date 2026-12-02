"""M4. How useful would the model be on real land? (pre-registered in FOLLOWUP2.md, no Earth Engine)

Test sets are about half solar; real land is almost all not solar. From pooled out-of-fold (held-out-state)
scores we compute what precision a user would see at a lower share of solar land (prevalence pi):
    precision(pi) = TPR*pi / (TPR*pi + FPR*(1-pi)).
Out-of-fold scores are regenerated with the `train.final_model` procedure (logistic regression, C=1, standardised,
all rows of the other four folds) for AlphaEarth, and the same procedure on the Sentinel-2 features, on the frozen
state folds in results/train_meta.json. The AlphaEarth values must reproduce results/final_model.json before use.

Run from the repo root:  PYTHONPATH=src python -m aes.prevalence
"""
import gzip, json, os
import numpy as np, pandas as pd, sklearn
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_curve
from . import config as C
from .train import load, models

OUT = os.path.join("results", "paper")
CONUS_EXCLUDE = {"Alaska", "Hawaii", "United States"}
CONUS_STATE_CODES_EXCLUDE = {"AK", "HI", "PR", "VI", "GU", "AS", "MP"}


def oof_scores(data_dir="data", res_dir="results", offset=-2):
    df, s2_cols, _ = load(data_dir, offset)
    fold_of = json.load(open(os.path.join(res_dir, "train_meta.json")))["folds"]   # frozen, not recomputed
    df["fold"] = df.p_state.map(fold_of)
    assert df.fold.notna().all(), "state without a frozen fold"
    out = df[["pid", "case_id", "p_state", "label", "fold"]].copy()
    for name, cols in (("alphaearth", C.EMB_BANDS), ("sentinel2", s2_cols)):
        X, y, oof = df[cols].values, df.label.values, np.zeros(len(df))
        for k in range(C.N_FOLDS):
            tr, te = (df.fold != k).values, (df.fold == k).values
            oof[te] = models(0)["logreg"].fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        out[f"oof_{name}"] = oof
    return out


def threshold_at_precision(y, s, target=C.TARGET_PRECISION):
    """Same rule as train.final_model: lowest score at which pooled precision reaches the target."""
    prec, rec, thr = precision_recall_curve(y, s)
    ok = np.where(prec[:-1] >= target)[0]
    return (float(thr[ok[0]]), float(rec[ok[0]])) if len(ok) else (None, None)


def rates(y, s):
    """TPR and FPR for every distinct threshold, highest threshold first (score >= t is positive)."""
    fpr, tpr, thr = roc_curve(y, s, drop_intermediate=False)
    return tpr[1:], fpr[1:], thr[1:]          # drop sklearn's (0,0,inf) start point


def precision_at(tpr, fpr, pi):
    den = tpr * pi + fpr * (1 - pi)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, tpr * pi / den, np.nan)


def metrics_at_prevalence(y, s, pi, fixed_threshold):
    tpr, fpr, thr = rates(y, s)
    p = precision_at(tpr, fpr, pi)
    # precision at a fixed score threshold (the 95%-precision threshold found on the balanced test data)
    i = np.where(thr >= fixed_threshold)[0][-1]
    # recall at 95% precision: the largest recall whose precision(pi) is >= 0.95 (= lowest such threshold)
    ok = np.where(p >= C.TARGET_PRECISION)[0]
    rec95 = float(tpr[ok].max()) if len(ok) else 0.0
    # precision at recall 0.5: first threshold (from the top) reaching TPR >= 0.5
    j = int(np.argmax(tpr >= 0.5))
    # area under the precision-recall curve, step-wise like sklearn's average precision
    ap = float(np.nansum(np.diff(np.concatenate([[0.0], tpr])) * np.nan_to_num(p)))
    # Added after the first results were seen (FOLLOWUP2.md D2): with n_neg negatives, an observed FPR of 0 is
    # only bounded by the "rule of three" (95% upper bound 3/n_neg). Report how many false positives sit at the
    # fixed threshold, and the precision when observed FPR is replaced by that bound wherever it is 0.
    n_neg = int((y == 0).sum())
    fpr_ub = np.where(fpr == 0, 3.0 / n_neg, fpr)
    p_lo = precision_at(tpr, fpr_ub, pi)
    k95 = int(ok[-1]) if len(ok) else None          # tpr is non-decreasing, so ok[-1] has the largest recall
    # exact 95% Poisson interval on the false-positive count at the fixed threshold (added after red team, D3)
    from scipy.stats import chi2
    fp = int(round(fpr[i] * n_neg))
    fp_lo = 0.0 if fp == 0 else chi2.ppf(0.025, 2 * fp) / 2
    fp_hi = chi2.ppf(0.975, 2 * fp + 2) / 2
    prec_range = [float(precision_at(np.array([tpr[i]]), np.array([fp_hi / n_neg]), pi)[0]),
                  float(precision_at(np.array([tpr[i]]), np.array([fp_lo / n_neg]), pi)[0])]
    return {"pi": pi, "precision_at_fixed_threshold": float(p[i]), "recall_at_fixed_threshold": float(tpr[i]),
            "false_pos_at_fixed_threshold": fp, "false_pos_poisson95": [float(fp_lo), float(fp_hi)],
            "precision_at_fixed_threshold_poisson95": prec_range,
            "recall_at_95_precision": rec95,
            "false_pos_at_recall_95_point": (int(round(fpr[k95] * n_neg)) if k95 is not None else None),
            "precision_at_recall_95_point_rule_of_three": (float(p_lo[k95]) if k95 is not None else None),
            "precision_at_recall_0.5": float(p[j]), "auc_pr": ap}


def pi_us(data_dir="data"):
    snap = sorted(f for f in os.listdir(data_dir) if f.startswith("uspvdb_snapshot_"))[-1]
    feats = json.load(gzip.open(os.path.join(data_dir, snap)))["features"]
    props = pd.DataFrame([f["properties"] for f in feats])
    area_all = float(props.p_area.sum())
    area_conus = float(props[~props.p_state.isin(CONUS_STATE_CODES_EXCLUDE)].p_area.sum())
    land = pd.read_csv(os.path.join(data_dir, "census_state_land_area_2010.csv"), comment="#")
    conus_km2 = float(land[~land.name.isin(CONUS_EXCLUDE)].land_sq_km.sum())
    assert len(land[~land.name.isin(CONUS_EXCLUDE)]) == 49          # 48 states + DC
    return {"uspvdb_snapshot": snap, "n_facilities": int(len(props)), "array_area_m2_all": area_all,
            "array_area_m2_conus_states": area_conus, "conus_land_km2": conus_km2,
            "land_source": "US Census Bureau, State Area Measurements and Internal Point Coordinates (2010), "
                           "https://www.census.gov/geographies/reference-files/2010/geo/state-area.html; "
                           "sum of land area of the 48 contiguous states and DC",
            "pi_us": area_all / (conus_km2 * 1e6),                # pre-registered: total array area in snapshot
            "pi_us_conus_facilities_only": area_conus / (conus_km2 * 1e6)}


def pu_adjusted(o, col):
    """Elkan & Noto (2008): c = mean score of held-out labelled positives. For test fold k, c_k is the mean
    out-of-fold score of the positives in the other four folds (training positives, each scored by a model
    that did not see that point; note those models were trained partly on fold k, so c_k is not fully
    independent of fold k). Adjusted score = score / c_k."""
    adj = np.zeros(len(o)); cs = {}
    for k in range(C.N_FOLDS):
        c = float(o[(o.fold != k) & (o.label == 1)][col].mean()); cs[k] = c
        m = (o.fold == k).values; adj[m] = o.loc[m, col].values / c
    return adj, cs


def run(data_dir="data", res_dir="results"):
    os.makedirs(OUT, exist_ok=True)
    o = oof_scores(data_dir, res_dir)
    o.to_csv(os.path.join(OUT, "m4_oof_scores.csv"), index=False, float_format="%.10g")
    y = o.label.values
    fm = json.load(open(os.path.join(res_dir, "final_model.json")))

    # reproduction check against the published final model
    ap_ae = float(average_precision_score(y, o.oof_alphaearth))
    t_ae, r_ae = threshold_at_precision(y, o.oof_alphaearth)
    repro = {"oof_ap": [ap_ae, fm["oof_ap"]], "threshold": [t_ae, fm["threshold"]],
             "recall_at_threshold": [r_ae, fm["recall_at_threshold"]]}
    # tolerance fixed in FOLLOWUP2.md deviation D1 (solver numerics differ across scikit-learn versions)
    n_pos = int(y.sum())
    assert abs(ap_ae - fm["oof_ap"]) <= 1e-3 and abs(t_ae - fm["threshold"]) <= 1e-3 \
        and abs(r_ae - fm["recall_at_threshold"]) * n_pos <= 2 + 1e-9, repro

    P = pi_us(data_dir)
    pis = {"as tested (test positive share)": float(y.mean()), "0.5": 0.5, "0.01": 0.01, "0.001": 0.001,
           "pi_US": P["pi_us"]}
    out = {"milestone": "M4", "preregistered": "FOLLOWUP2.md section M4", "n": int(len(o)),
           "n_pos": int(y.sum()), "n_neg": int((1 - y).sum()), "test_pos_share": float(y.mean()),
           "reproduction_check_alphaearth": {k: {"regenerated": v[0], "published": v[1]} for k, v in repro.items()},
           "environment": {"sklearn": sklearn.__version__, "numpy": np.__version__},
           "prevalence_us": P, "features": {},
           "caveats": [
               "Negatives were drawn 2-20 km from farms (FOLLOWUP.md), not from all US land: precision at pi_US is "
               "precision on land like our negatives at the US share of solar land.",
               "pi_US uses the 2026 stock of arrays; land that becomes a farm within two years is a smaller share, "
               "so precision for that use would be lower still.",
               "The 95%-precision threshold was chosen on these same pooled scores (optimistic in-sample).",
               "At pi <= 0.01, recall at 95% precision and most of the area under PR come from top-ranked points with "
               "no false positive among the test negatives; they reflect the negative sample size, not the model "
               "(FOLLOWUP2.md D2). The rule-of-three precision is a bound, itself optimistic (point picked for 0 FP, "
               "negatives clustered by farm).",
               "PU (Elkan-Noto) assumptions do not hold: c ~ 0.67 implies about half the negatives would be hidden "
               "farms; the drop in recall after adjustment comes from fold-to-fold differences in c (FOLLOWUP2.md D3)."]}
    for name in ("alphaearth", "sentinel2"):
        s = o[f"oof_{name}"].values
        t, r = threshold_at_precision(y, s)
        rows = []
        for label, pi in pis.items():
            m = metrics_at_prevalence(y, s, pi, t); m["pi_label"] = label; rows.append(m)
        adj, cs = pu_adjusted(o, f"oof_{name}")
        t_pu, r_pu = threshold_at_precision(y, adj)
        c_pool = float(s[y == 1].mean())                    # one c for all folds (added after red team, D3)
        t_pool, r_pool = threshold_at_precision(y, s / c_pool)
        out["features"][name] = {
            "oof_ap": float(average_precision_score(y, s)), "threshold_95_balanced": t,
            "recall_at_95_balanced": r, "by_prevalence": rows,
            "pu": {"c_by_fold": cs, "oof_ap_adjusted": float(average_precision_score(y, adj)),
                   "threshold_95_adjusted": t_pu, "recall_at_95_adjusted": r_pu,
                   "share_adjusted_above_1": float((adj > 1).mean()),
                   "pooled_c": c_pool, "recall_at_95_pooled_c": r_pool,
                   "implied_hidden_positives_among_negatives": float((1 - c_pool) / c_pool * y.sum())}}
    json.dump(out, open(os.path.join(OUT, "m4_prevalence.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
