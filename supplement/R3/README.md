# R3 computational supplement

**Stability-Aware Vehicle-Ferry Loading under Stochastic Arrivals: A Methodological Study of Capacity and Decision Errors**

Manuscript RINENG-D-26-16782 · Third revision

[Download the complete R3 ZIP](05_R3_computational_supplement.zip) · [SHA-256 checksum](SHA256SUMS)

The ZIP is the same file supplied with the revision. If GitHub shows a file preview, choose **Download raw file**. Extract the archive into a short directory path and keep the folders together. Start with `Secondary_analyses.pdf` for the supplementary figures and tables. The enclosed `README.md` maps the article's results to the underlying files.

## Check the saved results

Use Python 3.12 in a fresh environment. From the extracted directory, run the following commands with Python assertions enabled.

```sh
python -m pip install -r certified_dynamic/requirements.txt
python R3study/verify.py
python Evidence/diagnostics.py .
```

The verifier reconstructs the path records, continuations after rejection, fallback decisions and individual assignment comparisons. The diagnostic program recreates the simulated counts left behind and the hypothetical hydrostatic sensitivity analysis. Use a fresh extraction for reruns because programs can overwrite saved outputs. Timing and time-limited decisions can vary by machine.

## Reproduce the BC Ferries analysis

Download [Ferries_RAW.xlsx](https://github.com/taracarman/BC_Ferries/blob/master/Ferries_RAW.xlsx) from the [BC Ferries data released to CBC News](https://github.com/taracarman/BC_Ferries). Save it in the extracted directory, then run

```sh
python -m pip install openpyxl==3.1.5
python Evidence/field.py Ferries_RAW.xlsx
```

The workbook is obtained separately. The script verifies the source file before processing it. The package includes aggregate results for 6,229 non-cancelled Route 03 sailings in 2016. The reported estimates describe vehicles left behind. They do not establish individual waiting times or policy effects.

## Contents and limits

| Article or supplement | Files in the extracted archive |
| --- | --- |
| Original simulation, benchmarks and solver checks | `ferry_audit/`, `certified_dynamic/`, `robustness_study/`, `R2/` |
| Capacity and individual assignment studies | `scaling_operations/`, `final_extension/`, `song_followup_20261002/` |
| Tables 12, 14, 15 and S4 | `R3study/recorded/` |
| Table 16 and Figure S3 | `Evidence/field_results.json`, `Evidence/monthly.csv` |
| Table S5 | `Evidence/screen_summary.csv`, `Evidence/hypothetical_gm.csv` |
| Supplementary text and internal integrity checks | `Secondary_analyses.tex`, `Secondary_analyses.pdf`, `SHA256.json` |

The archive excludes private correspondence and the seven-lane industrial input tables. That illustration cannot be reproduced from the package. The hydrostatic calculation uses a hypothetical hull and illustrative thresholds. It provides no vessel-specific safety approval.
