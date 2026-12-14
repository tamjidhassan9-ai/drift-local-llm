# Experimental protocol

## Research question

When a small instruction-tuned model looks up an ID, how much does accuracy change if its row moves? Does moving the question change that pattern?

The study adapts the key–value retrieval idea from [Liu et al. (2024), *Lost in the Middle*](https://aclanthology.org/2024.tacl-1.9/). It tests short prompts on a laptop CPU. The paper's long-context settings and published estimates are outside the scope of this experiment.

## Independent items and matched conditions

`design.py` generates 24 independent items with seed 2026. Each item samples 21 unique two-digit IDs and 21 unique uppercase letters without replacement, then pairs them by index. The first pair is the target. The remaining 20 pairs are the distractors. The small table uses the first four distractors in the same order.

| Factor | Levels | What stays fixed |
|---|---|---|
| Table size | 5 or 21 rows | Target pair and the order of shared distractors |
| Target position | First, middle or last | All pairs and relative order of distractors |
| Question order | Before or after the table | Wording, answer cue and table |

The middle row is row 3 or 11, counting from one. Every item appears in all 12 conditions. A separate seeded shuffle interleaves the 288 trials. `item` is the unit of replication. The 12 prompts for one item share the same correct answer.

An example of the exact user text follows. The answer is `U`.

```text
Each row maps an ID to a letter. Reply with just one letter.
Which letter is assigned to ID 95?
40 = I
52 = M
95 = U
98 = Q
70 = C
Answer:
```

## Inference

`engine.py` submits one fresh, single-turn request per trial using the model's embedded chat template. The evaluation code sends only the prompt and decoding configuration. The label, trial ID and condition fields stay in the evaluation process. The model runs locally through a temporary llama.cpp process bound to the loopback interface. The process exits when collection ends.

- [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67), Q4_K_M, with the weight checksum in [manifest.json](results/manifest.json).
- [llama.cpp b13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171), CPU only, four threads, one slot, 512-token context, prompt cache disabled.
- Greedy decoding at temperature zero, generation seed 17, up to eight output tokens. No constrained decoding or corrective prompts.

Each line of [predictions.jsonl](results/predictions.jsonl) contains the full user prompt, target, answer, condition, unedited completion, stop reason and token counts. The manifest records the collection scripts' SHA-256 hashes. Different CPU kernels or library versions can change near-tied predictions even with greedy decoding.

## Outcomes and reference strategies

Scoring removes surrounding whitespace and checks case-sensitive equality with the target letter. Another letter shown in the table counts as a distractor. An uppercase letter outside the table counts as absent. Everything else, including an empty answer or an explanation, is a format error. All trials count toward accuracy.

Uniformly selecting one displayed row gives 20% expected accuracy with five rows and about 4.8% with 21. Uniformly guessing an uppercase letter gives 3.8%. A strategy that always copies the final row scores exactly 33.3% across equally weighted positions and 100% on the last-position subset. These reference strategies explain why high accuracy on the last row alone is weak evidence of lookup ability. A dictionary lookup recovers 100% by construction and is checked independently in `test_study.py`.

## Analysis

For each item, define the edge advantage as the mean of the first- and last-row scores minus the middle-row score. Average that difference over the two question orders within each size. The 21-row contrast is the main position comparison. Inspect the three positions separately because a high last-row score alone can lift the edge average.

The other contrasts compare the question after versus before the table, averaged over positions within each size, and five versus 21 rows, averaged over position and question order. The size contrast changes both distractor count and token distance. It cannot isolate a pure length effect.

`analyze.py` first computes each difference within an item, then averages across items and multiplies by 100 to report percentage points. It samples whole items with replacement 10,000 times using seed 741. The interval endpoints are the 250th and 9,750th ordered bootstrap means, counting from one. The intervals are exploratory and unadjusted for multiple comparisons. They quantify variation across synthetic items for this particular model, quantization and template. They exclude variation across training runs, prompts, model families and decoding strategies.

The final table in the report pairs the two question placements for each item, table size and target position. Gains count pairs that move from incorrect to correct. Losses count the reverse. Subtracting losses from gains and dividing by the number of pairs gives the absolute change in accuracy for that condition. These descriptive counts help distinguish a stable result from offsetting changes.

## How to extend the study

Use the same item seed to compare another inference configuration on matching tables. For a fresh validation set, choose a different seed and a new output directory before looking at responses. A useful follow-up would vary the distance between the question and the target independently of the distance between the target and the answer cue. The current design couples these distances with position.
