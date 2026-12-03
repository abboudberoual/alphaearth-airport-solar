"""Write paper/numbers.tex: every number in the paper is a macro generated here from a file in results/.
Run: PYTHONPATH=src python -m aes.paper_numbers"""
import json, os
import pandas as pd

RES = "results"
OUT = os.path.join("paper", "numbers.tex")


def _j(*p):
    return json.load(open(os.path.join(RES, *p)))


def _f(x, d=3):
    v = f"{x:.{d}f}"
    return "$-$" + v[1:] if v.startswith("-") else v


def _int(x):
    return f"{int(x):,}".replace(",", "{,}")


def collect():
    s2 = _j("stage2_report.json")
    tm = _j("train_meta.json")["offset-2"]          # rows actually used in training (after dropping unusable)
    hyp = _j("hypothesis_result.json")
    fm = _j("final_model.json")
    fa = _j("followup", "followupA_result.json")
    fb = _j("followup", "followupB_result.json")
    summ = pd.read_csv(os.path.join(RES, "label_efficiency_summary.csv"))

    def ap(feat, n, off=-2, model="logreg"):
        r = summ[(summ.offset == off) & (summ.features == feat) & (summ.model == model) & (summ.n_labels == n)]
        assert len(r) == 1, (feat, n, off, model)
        return float(r.ap_mean.iloc[0])

    h = hyp["hypothesis"]; h1 = hyp["hypothesis_one_year_before"]
    n = {
        # data
        "NFarms": _int(s2["n_farms"]), "NPos": _int(tm["n_pos"]), "NNeg": _int(tm["n_neg"]),
        "SnapshotDate": s2["snapshot_date"],
        # main test, two years before opening (HYPOTHESIS.md)
        "ApAeHundred": _f(h["ae_mean"]), "ApSTwoThousand": _f(h["s2_mean"]),
        "HypDiff": _f(h["diff_mean"]), "HypCiLow": _f(h["diff_ci95"][0]), "HypCiHigh": _f(h["diff_ci95"][1]),
        "ApAeThousand": _f(ap("alphaearth", 1000)), "ApSTwoHundred": _f(ap("sentinel2", 100)),
        # one year before: the formal 100-vs-1,000 test here is EXPLORATORY (HYPOTHESIS.md deviation 1)
        "HypOneDiff": _f(h1["diff_mean"]), "HypOneCiLow": _f(h1["diff_ci95"][0]),
        "HypOneCiHigh": _f(h1["diff_ci95"][1]),
        # final model
        "OofAp": _f(fm["oof_ap"]),
        # % of solar points recalled (out-of-fold, balanced data) at the lowest threshold with precision >= 0.95
        "RecallAtNinetyFive": _f(100 * fm["recall_at_threshold"], 1),
        # follow-up A (open-land negatives, ROC AUC rule). Provenance gap: the auc_rule block was added to the
        # JSON outside followup.harder(); values reproduce from followupA_runs.csv (red team, 30 Nov 2026).
        "AucAeHundredOpen": _f(fa["auc_rule"]["ae_mean"]), "AucSTwoThousandOpen": _f(fa["auc_rule"]["s2_mean"]),
        "AucDiffOpen": _f(fa["auc_rule"]["diff_mean"]),
        "AucDiffOpenCiLow": _f(fa["auc_rule"]["diff_ci95"][0]),
        "AucDiffOpenCiHigh": _f(fa["auc_rule"]["diff_ci95"][1]),
        # follow-up B (farms opened in 2025). Copied from Colab output; per-point scores not saved (FOLLOWUP.md dev. 5)
        "FwdNFarms": _int(fb["n_farms"]), "FwdAp": _f(fb["ap_2025"]),
    }
    n.update(m4())
    return n


def m4():
    """M4 realistic prevalence (FOLLOWUP2.md M4, deviations D1-D3), from results/paper/m4_prevalence.json."""
    j = _j("paper", "m4_prevalence.json")
    pu = j["prevalence_us"]
    def row(feat, label):
        r = [r for r in j["features"][feat]["by_prevalence"] if r["pi_label"] == label]
        assert len(r) == 1, (feat, label)
        return r[0]
    ae_us, s2_us = row("alphaearth", "pi_US"), row("sentinel2", "pi_US")
    ae1, ae01 = row("alphaearth", "0.01"), row("alphaearth", "0.001")
    s21, s201 = row("sentinel2", "0.01"), row("sentinel2", "0.001")
    pct = lambda x, d=1: _f(100 * x, d)
    return {
        "PiUsPct": _f(100 * pu["pi_us"], 3),                                  # % of contiguous-US land under arrays
        "PiUsFacilities": _int(pu["n_facilities"]),
        "MFourFpAe": _int(ae_us["false_pos_at_fixed_threshold"]),
        "MFourFpSTwo": _int(s2_us["false_pos_at_fixed_threshold"]),
        # precision at the balanced-data 95%-precision threshold, in % (Poisson range on the FP count)
        "MFourPrecAeOnePct": pct(ae1["precision_at_fixed_threshold"], 0),
        "MFourPrecAeOnePctLo": pct(ae1["precision_at_fixed_threshold_poisson95"][0], 0),
        "MFourPrecAeOnePctHi": pct(ae1["precision_at_fixed_threshold_poisson95"][1], 0),
        "MFourPrecAeTenthPct": pct(ae01["precision_at_fixed_threshold"]),
        "MFourPrecAeUs": pct(ae_us["precision_at_fixed_threshold"], 2),
        "MFourPrecAeUsLo": pct(ae_us["precision_at_fixed_threshold_poisson95"][0], 2),
        "MFourPrecAeUsHi": pct(ae_us["precision_at_fixed_threshold_poisson95"][1], 1),
        "MFourOneInAeUs": _int(round(1 / ae_us["precision_at_fixed_threshold"])),
        "MFourPrecSTwoOnePct": pct(s21["precision_at_fixed_threshold"], 0),
        "MFourPrecSTwoTenthPct": pct(s201["precision_at_fixed_threshold"]),
        "MFourPrecSTwoUs": pct(s2_us["precision_at_fixed_threshold"], 2),
        # precision at recall 0.5, US share (%)
        "MFourPrecHalfAeUs": pct(ae_us["precision_at_recall_0.5"], 2),
        "MFourPrecHalfSTwoUs": pct(s2_us["precision_at_recall_0.5"], 2),
        "MFourPrecHalfRatio": _f(ae_us["precision_at_recall_0.5"] / s2_us["precision_at_recall_0.5"], 1),
        # positive-unlabelled check
        "MFourPuC": _f(j["features"]["alphaearth"]["pu"]["pooled_c"], 2),
        "MFourPuHidden": _int(round(j["features"]["alphaearth"]["pu"]["implied_hidden_positives_among_negatives"], -2)),
        "MFourNNegTest": _int(j["n_neg"]),
        # recall (% of solar points) at each feature set's own balanced-data 95%-precision threshold
        "MFourRecallAe": pct(j["features"]["alphaearth"]["recall_at_95_balanced"]),
        "MFourRecallSTwo": pct(j["features"]["sentinel2"]["recall_at_95_balanced"]),
        # PU: recall at 95% precision after per-fold Elkan-Noto adjustment (%)
        "MFourPuRecallAe": pct(j["features"]["alphaearth"]["pu"]["recall_at_95_adjusted"], 2),
    }


def write(out=OUT):
    n = collect()
    lines = ["% Generated by src/aes/paper_numbers.py from results/. Do not edit by hand."]
    lines += [f"\\newcommand{{\\num{k}}}{{{v}}}" for k, v in n.items()]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write("\n".join(lines) + "\n")
    return n


if __name__ == "__main__":
    for k, v in write().items():
        print(f"{k} = {v}")
