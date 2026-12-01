# Repository conventions

## Holdout boundary

Data from 2020–2023 were used for development. An earlier exploratory analysis
had already used 2023 data. The holdout archives for 2024-01-01 through
2026-09-30 were stored separately in `data/holdout_sealed/archives/`.

Before Part A was frozen and the evaluation gate passed, holdout access was
limited to archive downloads, checksum verification, and timestamp checks for
coverage, duplicates, and gaps. Holdout prices were first decoded during the
single formal evaluation. The complete evaluation record was retained.

## Scope

Part A estimated the probability of entering the downside state at least once
in the next five days, starting from a non-risk state. It compared a rolling
Markov first-passage forecast with two estimates of historical event frequency:
one pooled across eligible origins and one conditional on the current state.
BTC was the primary asset. ETH and SOL were evaluated under the same specification
as secondary checks.

Part B examined five-step Chapman–Kolmogorov consistency and state residence
times using BTC development data only. The study evaluated risk forecasts and
included no trading strategy.

## Code layout

The core calculations were implemented in
`notebooks/01_states_and_first_passage.ipynb`. Synthetic tests exercised the
function definitions from that notebook directly. Part A function cells were
tagged `part-a-functions`, and their source remained unchanged after the freeze.
