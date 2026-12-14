"""Recompute all published statistics from the prompts and raw completions."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from random import Random
from statistics import fmean

from design import ORDERS, POSITIONS, SIZES, score, trials
from figure import plot
from run import read_rows


REPLICATES = 10_000
BOOTSTRAP_SEED = 741


def bootstrap(values):
    """Resample independent item-level differences, preserving all within-item pairs."""
    rng = Random(BOOTSTRAP_SEED)
    n = len(values)
    estimates = sorted(fmean(rng.choices(values, k=n)) for _ in range(REPLICATES))
    return fmean(values), estimates[REPLICATES // 40 - 1], estimates[39 * REPLICATES // 40 - 1]


def contrasts(grid):
    """Compute matched contrasts on one item before pooling across items."""
    short, long = SIZES

    def middle_gap(size, order):
        edges = (grid[size, "first", order] + grid[size, "last", order]) / 2
        return edges - grid[size, "middle", order]

    def order_gap(size):
        return fmean(grid[size, p, "after"] - grid[size, p, "before"] for p in POSITIONS)

    return {
        f"Edges minus middle, {long} rows": fmean(middle_gap(long, q) for q in ORDERS),
        f"Edges minus middle, {short} rows": fmean(middle_gap(short, q) for q in ORDERS),
        f"Question after minus before, {long} rows": order_gap(long),
        f"Question after minus before, {short} rows": order_gap(short),
        f"{short} rows minus {long} rows": fmean(
            grid[short, p, q] - grid[long, p, q] for p, q in product(POSITIONS, ORDERS)
        ),
    }


def summarize(cases, rows):
    counts = defaultdict(Counter)
    items = defaultdict(dict)
    for case, row in zip(cases, rows, strict=True):
        cell = (case.size, case.position, case.question)
        category = score(case, row["raw"])
        counts[cell][category] += 1
        items[case.item][cell] = int(category == "correct")

    cells = []
    for size, position, order in product(SIZES, POSITIONS, ORDERS):
        count = counts[size, position, order]
        cells.append({
            "size": size, "position": position, "question": order, "n": count.total(),
            "correct": count["correct"], "distractor": count["distractor"],
            "absent": count["absent"], "format": count["format"],
            "accuracy": round(count["correct"] / count.total(), 6),
        })

    differences = defaultdict(list)
    for item in sorted(items):
        for name, value in contrasts(items[item]).items():
            differences[name].append(value)
    effects = []
    for name, values in differences.items():
        estimate, low, high = bootstrap(values)
        effects.append({"contrast": name, "estimate_pp": round(estimate * 100, 4),
                        "low_pp": round(low * 100, 4), "high_pp": round(high * 100, 4)})
    return cells, effects


def pair_rows(rows):
    """Keep each pair intact for both the transition table and offline explorer."""
    matched = defaultdict(dict)
    for row in rows:
        pair = row["size"], row["position"], row["item"]
        matched[pair][row["question"]] = row
    labels = {(True, True): "Both correct", (False, True): "Gain",
              (True, False): "Loss", (False, False): "Both wrong"}
    pairs = []
    for (size, position, item), records in sorted(matched.items()):
        first = records["before"]
        pair = {"size": size, "position": position, "item": item,
                "answer": first["answer"], "key": first["key"]}
        for order in ORDERS:
            row = records[order]
            pair[order] = {"prompt": row["prompt"], "raw": row["raw"],
                           "correct": row["raw"].strip() == row["answer"]}
        pair["outcome"] = labels[pair["before"]["correct"], pair["after"]["correct"]]
        pairs.append(pair)
    return pairs


def order_changes(pairs):
    transitions = defaultdict(Counter)
    for pair in pairs:
        transitions[pair["size"], pair["position"]][pair["outcome"]] += 1
    return transitions


def explorer(pairs):
    template = Path(__file__).with_name("explorer.html").read_text(encoding="utf-8")
    data = json.dumps(pairs, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace('type="application/json">[]', 'type="application/json">' + data)


def report(rows, cells, effects, meta, pairs):
    totals = {k: sum(c[k] for c in cells) for k in ("correct", "distractor", "absent", "format")}
    lengths = sorted({row["prompt_tokens"] for row in rows})
    capped = sum(row["finish"] == "length" for row in rows)
    unit = "item" if meta["items"] == 1 else "items"
    lines = [
        "# Retrieval by position and question order", "",
        f"**{totals['correct']}/{len(rows)} correct** · {meta['items']} independent {unit} · 12 conditions per item. "
        f"Prompt length ranged from {min(lengths)} to {max(lengths)} tokens.",
        "", "![Exact-match accuracy by position and question order](accuracy.svg)", "",
        "## Matched differences", "",
        "A positive value favors the first term. The edges score is the average of first and last. "
        "Each comparison averages equally over the other conditions within each item.", "",
        "| Contrast | Difference (pp) | 95% bootstrap interval (pp) |",
        "|---|---:|---:|",
    ]
    for e in effects:
        lines.append(f"| {e['contrast']} | {e['estimate_pp']:+.1f} | [{e['low_pp']:+.1f}, {e['high_pp']:+.1f}] |")
    lines.extend([
        "", f"Percentile intervals use {REPLICATES:,} bootstrap samples of whole items, drawn with replacement "
        f"(seed {BOOTSTRAP_SEED}). They describe variation across generated tables with this model and prompt. "
        "Intervals are unadjusted for multiple comparisons. A constant observed difference can yield a zero-width interval.",
        "", "## Trial counts", "",
        "| Rows | Target | Question | Correct | Accuracy | Distractor | Absent | Format |",
        "|---:|---|---|---:|---:|---:|---:|---:|",
    ])
    for c in cells:
        lines.append(f"| {c['size']} | {c['position']} | {c['question']} | {c['correct']}/{c['n']} | "
                     f"{c['accuracy']:.1%} | {c['distractor']} | {c['absent']} | {c['format']} |")
    lines.extend([
        "", f"The model returned another row's letter {totals['distractor']} times, a letter absent from the table "
        f"{totals['absent']} times and a malformed answer {totals['format']} times. "
        f"{capped} responses reached the generation cap. All trials count toward accuracy.",
        "", "## What changed when the question moved?", "",
        "Each pair uses the same rows in the same order. A gain means an incorrect answer became correct "
        "when the question moved from before the table to after it. A loss means the reverse.", "",
        "| Rows | Target | Both correct | Gains | Losses | Both wrong |",
        "|---:|---|---:|---:|---:|---:|",
    ])
    changes = order_changes(pairs)
    for size, position in product(SIZES, POSITIONS):
        c = changes[size, position]
        lines.append(f"| {size} | {position} | {c['Both correct']} | {c['Gain']} | "
                     f"{c['Loss']} | {c['Both wrong']} |")
    lines.extend([
        "", "Open `explorer.html` locally to inspect both prompts and responses for each pair.",
        "", "[Run settings](manifest.json) · [Raw predictions](predictions.jsonl) · "
        "[Cell counts](cells.csv) · [Contrasts](contrasts.csv)", "",
    ])
    return "\n".join(lines)


def analyze(directory):
    meta = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if meta["design"] != "drift-v1" or meta["items"] < 1:
        raise ValueError("Expected drift-v1 with at least one item")
    cases = trials(meta["seed"], meta["items"])
    rows = read_rows(directory / "predictions.jsonl", cases)
    if len(cases) != len(rows):
        raise ValueError(f"Incomplete run ({len(rows)} of {len(cases)}). Resume collection before analysis.")
    cells, effects = summarize(cases, rows)
    pairs = pair_rows(rows)
    for name, data in (("cells", cells), ("contrasts", effects)):
        with (directory / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=data[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    for name, text in (("accuracy.svg", plot(cells)), ("explorer.html", explorer(pairs)),
                       ("report.md", report(rows, cells, effects, meta, pairs))):
        (directory / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"Validated {len(rows)} trials. Wrote {directory / 'report.md'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path("runs/default"))
    analyze(parser.parse_args().directory)
