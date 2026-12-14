# Drift | Position bias in a local language model

Does Qwen2.5-0.5B-Instruct find the right letter more often when the target ID appears at the beginning, middle or end of a table? Does it help to ask the question after the table?

Drift is a small, reproducible CPU experiment. Each of 24 synthetic tables gives rise to 12 matched prompts. They vary the number of rows, the target position and the placement of the question. The target ID and correct letter stay fixed within each group. The [protocol](METHODS.md) explains the controls, reference strategies and statistical analysis.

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

## Research context

The design draws on the key–value task in Liu et al., [*Lost in the Middle: How Language Models Use Long Contexts*](https://aclanthology.org/2024.tacl-1.9/), TACL 2024. This study focuses on short, synthetic prompts and one small quantized model. Results apply directly to that setting.
