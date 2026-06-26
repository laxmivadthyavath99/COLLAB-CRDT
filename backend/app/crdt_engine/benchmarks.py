"""
benchmarks.py
─────────────
Generates quantitative data for the research paper.

Benchmark scenarios simulate realistic concurrent-edit patterns and
measure how many conflicts each detector catches, false-positive rates,
and latency of the analysis pipeline.

Run directly:  python -m app.crdt_engine.benchmarks
Or via API:    GET /api/analysis/benchmark
"""

from __future__ import annotations

import time
import statistics
from dataclasses import dataclass, field
from typing import Callable

from app.crdt_engine.conflict_detector import analyse_merged_source, ConflictType


# ── Scenario definitions ──────────────────────────────────────────────────── #

SCENARIOS: dict[str, tuple[str, list[ConflictType]]] = {
    "clean_code": (
        # Expected: no conflicts
        '''\
def add(a: int, b: int) -> int:
    return a + b

def multiply(a: int, b: int) -> int:
    return a * b

class Calculator:
    def compute(self, op: str, a: int, b: int) -> int:
        if op == "add":
            return add(a, b)
        else:
            return multiply(a, b)
''',
        [],
    ),

    "duplicate_function": (
        # Two users both added a helper function with the same name
        '''\
def process(data):
    return data.strip()

def helper(x):
    return x * 2

def helper(x):
    return x + 10

def main():
    print(helper(5))
''',
        [ConflictType.DUPLICATE_DEF],
    ),

    "syntax_error_merge": (
        # Concurrent edits to a function signature produced broken syntax
        '''\
def greet(name: str, age int) -> str:
    return f"Hello {name}"

def farewell(name):
    return f"Bye {name}"
''',
        [ConflictType.SYNTAX_ERROR],
    ),

    "missing_return_branch": (
        # One user added an if-branch, another added else — but forgot return
        '''\
def get_discount(user_type: str) -> float:
    if user_type == "premium":
        return 0.20
    elif user_type == "student":
        return 0.10
    else:
        discount = 0.0
''',
        [ConflictType.MISSING_RETURN],
    ),

    "multiple_conflicts": (
        # Worst-case merge: duplicate + syntax error + missing return
        '''\
def calculate(x, y
    return x + y

def calculate(x, y):
    if x > 0:
        return x * y
    else:
        result = x - y

class Processor:
    pass
''',
        [ConflictType.SYNTAX_ERROR, ConflictType.DUPLICATE_DEF, ConflictType.MISSING_RETURN],
    ),

    "indent_conflict": (
        # Concurrent edits to adjacent lines broke indentation in a block
        '''\
def process_items(items):
    for item in items:
        if item > 0:
            result = item * 2
        print(result)
  return result
''',
        [ConflictType.INDENT_BREAK],
    ),
}


# ── Result types ──────────────────────────────────────────────────────────── #

@dataclass
class ScenarioResult:
    name: str
    expected_conflict_types: list[ConflictType]
    detected_conflict_types: list[ConflictType]
    latency_ms: float
    true_positives: int
    false_positives: int
    false_negatives: int

    @property
    def precision(self) -> float:
        total = self.true_positives + self.false_positives
        return self.true_positives / total if total else 1.0

    @property
    def recall(self) -> float:
        total = self.true_positives + self.false_negatives
        return self.true_positives / total if total else 1.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) else 0.0

    def to_dict(self) -> dict:
        return {
            "scenario": self.name,
            "expected": [c.value for c in self.expected_conflict_types],
            "detected": [c.value for c in self.detected_conflict_types],
            "latency_ms": round(self.latency_ms, 3),
            "true_positives": self.true_positives,
            "false_positives": self.false_positives,
            "false_negatives": self.false_negatives,
            "precision": round(self.precision, 3),
            "recall": round(self.recall, 3),
            "f1": round(self.f1, 3),
        }


@dataclass
class BenchmarkReport:
    runs: int
    scenario_results: list[ScenarioResult]
    latencies_ms: list[float]

    @property
    def mean_latency(self) -> float:
        return statistics.mean(self.latencies_ms) if self.latencies_ms else 0.0

    @property
    def p95_latency(self) -> float:
        if not self.latencies_ms:
            return 0.0
        sorted_l = sorted(self.latencies_ms)
        idx = int(len(sorted_l) * 0.95)
        return sorted_l[min(idx, len(sorted_l) - 1)]

    @property
    def overall_precision(self) -> float:
        tp = sum(r.true_positives for r in self.scenario_results)
        fp = sum(r.false_positives for r in self.scenario_results)
        return tp / (tp + fp) if (tp + fp) else 1.0

    @property
    def overall_recall(self) -> float:
        tp = sum(r.true_positives for r in self.scenario_results)
        fn = sum(r.false_negatives for r in self.scenario_results)
        return tp / (tp + fn) if (tp + fn) else 1.0

    @property
    def overall_f1(self) -> float:
        p, r = self.overall_precision, self.overall_recall
        return 2 * p * r / (p + r) if (p + r) else 0.0

    def to_dict(self) -> dict:
        return {
            "runs": self.runs,
            "scenarios": [r.to_dict() for r in self.scenario_results],
            "latency": {
                "mean_ms": round(self.mean_latency, 3),
                "p95_ms": round(self.p95_latency, 3),
                "all_ms": [round(l, 3) for l in self.latencies_ms],
            },
            "overall": {
                "precision": round(self.overall_precision, 3),
                "recall": round(self.overall_recall, 3),
                "f1": round(self.overall_f1, 3),
            },
        }


# ── Runner ────────────────────────────────────────────────────────────────── #

def run_benchmarks(runs: int = 50) -> BenchmarkReport:
    """
    Run all conflict-detection scenarios `runs` times each.

    Args:
        runs: Number of repetitions per scenario (for stable latency stats).

    Returns:
        BenchmarkReport with per-scenario and aggregate metrics.
    """
    scenario_results: list[ScenarioResult] = []
    all_latencies: list[float] = []

    for name, (source, expected_types) in SCENARIOS.items():
        scenario_latencies: list[float] = []

        # Warm-up (exclude from stats)
        analyse_merged_source(source)

        for _ in range(runs):
            t0 = time.perf_counter()
            result = analyse_merged_source(source)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            scenario_latencies.append(elapsed_ms)

        all_latencies.extend(scenario_latencies)

        # Final run for conflict classification
        result = analyse_merged_source(source)
        detected_types = list({c.conflict_type for c in result.conflicts})

        expected_set = set(expected_types)
        detected_set = set(detected_types)

        tp = len(expected_set & detected_set)
        fp = len(detected_set - expected_set)
        fn = len(expected_set - detected_set)

        scenario_results.append(ScenarioResult(
            name=name,
            expected_conflict_types=expected_types,
            detected_conflict_types=detected_types,
            latency_ms=statistics.mean(scenario_latencies),
            true_positives=tp,
            false_positives=fp,
            false_negatives=fn,
        ))

    return BenchmarkReport(
        runs=runs,
        scenario_results=scenario_results,
        latencies_ms=all_latencies,
    )


# ── CLI entry point ───────────────────────────────────────────────────────── #

if __name__ == "__main__":
    import json
    print("Running benchmarks (50 runs per scenario)…")
    report = run_benchmarks(runs=50)
    print(json.dumps(report.to_dict(), indent=2))
