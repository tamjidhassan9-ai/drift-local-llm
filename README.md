# Drift | Position bias in a local language model

**Putting the question last helped first-row lookups and hurt middle-row lookups.** Qwen2.5-0.5B-Instruct answered 235 of 288 prompts correctly (81.6%) in this local CPU experiment. The average hides how strongly the result depended on the target's position.

![Accuracy before and after moving the question, split by table size and target position](results/accuracy.svg)

[Read the results](results/report.md) · [Study protocol](METHODS.md) · [Raw predictions](results/predictions.jsonl) · [Run settings](results/manifest.json)

## What the model did

Each of 24 synthetic tables gave rise to 12 matched prompts. They varied the number of rows, the target position and the placement of the question. The target ID and correct letter stayed fixed within each group.

- **Five rows.** Moving the question after the table fixed 18 first-row answers and spoiled eight middle-row answers. Last-row answers stayed correct. The net gain was 13.9 percentage points (95% paired bootstrap interval from +5.6 to +20.8).
- **Twenty-one rows.** The same change fixed 14 first-row answers and spoiled 13 other answers. The net gain was 1.4 points (95% interval from −6.9 to +9.7).
- **The middle row.** On the larger tables, average accuracy at the two edges was 9.4 points below middle-row accuracy. The interval ran from −19.8 to +1.0 points. This sample offers little evidence for a consistent middle-row penalty.

The model picked a different row's letter in 48 of its 53 errors. The other five completions reached the eight-token limit while writing a sentence. All five occurred with the question after a 21-row table. The strict scoring rule counts these as failures, so format compliance affects the comparison.

## Inspect or reproduce the findings offline

After downloading or cloning the repository, open [`results/explorer.html`](results/explorer.html) locally. Filter 144 pairs by target position, row count or outcome. Each pair shows the original prompts, highlighted target and both raw responses. The viewer works without a server.

To verify the saved predictions and regenerate the figure, tables, explorer and report, use Python 3.12. These two commands need no model download.

```sh
python -m unittest -v
python analyze.py results
```

## Run the experiment

Use Python 3.12 and a recent CPU. The Python code uses only the standard library. From the project directory, run these commands in order.

```sh
python prepare.py
python run.py
python analyze.py
```

`prepare.py` downloads the pinned llama.cpp build and [Qwen2.5-0.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) into `.local/` and checks their SHA-256 hashes. Allow about 520 MB of downloads and 800 MB of disk space. The reference machine uses Windows x64. The installer also selects prebuilt Ubuntu and macOS packages on supported architectures.

After setup, inference and analysis run offline. Open `runs/default/report.md` to see the figure, errors and estimated differences. For a quick end-to-end check, run two independent items with a separate seed.

```sh
python run.py --items 2 --seed 125 --out runs/quick
python analyze.py runs/quick
```

Reusing the same command resumes from complete saved trials. Use a new `--out` directory to change the seed, item count or number of CPU threads. Weights and local runs are excluded from Git.

## Project map

| File | Role |
|---|---|
| [design.py](design.py) | Generate matched prompts and classify raw answers |
| [prepare.py](prepare.py) | Fetch and verify the model and runtime |
| [engine.py](engine.py) | Start and stop local CPU inference |
| [run.py](run.py) | Record prompts, answers, token counts and run settings |
| [analyze.py](analyze.py) | Validate trials, compute paired effects and write the report |
| [figure.py](figure.py) | Draw a standalone SVG of the measured accuracies |
| [explorer.html](explorer.html) | Template for the offline comparison viewer |
| [test_study.py](test_study.py) | Check matched trials, scoring, statistics and reproducibility |

## Research context

The design draws on the key–value task in Liu et al., [*Lost in the Middle: How Language Models Use Long Contexts*](https://aclanthology.org/2024.tacl-1.9/), TACL 2024. This study focuses on short, synthetic prompts and one small quantized model. Results apply directly to that setting.
