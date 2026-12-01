# BTC Markov states and five-day risk forecasts

Does a rolling three-state Markov model improve forecasts of a negative
standardized daily shock within five days? **The frozen BTC holdout evaluation
did not establish improvement over direct current-state historical frequency.**
The Markov Brier loss was slightly higher; the paired 95% difference interval
crossed zero. This is a probability-forecasting study, with no trading strategy
or Sharpe optimization.

## Method

Compute simple close-to-close returns divided by the sample standard deviation
of the strictly preceding 20 returns (`ddof=1`), without subtracting a mean from
the current return. Fixed thresholds −1 and +1 define states 0, 1 and 2. From
state 1 or 2, predict whether any of the next five daily states equals 0. This
is a standardized one-day negative shock, not cumulative loss or an intraday
barrier event.

Each origin uses a 365-day rolling window and three prespecified forecasters:

- Markov: Dirichlet-smoothed transition counts, then `1 - Q^5 @ 1`, where `Q`
  retains the non-risk states without renormalizing.
- Pooled frequency: add-one-smoothed frequency of mature historical events.
- Direct-state frequency: the same frequency conditional on the current state.

Historical labels require all five subsequent states to be observed and mature
at the information date. All models share eligibility and scoring dates. Brier
loss is primary; log loss and ten-bin calibration are secondary. The primary
comparison is BTC Markov versus direct-state frequency. Its paired stationary
calendar bootstrap uses 2,000 draws and mean block length 10, retains excluded
calendar positions, and conditions on the generated forecasts without refitting.

<!-- BEGIN GENERATED RESULTS -->
## Results

**BTC holdout forecast origins: 2024-01-01 through 2026-09-25;
871 scored origins**, with complete five-day labels through 2026-09-30.
These are scored forecast origins, not independent observations: five-day labels
overlap. All forecasters use the same scoring dates within each asset.

| Asset | Scored origins | Markov Brier | Conditional-frequency Brier | Pooled-frequency Brier |
|---|---:|---:|---:|---:|
| BTC — primary | 871 | 0.25258 | 0.25206 | 0.25127 |
| ETH — descriptive | 863 | 0.25535 | 0.25333 | 0.25258 |
| SOL — descriptive | 862 | 0.25531 | 0.25421 | 0.25451 |

The prespecified primary comparison is BTC Markov versus direct current-state
(conditional) frequency. **ΔBrier = baseline − Markov = -0.00052**,
with a **95% paired stationary block-bootstrap confidence interval
[-0.00562, +0.00470]** (2,000 draws;
mean block length 10 calendar days). Positive differences
favor Markov. The interval includes zero: **there is no statistically established
improvement over the conditional-frequency baseline** under the frozen decision
rule (`uncertain`). This does not establish equivalence or worse performance.
ETH/SOL remain descriptive checks and cannot replace the primary BTC decision.

As a **post-hoc descriptive reference (not preregistered)**, a constant forecast
of **0.5** has Brier loss **0.25000** on these same
871 BTC origins. Both Markov and conditional frequency have higher observed
Brier losses. This reference was calculated from the saved binary labels; it is
not a claim of statistically significant underperformance and does not change
the original primary comparison.

Development-only diagnostics for **2023** have raw approximate p-values
**Chapman–Kolmogorov 0.81** and **residence times 0.33**.
After Holm correction within the **two separately declared families**, there are
**0/2 rejections** in the primary family and
**0/8** in the exploratory family at
alpha = 0.05: **none of the 10 tests rejects**.
This is not a joint 10-test error-control claim, and non-rejection
does not prove Markovity.

Source outputs: [BTC scores](results/holdout_evaluation/BTCUSDT/summary.csv),
[paired comparison](results/holdout_evaluation/BTCUSDT/comparisons.csv),
[run dates](results/holdout_evaluation/status.json),
[structural diagnostics](results/part_b_development/diagnostics.csv), and
[computed constant-reference losses](results/readme_summary/constant_half_daily.csv).
The [machine-readable summary](results/readme_summary/summary.json) records the
unrounded values and source hashes. Reproduce and verify this section with:

```sh
python tools/build_readme_results.py --check
```

This command only reads saved outputs; it does not rerun `evaluate` or refit models.
<!-- END GENERATED RESULTS -->

## Evaluation record

This repository is a clean export. The full development history, including the pre-registration commit cited here, is kept in a private repository and can be shared on request. Commit hashes in this document refer to that repository.

Full verification of the freeze (tools/part_a_gate.py dry-check) requires the private development history and a protected reconciliation record that is not distributed here. In this export, `python tools/build_readme_results.py --check` verifies that the reported numbers match the saved evaluation outputs, and the unit tests exercise the notebook functions on synthetic inputs.

The frozen evaluation ran once, using the previously recorded
[calendar lock](results/part_a_calendar_decision/decision.json). The [full report](results/holdout_evaluation/report.md) retains all
comparisons, log losses and coverage. [Run status](results/holdout_evaluation/status.json)
records the actual timestamps, environment and frozen commit
`af49df367c9792054b7a9cd8a90951dd1719d22c`.

## Development diagnostics and limits

2020–2023 was already used for development, including 2023 results that influenced
design. The 365-day window is a declared practical choice, not a proven optimum;
the provenance does not establish that its original choice was independent of
earlier results. Daily rolling estimates may use earlier holdout observations as
they become available, but the algorithm and decision rule remain frozen.

[Part B](research/protocol_part_b.md) checks homogeneous first-order Markov
implications on development data only. The Results section reports its primary
and exploratory diagnostic families; see [all structural results](results/part_b_development/diagnostics.csv)
for unrounded raw and adjusted p-values. These diagnostics do not determine
predictive success or permit changes to [frozen Part A](research/protocol_part_a.md).

Five-day labels overlap, rolling estimates share history, and dependence may
extend beyond the fixed average block length. The bootstrap interval is an
approximation conditional on forecasts, not a correction for model selection.
Any new specification motivated by these outcomes needs a separately declared
study; this holdout can no longer be called unused for that specification.

## Code, data and inspection

The [main notebook](notebooks/01_states_and_first_passage.ipynb) keeps all core
mathematics inline: states and first passage, CK, labels, rolling prediction,
scoring, residence times and Holm. Its [reading copy](notebooks/01_states_and_first_passage.html)
contains the saved development outputs.

Source: Binance public spot monthly one-day archives; see the
[official archive documentation](https://github.com/binance/binance-public-data).
Development CSVs live in `data/development/`; held-out ZIPs remain separately
stored in `data/holdout_sealed/`. Raw data are ignored by Git. Timestamps change
from milliseconds to microseconds in January 2025.

The gate loads only tagged notebook function definitions, checks frozen source
and Python/NumPy/pandas versions, and creates an exclusive run record before
price decoding. Failed records are retained. Hashes, Git history and the gate
provide an audit trail, not independent proof that nobody inspected the data.

The public test suite contains 114 tests. The saved notebook records the
execution of all 52 code cells on development data.

To prepare a local environment, use Python 3.12.14 and install the recorded
dependencies in a virtual environment. Run these commands from the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-notebook.txt
python -m unittest discover -s tests -v
```

For a development-only rerun, download the public 2020–2023 data first, then
execute the main notebook:

```sh
python tools/download_binance.py --partition development --start 2020-01 --end 2023-12
python -m jupyter nbconvert --execute --to notebook --inplace notebooks/01_states_and_first_passage.ipynb
```

The formal evaluation has already completed. Inspect its saved outputs; do not
delete its directory or rerun `evaluate`.
