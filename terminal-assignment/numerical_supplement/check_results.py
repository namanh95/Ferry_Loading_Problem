"""Recalculate the main reported comparisons from the archived CSV records."""
import csv
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent

def records(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

static = records("reduced_mip_results.csv")
for k in [2, 4, 6, 8, 12]:
    rows = [r for r in static if int(r["K"]) == k]
    assert len({r["instance_id"] for r in rows}) == len(rows) == 9
    retention = mean(int(r["retained_x"]) / int(r["total_x"]) for r in rows)
    gaps = [float(r["candidate_gap_pct"]) for r in rows]
    print(f"K={k:2} retained={100*retention:.1f}% median gap={median(gaps):.2f}%")

router = records("heldout_predictions.csv")
pos = [float(r["hard_probability"]) for r in router if int(r["hard_label"])]
neg = [float(r["hard_probability"]) for r in router if not int(r["hard_label"])]
auc = mean((a > b) + 0.5*(a == b) for a in pos for b in neg)
print(f"Router: {len(pos)} positives, {len(neg)} negatives, AUC={auc:.2f}")

pairs = records("dynamic_all_paired_results.csv")
keys = {(r["intensity"], r["congestion"], r["seed"]) for r in pairs}
assert len(keys) == len(pairs) == 27
for r in pairs:
    for field in ["final_loaded", "final_deferred", "cumulative_wait_units"]:
        assert float(r[field+"_full"]) == float(r[field+"_ngflo"])
    for field in ["max_capacity_violation", "discharge_inversions",
                  "duplicate_slots", "transverse_violation"]:
        assert all(float(r[field+"_"+c]) == 0 for c in ["full","ngflo"])
print("All 27 pairs agree on loading, deferral and waiting; four final-plan checks are zero.")
stress = records("multiseed_equal_budget_comparison.csv")
for fleet in ["balanced", "heavy"]:
    rows = [r for r in stress if r["congestion"] == fleet]
    assert len({r["seed"] for r in rows}) == len(rows) == 3
    savings = []
    for r in rows:
        full, guided = (float(r["total_runtime_s_"+c]) for c in ["full","ngflo"])
        assert all(r[field+"_full"] == r[field+"_ngflo"] for field in ["final_loaded","final_deferred"])
        savings.append(100*(1-guided/full))
        print(f"{fleet} seed {r['seed']}: solver time difference {full-guided:+.3f} s")
    print(f"{fleet}: mean paired saving={mean(savings):.1f}% median={median(savings):.1f}%")

