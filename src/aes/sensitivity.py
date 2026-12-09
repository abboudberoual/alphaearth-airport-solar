"""M5 (reduced by FOLLOWUP2 D7): sensitivity of grid-ready hydrogen per airport to one assumption at a time.

Uses only files from 26 Nov (results/followup/airport_supply.csv, grid_areas.csv, supply_constants.json); no Earth
Engine. Quantity per airport: grid-ready km2 x MW DC per km2 x PVWatts kWh per kW per year / kWh per kg / 365 / 1000
(t H2 per day), the formula behind airport_supply.csv's h2_t_per_day_per_km2.

    PYTHONPATH=src python -m aes.sensitivity
"""
import json
import os

import pandas as pd

RES = os.path.join(os.path.dirname(__file__), "..", "..", "results")
OUT = os.path.join(RES, "paper")


def load():
    sup = pd.read_csv(os.path.join(RES, "followup", "airport_supply.csv"))
    gr = pd.read_csv(os.path.join(RES, "followup", "grid_areas.csv"))
    sg = sup.merge(gr, on="faa_id", validate="one_to_one")
    assert len(sg) == len(sup) == len(gr) == 20
    c = json.load(open(os.path.join(RES, "followup", "supply_constants.json")))
    return sg, c


def h2_t_per_day(km2, mw_per_km2, kwh_per_kw_year, kwh_per_kg):
    return km2 * mw_per_km2 * 1000 * kwh_per_kw_year / kwh_per_kg / 365 / 1000


def run(write=True):
    sg, c = load()
    pd_ = c["packing_density"]
    base = dict(grid="grid2_km2", density=pd_["median_mw_per_km2"], kwh_per_kg=c["kwh_per_kg"])
    # check: base formula reproduces the stored per-km2 factor and the paper's grid-ready values
    per_km2 = h2_t_per_day(1.0, base["density"], sg.kwh_per_kw_year, base["kwh_per_kg"])
    assert (per_km2 - sg.h2_t_per_day_per_km2).abs().max() < 1e-9
    variants = [
        ("base", {}),
        ("density_q25", {"density": pd_["q25"]}),
        ("density_q75", {"density": pd_["q75"]}),
        ("kwh_per_kg_51", {"kwh_per_kg": c["kwh_per_kg_2026"]}),
        ("grid_1km", {"grid": "grid1_km2"}),
        ("grid_5km", {"grid": "grid5_km2"}),
    ]
    per_airport = {}
    rows = []
    for name, ch in variants:
        p = {**base, **ch}
        v = h2_t_per_day(sg[p["grid"]], p["density"], sg.kwh_per_kw_year, p["kwh_per_kg"])
        per_airport[name] = v
    b = per_airport["base"]
    assert (b - sg.grid2_km2 * sg.h2_t_per_day_per_km2).abs().max() < 1e-9
    for name, ch in variants:
        v = per_airport[name]
        rel = (v - b) / b.where(b > 0)       # airports with zero base are left out of the per-airport ratio
        rows.append(dict(variant=name, changed=json.dumps(ch), median_t_per_day=float(v.median()),
                         change_of_median_t=float(v.median() - b.median()),
                         change_of_median_pct=float(100 * (v.median() / b.median() - 1)),
                         median_of_airport_change_pct=float(100 * rel.median()),
                         n_airports_zero=int((v == 0).sum()), total_t_per_day=float(v.sum())))
    tab = pd.DataFrame(rows)
    pa = pd.DataFrame({"faa_id": sg.faa_id, **{k: v.values for k, v in per_airport.items()}})
    meta = {"deviation": "FOLLOWUP2 D7", "n_airports": int(len(sg)),
            "inputs": ["results/followup/airport_supply.csv", "results/followup/grid_areas.csv",
                       "results/followup/supply_constants.json"],
            "base": base, "n_airports_zero_base": int((b == 0).sum()),
            "variants": tab.to_dict(orient="records")}
    if write:
        os.makedirs(OUT, exist_ok=True)
        tab.to_csv(os.path.join(OUT, "m5_sensitivity.csv"), index=False)
        pa.to_csv(os.path.join(OUT, "m5_sensitivity_per_airport.csv"), index=False)
        json.dump(meta, open(os.path.join(OUT, "m5_sensitivity.json"), "w"), indent=1)
    return tab, pa


if __name__ == "__main__":
    t, p = run()
    pd.set_option("display.width", 200)
    print(t.drop(columns="changed").round(3).to_string(index=False))
    print(p.round(2).to_string(index=False))
