# Retrieval by position and question order

**235/288 correct** · 24 independent items · 12 conditions per item. Prompt length ranged from 81 to 161 tokens.

![Exact-match accuracy by position and question order](accuracy.svg)

## Matched differences

A positive value favors the first term. The edges score is the average of first and last. Each comparison averages equally over the other conditions within each item.

| Contrast | Difference (pp) | 95% bootstrap interval (pp) |
|---|---:|---:|
| Edges minus middle, 21 rows | -9.4 | [-19.8, +1.0] |
| Edges minus middle, 5 rows | -2.1 | [-11.5, +7.3] |
| Question after minus before, 21 rows | +1.4 | [-6.9, +9.7] |
| Question after minus before, 5 rows | +13.9 | [+5.6, +20.8] |
| 5 rows minus 21 rows | +0.7 | [-5.6, +6.9] |

Percentile intervals use 10,000 bootstrap samples of whole items, drawn with replacement (seed 741). They describe variation across generated tables with this model and prompt. Intervals are unadjusted for multiple comparisons. A constant observed difference can yield a zero-width interval.

## Trial counts

| Rows | Target | Question | Correct | Accuracy | Distractor | Absent | Format |
|---:|---|---|---:|---:|---:|---:|---:|
| 5 | first | before | 6/24 | 25.0% | 18 | 0 | 0 |
| 5 | first | after | 24/24 | 100.0% | 0 | 0 | 0 |
| 5 | middle | before | 24/24 | 100.0% | 0 | 0 | 0 |
| 5 | middle | after | 16/24 | 66.7% | 8 | 0 | 0 |
| 5 | last | before | 24/24 | 100.0% | 0 | 0 | 0 |
| 5 | last | after | 24/24 | 100.0% | 0 | 0 | 0 |
| 21 | first | before | 10/24 | 41.7% | 14 | 0 | 0 |
| 21 | first | after | 24/24 | 100.0% | 0 | 0 | 0 |
| 21 | middle | before | 24/24 | 100.0% | 0 | 0 | 0 |
| 21 | middle | after | 18/24 | 75.0% | 5 | 0 | 1 |
| 21 | last | before | 24/24 | 100.0% | 0 | 0 | 0 |
| 21 | last | after | 17/24 | 70.8% | 3 | 0 | 4 |

The model returned another row's letter 48 times, a letter absent from the table 0 times and a malformed answer 5 times. 5 responses reached the generation cap. All trials count toward accuracy.

## What changed when the question moved?

Each pair uses the same rows in the same order. A gain means an incorrect answer became correct when the question moved from before the table to after it. A loss means the reverse.

| Rows | Target | Both correct | Gains | Losses | Both wrong |
|---:|---|---:|---:|---:|---:|
| 5 | first | 6 | 18 | 0 | 0 |
| 5 | middle | 16 | 0 | 8 | 0 |
| 5 | last | 24 | 0 | 0 | 0 |
| 21 | first | 10 | 14 | 0 | 0 |
| 21 | middle | 18 | 0 | 6 | 0 |
| 21 | last | 17 | 0 | 7 | 0 |

Open `explorer.html` locally to inspect both prompts and responses for each pair.

[Run settings](manifest.json) · [Raw predictions](predictions.jsonl) · [Cell counts](cells.csv) · [Contrasts](contrasts.csv)
