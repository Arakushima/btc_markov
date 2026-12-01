#!/usr/bin/env python3
"""Build the README results from saved outputs; never load prices or refit models.

The constant-half reference is a post-hoc descriptive calculation, not a new
prespecified forecast or a replacement for the frozen primary comparison.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

BEGIN = "<!-- BEGIN GENERATED RESULTS -->"
END = "<!-- END GENERATED RESULTS -->"
CONSTANT_PROBABILITY = 0.5


def close(a, b, context):
    if not math.isclose(float(a), float(b), rel_tol=0, abs_tol=1e-12):
        raise ValueError(f"Saved-output mismatch: {context}")


def quantile(values, probability):
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (position - lower) * (ordered[upper] - ordered[lower])


def build(root):
    hashes = {}

    def load(relative, kind="csv"):
        raw = (root / relative).read_bytes()
        hashes[relative] = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8")
        return json.loads(text) if kind == "json" else list(csv.DictReader(io.StringIO(text)))

    base = "results/holdout_evaluation/"
    status = load(base + "status.json", "json")
    config = load(base + "config.json", "json")
    if status["status"] != "completed":
        raise ValueError("The saved formal evaluation is not complete.")
    assets = {}
    for asset in status["assets"]:
        rows = load(base + asset + "/summary.csv")
        assets[asset] = {r["model"]: {"n": int(r["n"]), "brier": float(r["brier"])} for r in rows}

    loss_rows = load(base + "BTCUSDT/daily_losses.csv")
    forecasts = {r["date"]: r for r in load(base + "BTCUSDT/forecasts.csv")}
    labels = {r["date"]: r for r in load(base + "BTCUSDT/labels.csv")}
    scored = [r for r in loss_rows if r["scorable"] == "True"]
    if not scored or len(forecasts) != len(loss_rows) or len(labels) != len(loss_rows):
        raise ValueError("Incomplete saved BTC calendars.")
    if loss_rows[0]["date"] != status["origin_start"] or loss_rows[-1]["date"] != status["origin_end"]:
        raise ValueError("Saved origin dates do not match the run record.")
    recomputed = {model: [] for model in ("markov", "pooled", "state")}
    constant_rows = []
    for row in scored:
        day = row["date"]
        y = int(row["target"])
        if y not in (0, 1) or labels[day]["label_status"] != "available":
            raise ValueError("A scored label is not an available binary outcome.")
        close(y, labels[day]["target"], f"label {day}")
        for model, losses in recomputed.items():
            q = float(forecasts[day]["q_" + model])
            loss = (q - y) ** 2
            close(loss, row["brier_" + model], f"{model} loss {day}")
            losses.append(loss)
        constant_rows.append({"date": day, "target": y, "q_constant_half": CONSTANT_PROBABILITY,
                              "brier_constant_half": (CONSTANT_PROBABILITY - y) ** 2})
    for model, losses in recomputed.items():
        close(math.fsum(losses) / len(losses), assets["BTCUSDT"][model]["brier"], model + " Brier")
        if assets["BTCUSDT"][model]["n"] != len(scored):
            raise ValueError("Models do not share the saved scored origins.")

    comparisons = load(base + "BTCUSDT/comparisons.csv")
    primary = next(r for r in comparisons if r["comparison"] == "markov_vs_state")
    delta = math.fsum(b - m for b, m in zip(recomputed["state"], recomputed["markov"])) / len(scored)
    close(delta, primary["delta_brier"], "primary delta")
    draws = load(base + "BTCUSDT/bootstrap.csv")
    values = [float(r["markov_vs_state"]) for r in draws]
    if len(draws) != config["bootstrap_samples"] or not all(math.isfinite(x) for x in values):
        raise ValueError("Incomplete or invalid stored bootstrap draws.")
    tail = (1 - config["ci_level"]) / 2
    lower, upper = quantile(values, tail), quantile(values, 1 - tail)
    close(lower, primary["ci_lower"], "lower interval endpoint")
    close(upper, primary["ci_upper"], "upper interval endpoint")
    if primary["decision"] != "uncertain" or not lower <= 0 <= upper:
        raise ValueError("This README interpretation requires the recorded uncertain decision.")

    diagnostic_rows = load("results/part_b_development/diagnostics.csv")
    part_b = load("research/part_b_config.json", "json")
    diagnostics = [r for r in diagnostic_rows if r["name"] == "2023"]
    families = {}
    for row in diagnostic_rows:
        if row["family_available"] != "True":
            raise ValueError("An unavailable diagnostic family cannot support a rejection count.")
        rejected = float(row["holm_p"]) <= part_b["alpha"]
        if rejected != (row["reject"] == "True"):
            raise ValueError("Saved Holm decisions disagree with the declared threshold.")
        family = families.setdefault(row["family"], {"tests": 0, "rejected": 0})
        family["tests"] += 1
        family["rejected"] += int(rejected)
    reference_brier = math.fsum(r["brier_constant_half"] for r in constant_rows) / len(scored)
    if not all(assets["BTCUSDT"][m]["brier"] > reference_brier for m in ("markov", "state")):
        raise ValueError("The requested comparison with the constant reference is not supported.")
    summary = {
        "scope": "Display of saved results; no model fitting or formal evaluation rerun.",
        "origin_start": status["origin_start"], "origin_end": status["origin_end"],
        "label_end": status["label_end"], "frozen_commit": status["frozen_commit"],
        "n": len(scored), "calendar_origins": len(loss_rows),
        "assets": assets,
        "primary": {"definition": "Brier_direct_state - Brier_Markov", "delta": float(primary["delta_brier"]),
                    "ci_lower": float(primary["ci_lower"]), "ci_upper": float(primary["ci_upper"]),
                    "ci_level": config["ci_level"],
                    "decision": primary["decision"], "bootstrap_samples": len(draws),
                    "bootstrap_mean_block": config["bootstrap_mean_block"]},
        "constant_half_reference": {"status": "Post-hoc descriptive reference; not preregistered.",
                                    "probability": CONSTANT_PROBABILITY, "n": len(scored),
                                    "brier": reference_brier, "significance_test_performed": False},
        "diagnostics_2023": {r["diagnostic"]: {"raw_p": float(r["raw_p"]), "holm_p": float(r["holm_p"])}
                             for r in diagnostics},
        "holm": {"alpha": part_b["alpha"], "families": families,
                 "total_tests": len(diagnostic_rows),
                 "total_rejected": sum(x["rejected"] for x in families.values()),
                 "joint_ten_test_error_control_claim": False},
        "source_sha256": hashes,
    }
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(constant_rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(constant_rows)
    return summary, stream.getvalue()


def render(s):
    p, h, c = s["primary"], s["holm"], s["constant_half_reference"]
    primary, exploratory = h["families"]["primary"], h["families"]["exploratory"]
    d = s["diagnostics_2023"]
    table = "\n".join(
        f"| {asset.removesuffix('USDT')}{' — primary' if asset == 'BTCUSDT' else ' — descriptive'} | "
        f"{models['markov']['n']} | {models['markov']['brier']:.5f} | "
        f"{models['state']['brier']:.5f} | {models['pooled']['brier']:.5f} |"
        for asset, models in s["assets"].items())
    return f"""{BEGIN}
## Results

**BTC holdout forecast origins: {s['origin_start']} through {s['origin_end']};
{s['n']} scored origins**, with complete five-day labels through {s['label_end']}.
These are scored forecast origins, not independent observations: five-day labels
overlap. All forecasters use the same scoring dates within each asset.

| Asset | Scored origins | Markov Brier | Conditional-frequency Brier | Pooled-frequency Brier |
|---|---:|---:|---:|---:|
{table}

The prespecified primary comparison is BTC Markov versus direct current-state
(conditional) frequency. **ΔBrier = baseline − Markov = {p['delta']:+.5f}**,
with a **{p['ci_level']:.0%} paired stationary block-bootstrap confidence interval
[{p['ci_lower']:+.5f}, {p['ci_upper']:+.5f}]** ({p['bootstrap_samples']:,} draws;
mean block length {p['bootstrap_mean_block']} calendar days). Positive differences
favor Markov. The interval includes zero: **there is no statistically established
improvement over the conditional-frequency baseline** under the frozen decision
rule (`{p['decision']}`). This does not establish equivalence or worse performance.
ETH/SOL remain descriptive checks and cannot replace the primary BTC decision.

As a **post-hoc descriptive reference (not preregistered)**, a constant forecast
of **{c['probability']:g}** has Brier loss **{c['brier']:.5f}** on these same
{c['n']} BTC origins. Both Markov and conditional frequency have higher observed
Brier losses. This reference was calculated from the saved binary labels; it is
not a claim of statistically significant underperformance and does not change
the original primary comparison.

Development-only diagnostics for **2023** have raw approximate p-values
**Chapman–Kolmogorov {d['CK']['raw_p']:.2f}** and **residence times {d['Residence']['raw_p']:.2f}**.
After Holm correction within the **two separately declared families**, there are
**{primary['rejected']}/{primary['tests']} rejections** in the primary family and
**{exploratory['rejected']}/{exploratory['tests']}** in the exploratory family at
alpha = {h['alpha']:.2f}: **none of the {h['total_tests']} tests rejects**.
This is not a joint {h['total_tests']}-test error-control claim, and non-rejection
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
{END}"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--readme", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="Write derived outputs and update the README Results section.")
    mode.add_argument("--check", action="store_true", help="Read-only check of derived outputs and the generated README section.")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output_dir or root / "results/readme_summary"
    readme = args.readme or root / "README.md"
    summary, daily = build(root)
    section = render(summary)
    text = readme.read_text()
    if BEGIN in text and END in text:
        left, rest = text.split(BEGIN, 1)
        _, right = rest.split(END, 1)
    else:
        left, rest = text.split("## Single holdout evaluation", 1)
        _, right_tail = rest.split("## Development diagnostics and limits", 1)
        right = "\n\n## Evaluation record\n\nThe frozen evaluation ran once, using the previously recorded\n[calendar lock](results/part_a_calendar_decision/decision.json). The [full report](results/holdout_evaluation/report.md) retains all\ncomparisons, log losses and coverage. [Run status](results/holdout_evaluation/status.json)\nrecords the actual timestamps, environment and frozen commit.\n\n## Development diagnostics and limits" + right_tail
    updated = left + section + right
    expected = {"summary.json": json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                "constant_half_daily.csv": daily}
    if args.check:
        if updated != text:
            raise SystemExit("README Results section is missing or differs from generated values.")
        for name, content in expected.items():
            if not (output / name).exists() or (output / name).read_text() != content:
                raise SystemExit(f"Derived output missing or changed: {name}")
        print("README results and derived outputs match the saved evaluation and diagnostic records.")
    else:
        output.mkdir(parents=True, exist_ok=True)
        for name, content in expected.items():
            (output / name).write_text(content)
        readme.write_text(updated)
        print("Updated README Results and derived outputs from saved records; no evaluation rerun.")


if __name__ == "__main__":
    main()
