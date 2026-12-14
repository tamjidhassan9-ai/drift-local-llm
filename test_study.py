"""Offline checks for experimental controls, scoring, and integrity of saved data."""

import hashlib
import json
import re
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from collections import defaultdict
from itertools import product
from pathlib import Path

from analyze import analyze, bootstrap, contrasts, order_changes, pair_rows
from design import ORDERS, POSITIONS, SIZES, score, trials
from engine import ROOT
from run import read_rows


class DesignTests(unittest.TestCase):
    def test_table_is_matched_and_solvable_from_prompt_alone(self):
        tables = defaultdict(dict)
        for case in trials(912, 10):
            rows = re.findall(r"^(\d{2}) = ([A-Z])$", case.prompt, re.M)
            self.assertEqual(len(rows), case.size)
            self.assertEqual(len(dict(rows)), case.size)
            self.assertEqual(len(set(dict(rows).values())), case.size)
            key, = re.findall(r"ID (\d{2})\?", case.prompt)
            self.assertEqual(dict(rows)[key], case.answer)
            self.assertEqual(key, case.key)
            index = {"first": 0, "middle": case.size // 2, "last": -1}[case.position]
            self.assertEqual(rows[index], (key, case.answer))
            question = case.prompt.index("Which letter")
            if case.question == "before":
                self.assertLess(question, case.prompt.index(" = "))
            else:
                self.assertGreater(question, case.prompt.rindex(" = "))
            tables[case.item][case.size, case.position, case.question] = (rows.pop(index), rows)
        for item in tables.values():
            self.assertEqual(set(item), set(product(SIZES, POSITIONS, ORDERS)))
            target, distractors = item[21, "last", "after"]
            for (size, _, _), (row, rest) in item.items():
                self.assertEqual(row, target)
                self.assertEqual(rest, distractors[:size - 1])

    def test_scoring_rejects_partial_matches(self):
        case = next(t for t in trials(77, 1) if t.size == 5)
        letters = set(re.findall(r" = ([A-Z])", case.prompt))
        self.assertEqual(score(case, f" {case.answer}\n"), "correct")
        self.assertEqual(score(case, next(iter(letters - {case.answer}))), "distractor")
        self.assertEqual(score(case, next(iter(set("ABCDEF") - letters))), "absent")
        for invalid in ("", case.answer.lower(), case.answer + ".", "Answer: " + case.answer):
            self.assertEqual(score(case, invalid), "format")

    def test_rejects_changed_prompt_or_duplicate(self):
        cases = trials(88, 1)
        row = dict(cases[0].record(), raw="Z", prompt_tokens=81, output_tokens=2, finish="stop")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "predictions.jsonl"
            path.write_text((json.dumps(row) + "\n") * 2)
            with self.assertRaisesRegex(ValueError, "line 2"):
                read_rows(path, cases)
            path.write_text(json.dumps({**row, "prompt": "modified"}))
            with self.assertRaisesRegex(ValueError, "line 1"):
                read_rows(path, cases)


class AnalysisTests(unittest.TestCase):
    def test_order_pairs_are_matched_by_item(self):
        rows = [dict(size=5, position="first", answer="A", key="10", prompt="", item=i, question=q, raw=r)
                for i, q, r in [(1, "after", "A"), (2, "before", "A"),
                                (1, "before", "B"), (2, "after", "B")]]
        counts = order_changes(pair_rows(rows))[5, "first"]
        self.assertEqual(counts, {"Gain": 1, "Loss": 1})

    def test_paired_effects_on_known_response_pattern(self):
        # All short prompts pass. Only long, question-first edges pass.
        data = {(s, p, q): int(s == 5 or (p != "middle" and q == "before"))
                for s, p, q in product(SIZES, POSITIONS, ORDERS)}
        result = contrasts(data)
        self.assertEqual(result["Edges minus middle, 21 rows"], 0.5)
        self.assertEqual(result["Edges minus middle, 5 rows"], 0)
        self.assertAlmostEqual(result["Question after minus before, 21 rows"], -2 / 3)
        self.assertAlmostEqual(result["5 rows minus 21 rows"], 2 / 3)
        self.assertEqual(bootstrap([-1, 1]), (0.0, -1.0, 1.0))

    def test_published_report_is_reproducible_offline(self):
        results = ROOT / "results"
        meta = json.loads((results / "manifest.json").read_text())
        for name, expected in meta["source_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for name in ("manifest.json", "predictions.jsonl"):
                shutil.copyfile(results / name, target / name)
            analyze(target)
            ET.parse(target / "accuracy.svg")
            for name in ("cells.csv", "contrasts.csv", "accuracy.svg", "report.md", "explorer.html"):
                self.assertEqual((target / name).read_bytes(), (results / name).read_bytes(), name)
            lines = (target / "predictions.jsonl").read_bytes().splitlines(keepends=True)
            (target / "predictions.jsonl").write_bytes(b"".join(lines[:-1]))
            with self.assertRaisesRegex(ValueError, "Incomplete run"):
                analyze(target)


if __name__ == "__main__":
    unittest.main()
