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
        # fold units: whole states (DC counted with the states as its own unit), from the frozen fold map
        "NFoldUnits": _int(len(_j("train_meta.json")["folds"])),
        "NUsable": _int(tm["usable"]),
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
    n.update(m2())
    n.update(leak_context())
    n.update(airports())
    n.update(m5())
    return n


def leak_context():
    """Evidence on the construction time leak that needs no Earth Engine (for the discussion, pending M3).
    One-year-before runs: label_efficiency_summary.csv at offset -1 (the formal test there is exploratory,
    HYPOTHESIS.md deviation 1). Embedding drift: drift.json from train.drift (exploratory, same deviation)."""
    summ = pd.read_csv(os.path.join(RES, "label_efficiency_summary.csv"))
    def ap(feat, n, off):
        r = summ[(summ.offset == off) & (summ.features == feat) & (summ.model == "logreg") & (summ.n_labels == n)]
        assert len(r) == 1, (feat, n, off)
        return float(r.ap_mean.iloc[0])
    dr = {(d["pair"], d["group"]): d for d in _j("drift.json")}
    sol, ctl = dr[("Y-2 vs Y-1", "solar")], dr[("Y-2 vs Y-1", "control")]
    out = {}
    for feat, tag in (("alphaearth", "Ae"), ("sentinel2", "STwo")):
        for nl, ntag in ((100, "Hundred"), (1000, "Thousand")):
            a2, a1 = ap(feat, nl, -2), ap(feat, nl, -1)
            out[f"Ap{tag}{ntag}OneYr"] = _f(a1)
            out[f"Gain{tag}{ntag}OneYr"] = _f(a1 - a2)
    out["DriftSolarMedian"] = _f(sol["median"], 2)
    out["DriftControlMedian"] = _f(ctl["median"], 2)
    out["DriftSolarQOne"] = _f(sol["q25"], 2)
    out["DriftControlQOne"] = _f(ctl["q25"], 2)
    out["DriftSolarN"] = _int(sol["n"])
    out["DriftControlN"] = _int(ctl["n"])
    return out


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


def m2():
    """M2 rule baseline without slope (FOLLOWUP2.md M2, deviation D4), from results/paper/m2_result.json."""
    j = _j("paper", "m2_result.json")
    assert j["reproduction"]["within_tolerance"]
    out = {}
    for g, tag in (("all", "All"), ("open2019_21", "Early"), ("open2022_24", "Late")):
        G = j["groups"][g]; c = G["comparisons"]; t = G["mean_over_folds"]
        for key, name in (("primary_ae1000_minus_rl1000", "Prim"), ("ae100_minus_rl1000", "Hund"),
                          ("rae1000_minus_ae1000", "Adds"), ("primary_ae1000_minus_rl1000_230", "PrimTwoThirty"),
                          ("ae100_minus_rl1000_230", "HundTwoThirty"), ("auc_ae1000_minus_rl1000", "Auc")):
            out[f"MTwo{name}{tag}"] = _f(c[key]["mean"])
            for b, v in (("Lo", c[key]["ci95"][0]), ("Hi", c[key]["ci95"][1])):
                out[f"MTwo{name}{tag}{b}"] = _f(v, 4 if abs(v) < 0.0005 else 3)   # avoid printing "-0.000"
        for f, name in (("alphaearth@1000", "Ae"), ("alphaearth@100", "AeHund"), ("rule_logistic@1000", "Rl"),
                        ("rules_alphaearth@1000", "Rae"), ("rule_count@0", "Count"), ("rule_binary@0", "Bin")):
            out[f"MTwoAp{name}{tag}"] = _f(t[f]["ap"])
        out[f"MTwoNPos{tag}"] = _int(G["n_pos_test_total"])
        out[f"MTwoGrassNegPct{tag}"] = _f(100 * G["grass_share_of_negatives_near_group"], 0)
        out[f"MTwoGrassPct{tag}"] = _f(100 * G["worldcover_share_of_positives"].get("30", 0), 0)  # class 30 = grassland
    out["MTwoGrassPctNeg"] = _f(100 * j["worldcover_share_of_negatives"].get("30", 0), 0)
    out["MTwoReproMax"] = _f(j["reproduction"]["max_abs_diff_fold_mean"], 5)
    return out


def airports():
    """Airport land and hydrogen (FOLLOWUP.md C and D, 20 airports), from results/followup/. Descriptive sums and
    ranges of existing files only; the same quantities as the results page (build_page.py)."""
    sup = pd.read_csv(os.path.join(RES, "followup", "airport_supply.csv"))
    gr = pd.read_csv(os.path.join(RES, "followup", "grid_areas.csv"))
    sg = sup.merge(gr, on="faa_id", validate="one_to_one")
    assert len(sg) == len(sup) == len(gr)
    c = _j("followup", "supply_constants.json")
    g2h2 = sg.grid2_km2 * sg.h2_t_per_day_per_km2          # hydrogen upper bound on land within 2 km of a line
    # status-rule deviation (FOLLOWUP.md deviation 6): lines with no recorded status were kept after running
    lines = json.load(open(os.path.join(RES, "followup", "transmission_lines_hifld_geoplatform.geojson")))["features"]
    status = pd.Series([f["properties"].get("STATUS") for f in lines])
    assert set(status) <= {"IN SERVICE", "NOT AVAILABLE"}       # so "not out of service" kept every line
    co = sg[sg.faa_id.isin(["APA", "ASE"])]                       # Centennial, Aspen: no grid under the pre-set rule
    assert len(co) == 2
    return {
        "AirN": _int(len(sg)),
        "AirNLines": _int(len(status)), "AirNLinesNoStatus": _int((status == "NOT AVAILABLE").sum()),
        "AirGridStatusDependent": _f(co.grid2_km2.sum(), 0),
        "AirLandTotal": _f(sg.available_km2.sum(), 0),
        "AirLandMin": _f(sg.available_km2.min(), 1), "AirLandMax": _f(sg.available_km2.max(), 1),
        "AirSolarlikeTotal": _f(sg.available_solarlike_km2.sum(), 0),
        "AirGridOneTotal": _f(sg.grid1_km2.sum(), 0), "AirGridTotal": _f(sg.grid2_km2.sum(), 0),
        "AirGridFiveTotal": _f(sg.grid5_km2.sum(), 0),
        "AirGridSharePct": _f(100 * sg.grid2_km2.sum() / sg.available_km2.sum(), 0),
        "AirGridPoorN": _int((sg.grid2_km2 < 0.5).sum()),
        "AirHTwoPerKmLo": _f(sg.h2_t_per_day_per_km2.min(), 1), "AirHTwoPerKmHi": _f(sg.h2_t_per_day_per_km2.max(), 1),
        "AirHTwoMin": _f(sg.available_h2_t_per_day.min(), 0), "AirHTwoMax": _f(sg.available_h2_t_per_day.max(), 0),
        "AirGridHTwoMin": _f(g2h2.min(), 1), "AirGridHTwoMax": _f(g2h2.max(), 0),
        "AirGridHTwoMedian": _f(g2h2.median(), 0),
        "AirSolarCoLo": _f(sg.solar_h2_kgco2_per_kg_low.iloc[0], 2),
        "AirSolarCoHi": _f(sg.solar_h2_kgco2_per_kg_high.iloc[0], 2),
        "AirGridCoLo": _f(sg.grid_h2_kgco2_per_kg.min(), 1), "AirGridCoHi": _f(sg.grid_h2_kgco2_per_kg.max(), 1),
        "AirDensity": _f(c["packing_density"]["median_mw_per_km2"], 0),
        "AirKwhPerKg": _f(c["kwh_per_kg"], 0), "AirKwhPerKgTarget": _f(c["kwh_per_kg_2026"], 0),
        "AirTargetGainPct": _f(100 * (c["kwh_per_kg"] / c["kwh_per_kg_2026"] - 1), 0),
        "AirLcaLo": _f(c["solar_lca_g_per_kwh"][0], 0), "AirLcaHi": _f(c["solar_lca_g_per_kwh"][1], 0),
        "AirNoRunwayMaskN": _int((sg.runways_masked == 0).sum()),
    }


def m5():
    """M5 sensitivity on the 20 airports (FOLLOWUP2 D7), from results/paper/m5_sensitivity.csv: change of the median
    grid-ready t H2/day per airport when one assumption is varied, others at base."""
    t = pd.read_csv(os.path.join(RES, "paper", "m5_sensitivity.csv")).set_index("variant")
    pct = lambda v: _f(abs(t.loc[v, "change_of_median_pct"]), 0)
    med = lambda v: _f(t.loc[v, "median_t_per_day"], 0)
    assert med("base") == airports()["AirGridHTwoMedian"]      # D7 check: base reproduces the paper's median
    c = t.change_of_median_pct                                   # signs are typed in the tex: check them
    assert c["grid_1km"] < 0 < c["grid_5km"] and c["density_q25"] < 0 < c["density_q75"] and c["kwh_per_kg_51"] > 0
    sg = pd.read_csv(os.path.join(RES, "followup", "airport_supply.csv")).merge(
        pd.read_csv(os.path.join(RES, "followup", "grid_areas.csv")), on="faa_id", validate="one_to_one")
    cap = int(((sg.available_km2 - sg.grid5_km2).abs() < 1e-6).sum())   # all available land already within 5 km
    return {
        "MFiveBaseMedian": med("base"),
        "MFiveGridOneMedian": med("grid_1km"), "MFiveGridFiveMedian": med("grid_5km"),
        "MFiveGridOnePct": pct("grid_1km"), "MFiveGridFivePct": pct("grid_5km"),
        "MFiveDensLoPct": pct("density_q25"), "MFiveDensHiPct": pct("density_q75"),
        "MFiveKwhPct": pct("kwh_per_kg_51"), "MFiveCapN": _int(cap),
        "MFiveDensLo": _f(json.load(open(os.path.join(RES, "followup", "supply_constants.json")))["packing_density"]["q25"], 0),
        "MFiveDensHi": _f(json.load(open(os.path.join(RES, "followup", "supply_constants.json")))["packing_density"]["q75"], 0),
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
