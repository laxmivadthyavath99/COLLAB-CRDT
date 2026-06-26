import pytest
from app.crdt_engine.ast_parser import parse_python
from app.crdt_engine.conflict_detector import (
    analyse_merged_source,
    ConflictType,
)


# ── ast_parser tests ──────────────────────────────────────────────────────── #

def test_parse_valid_python():
    result = parse_python("def foo():\n    return 42\n")
    assert result.is_valid
    assert "foo" in result.definitions
    assert len(result.error_nodes) == 0


def test_parse_detects_syntax_error():
    result = parse_python("def foo(x y):\n    pass\n")
    assert result.has_syntax_errors
    assert len(result.error_nodes) > 0


def test_parse_extracts_class():
    result = parse_python("class Foo:\n    pass\n")
    assert "Foo" in result.definitions


def test_parse_multiple_defs():
    src = "def a(): pass\ndef b(): pass\ndef c(): pass\n"
    result = parse_python(src)
    assert len(result.definitions) == 3


def test_span_fields():
    result = parse_python("x = 1\n")
    span = result.root.span
    assert span.start_row == 0
    assert span.start_byte == 0


# ── conflict_detector tests ───────────────────────────────────────────────── #

def test_clean_code_no_conflicts():
    src = """\
def add(a, b):
    return a + b

def subtract(a, b):
    return a - b
"""
    result = analyse_merged_source(src)
    assert not result.has_conflicts
    assert result.parse_valid


def test_detects_duplicate_function():
    src = """\
def process(data):
    return data.strip()

def process(data):
    return data.upper()
"""
    result = analyse_merged_source(src)
    types = {c.conflict_type for c in result.conflicts}
    assert ConflictType.DUPLICATE_DEF in types


def test_detects_duplicate_class():
    src = """\
class Handler:
    pass

class Handler:
    def run(self): pass
"""
    result = analyse_merged_source(src)
    types = {c.conflict_type for c in result.conflicts}
    assert ConflictType.DUPLICATE_DEF in types


def test_detects_syntax_error():
    src = """\
def greet(name: str age: int) -> str:
    return f"Hello {name}"
"""
    result = analyse_merged_source(src)
    types = {c.conflict_type for c in result.conflicts}
    assert ConflictType.SYNTAX_ERROR in types


def test_detects_missing_return():
    src = """\
def get_value(x):
    if x > 0:
        return x * 2
    else:
        result = 0
"""
    result = analyse_merged_source(src)
    types = {c.conflict_type for c in result.conflicts}
    assert ConflictType.MISSING_RETURN in types


def test_conflict_report_has_span():
    src = """\
def foo(): pass
def foo(): pass
"""
    result = analyse_merged_source(src)
    dup = next(c for c in result.conflicts if c.conflict_type == ConflictType.DUPLICATE_DEF)
    assert dup.span.start_row >= 0
    assert dup.severity == 2
    assert dup.hint != ""


def test_conflict_to_dict():
    src = "def a(): pass\ndef a(): pass\n"
    result = analyse_merged_source(src)
    d = result.to_dict()
    assert "conflicts" in d
    assert "parse_valid" in d
    assert isinstance(d["conflicts"], list)


def test_multiple_conflicts_detected():
    src = """\
def calc(x, y
    return x + y

def calc(x, y):
    if x > 0:
        return x * y
    else:
        result = 0
"""
    result = analyse_merged_source(src)
    types = {c.conflict_type for c in result.conflicts}
    # Should catch at least syntax error and duplicate
    assert len(types) >= 2


# ── benchmark smoke test ──────────────────────────────────────────────────── #

def test_benchmark_runs():
    from app.crdt_engine.benchmarks import run_benchmarks
    report = run_benchmarks(runs=3)
    assert report.overall_f1 > 0
    assert report.mean_latency > 0
    assert len(report.scenario_results) == 6   # one per scenario


def test_benchmark_precision_recall_range():
    from app.crdt_engine.benchmarks import run_benchmarks
    report = run_benchmarks(runs=3)
    assert 0.0 <= report.overall_precision <= 1.0
    assert 0.0 <= report.overall_recall <= 1.0
