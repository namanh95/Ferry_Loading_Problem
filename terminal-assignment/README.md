# Neural-Guided Optimization for Dynamic Assignment at Freight Terminals

[Read the manuscript](manuscript.pdf) or compile `manuscript.tex` twice with pdfLaTeX from this directory. Keep the five figure files beside the source.

## Numerical work

From this directory, run:

```sh
python numerical_supplement/check_results.py
python numerical_supplement/door_experiment.py
```

The first command uses the Python standard library to check summaries of archived ferry records. It does not regenerate the original timed optimization runs. Those experiments were introduced in [the original ferry-loading study](https://doi.org/10.2139/ssrn.7289248).

The second command requires NumPy. It trains the outbound-door scorer on seeds 0–39 and reproduces `numerical_supplement/door_results.csv` on seeds 100–129. Each test path contributes three states reached under the unrestricted reference policy. The eight rows per state represent two scoring rules at four candidate widths. The CSV stores the unrestricted and restricted objectives for all 720 comparisons. Ferry timings measure solver calls only. The door experiment compares objective values and has no timing endpoint.
