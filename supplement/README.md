# Vehicle-ferry loading supplements

## R3 · Current computational package

[Download the R3 archive](R3/05_R3_computational_supplement.zip) or [read the reproduction guide](R3/). The archive covers the original experiments, interrupted runs, individual vehicle comparisons, two additional layouts, the BC Ferries Route 03 analysis and a hypothetical hydrostatic sensitivity study.

## R2 · Earlier synthetic experiments

[Download the R2 archive](synthetic_experiments.zip) to reproduce the earlier comparisons. R3 includes the earlier experiments needed for the revised article.

Download and extract synthetic_experiments.zip. Keep the directories together. Install the versions in certified_dynamic/requirements.txt with Python 3.12. Use a fresh extracted copy for each rerun because experiment scripts can overwrite their results.

The archive contains the historical simulation audit (ferry_audit), bounded-cost dynamic experiments (certified_dynamic), arrival and parameter sensitivity (robustness_study), structural and individual tests (scaling_operations), completion experiments (final_extension), the longer solver-budget follow-up (song_followup_20261002), and six matched bounded-cost comparisons (R2). Inputs for these experiments are synthetic. The industrial ferry case is outside this archive.

Run python R2/matched_states.py to repeat the six comparisons. The resulting matched_states.json includes both assignments, the score gap and solver diagnostics for each state. To verify the archive contents, compare their SHA-256 digests with the included manifest.
