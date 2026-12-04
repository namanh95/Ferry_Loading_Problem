# Synthetic ferry-loading experiments

Download and extract synthetic_experiments.zip. Keep the directories together. Install the versions in certified_dynamic/requirements.txt with Python 3.12. Use a fresh extracted copy for each rerun because experiment scripts can overwrite their results.

The archive contains the historical simulation audit (ferry_audit), bounded-cost dynamic experiments (certified_dynamic), arrival and parameter sensitivity (robustness_study), structural and individual tests (scaling_operations), completion experiments (final_extension), the longer solver-budget follow-up (song_followup_20261002), and six matched bounded-cost comparisons (R2). Inputs for these experiments are synthetic. The industrial ferry case is outside this archive.

Run python R2/matched_states.py to repeat the six comparisons. The resulting matched_states.json includes both assignments, the score gap and solver diagnostics for each state. To verify the archive contents, compare their SHA-256 digests with the included manifest.
