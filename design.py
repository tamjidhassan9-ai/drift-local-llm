"""Matched synthetic lookup tasks. The answer key never enters the model request."""

from dataclasses import asdict, dataclass
from random import Random
from string import ascii_uppercase


SIZES = (5, 21)
POSITIONS = ("first", "middle", "last")
ORDERS = ("before", "after")


@dataclass(frozen=True)
class Trial:
    item: int
    size: int
    position: str
    question: str
    key: str
    answer: str
    prompt: str

    @property
    def uid(self):
        return f"{self.item:04}-{self.size}-{self.position}-{self.question}"

    def record(self):
        return {"id": self.uid, **asdict(self)}


def trials(seed, items):
    """An item shares its target, values and distractor order across conditions."""
    cases = []
    for item in range(items):
        rng = Random(f"drift-v1:{seed}:{item}")
        keys = rng.sample(range(10, 100), max(SIZES))
        letters = rng.sample(ascii_uppercase, max(SIZES))
        rows = [f"{k} = {v}" for k, v in zip(keys, letters)]
        question = f"Which letter is assigned to ID {keys[0]}?"
        for size in SIZES:
            for position, index in zip(POSITIONS, (0, size // 2, size - 1)):
                table = rows[1:size]
                table.insert(index, rows[0])
                for order in ORDERS:
                    lines = table.copy()
                    lines.insert(0 if order == "before" else size, question)
                    prompt = "\n".join([
                        "Each row maps an ID to a letter. Reply with just one letter.",
                        *lines,
                        "Answer:",
                    ])
                    cases.append(Trial(item, size, position, order, str(keys[0]), letters[0], prompt))
    Random(f"drift-order:{seed}").shuffle(cases)
    return cases


def score(trial, raw):
    """Count format failures in the denominator. No substring matches."""
    text = raw.strip()
    if text == trial.answer:
        return "correct"
    if len(text) != 1 or text not in ascii_uppercase:
        return "format"
    if f" = {text}\n" in trial.prompt:
        return "distractor"
    return "absent"
