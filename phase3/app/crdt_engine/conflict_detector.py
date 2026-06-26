"""
conflict_detector.py
────────────────────
AST-aware conflict detection for CRDT-merged Python source.

The core research claim:
  Text-level CRDTs (Yjs, Automerge) guarantee convergence — all peers
  reach the same bytes.  But byte-convergence ≠ semantic correctness.
  Two concurrent edits that are individually valid can merge into code
  that parses but has subtle semantic conflicts (duplicate names, broken
  indentation, shadowed imports).

  This module inspects the MERGED document after CRDT convergence and
  classifies detected problems into a typed conflict taxonomy.

Conflict taxonomy
─────────────────
  SYNTAX_ERROR      – tree-sitter found an ERROR / MISSING node.
                      The merged text is not valid Python at all.

  DUPLICATE_DEF     – two top-level functions / classes share a name.
                      The second silently shadows the first; almost
                      always an unintended merge artefact.

  INDENT_BREAK      – an indentation-sensitive block is malformed.
                      tree-sitter surfaces this as an ERROR inside a
                      block, but we classify it separately because the
                      fix strategy is different (reindent vs rewrite).

  SCOPE_SHADOW      – a local variable or import shares a name with a
                      built-in or an outer-scope binding introduced by
                      a concurrent edit.  Lower severity; flagged for
                      review rather than hard error.

  MISSING_RETURN    – a function whose body was concurrently edited now
                      has an unreachable or missing return statement in
                      at least one branch.

Each ConflictReport includes the span (row/col + byte offsets) so the
frontend can draw inline squiggles and the benchmark suite can compare
regions across document versions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from app.crdt_engine.ast_parser import ASTNode, ParseResult, Span, parse_python

logger = logging.getLogger(__name__)


# ── Taxonomy ──────────────────────────────────────────────────────────────── #

class ConflictType(str, Enum):
    SYNTAX_ERROR   = "SYNTAX_ERROR"
    DUPLICATE_DEF  = "DUPLICATE_DEF"
    INDENT_BREAK   = "INDENT_BREAK"
    SCOPE_SHADOW   = "SCOPE_SHADOW"
    MISSING_RETURN = "MISSING_RETURN"


SEVERITY: dict[ConflictType, int] = {
    ConflictType.SYNTAX_ERROR:   3,   # critical
    ConflictType.INDENT_BREAK:   3,
    ConflictType.DUPLICATE_DEF:  2,   # warning
    ConflictType.MISSING_RETURN: 2,
    ConflictType.SCOPE_SHADOW:   1,   # info
}


@dataclass
class ConflictReport:
    """A single detected conflict in the merged document."""
    conflict_type: ConflictType
    severity: int                       # 1=info  2=warning  3=critical
    message: str
    span: Span
    related_spans: list[Span] = field(default_factory=list)
    hint: str = ""                      # suggested fix for the user

    def to_dict(self) -> dict:
        return {
            "type": self.conflict_type.value,
            "severity": self.severity,
            "message": self.message,
            "span": self.span.to_dict(),
            "related_spans": [s.to_dict() for s in self.related_spans],
            "hint": self.hint,
        }


@dataclass
class AnalysisResult:
    """Full output of one conflict-detection pass."""
    source: str
    conflicts: list[ConflictReport]
    parse_valid: bool
    definition_count: int
    error_node_count: int

    @property
    def has_conflicts(self) -> bool:
        return len(self.conflicts) > 0

    @property
    def critical_count(self) -> int:
        return sum(1 for c in self.conflicts if c.severity == 3)

    @property
    def warning_count(self) -> int:
        return sum(1 for c in self.conflicts if c.severity == 2)

    def to_dict(self) -> dict:
        return {
            "parse_valid": self.parse_valid,
            "has_conflicts": self.has_conflicts,
            "critical_count": self.critical_count,
            "warning_count": self.warning_count,
            "definition_count": self.definition_count,
            "error_node_count": self.error_node_count,
            "conflicts": [c.to_dict() for c in self.conflicts],
        }


# ── Public API ────────────────────────────────────────────────────────────── #

def analyse_merged_source(source: str) -> AnalysisResult:
    """
    Parse `source` and run the full conflict-detection pipeline.

    This is called by the FastAPI endpoint after every significant
    document update (debounced on the frontend side).

    Returns:
        AnalysisResult with all detected ConflictReports.
    """
    parse_result = parse_python(source)
    conflicts: list[ConflictReport] = []

    _detect_syntax_errors(parse_result, conflicts)
    _detect_duplicate_definitions(parse_result, source, conflicts)
    _detect_indent_breaks(parse_result, source, conflicts)
    _detect_missing_returns(parse_result, source, conflicts)

    logger.debug(
        "Analysis complete: %d conflicts (%d critical)",
        len(conflicts),
        sum(1 for c in conflicts if c.severity == 3),
    )

    return AnalysisResult(
        source=source,
        conflicts=conflicts,
        parse_valid=parse_result.is_valid,
        definition_count=len(parse_result.definitions),
        error_node_count=len(parse_result.error_nodes),
    )


# ── Detectors ─────────────────────────────────────────────────────────────── #

def _detect_syntax_errors(pr: ParseResult, out: list[ConflictReport]) -> None:
    """
    Map tree-sitter ERROR / MISSING nodes → SYNTAX_ERROR conflicts.

    tree-sitter uses error recovery so parsing always produces a tree,
    but broken regions are tagged as ERROR or MISSING nodes.
    """
    for err_node in pr.error_nodes:
        # Separate indent errors from generic syntax errors
        source_slice = pr.source[err_node.span.start_byte:err_node.span.end_byte]
        is_indent = b"\n" in source_slice and (
            b"    " in source_slice or b"\t" in source_slice
        )
        # Indent breaks get their own detector; skip here to avoid duplication
        if is_indent:
            continue

        ct = ConflictType.SYNTAX_ERROR
        out.append(ConflictReport(
            conflict_type=ct,
            severity=SEVERITY[ct],
            message=(
                f"Syntax error at line {err_node.span.start_row + 1}, "
                f"col {err_node.span.start_col + 1}"
                + (" (missing token)" if err_node.is_missing else "")
            ),
            span=err_node.span,
            hint="This region could not be parsed. Check for mismatched brackets, "
                 "missing colons, or unbalanced quotes introduced during merge.",
        ))


def _detect_duplicate_definitions(
    pr: ParseResult, source: str, out: list[ConflictReport]
) -> None:
    """
    Find top-level function / class names that appear more than once.

    Strategy: walk the top-level children of the module node and collect
    all (name, span) pairs for function_definition and class_definition.
    """
    name_spans: dict[str, list[Span]] = {}

    def _collect(node: ASTNode, depth: int) -> None:
        if depth > 2:
            return
        if node.node_type in ("function_definition", "class_definition") and node.name:
            name_spans.setdefault(node.name, []).append(node.span)
        for child in node.children:
            _collect(child, depth + 1)

    _collect(pr.root, 0)

    for name, spans in name_spans.items():
        if len(spans) < 2:
            continue
        ct = ConflictType.DUPLICATE_DEF
        out.append(ConflictReport(
            conflict_type=ct,
            severity=SEVERITY[ct],
            message=f"'{name}' is defined {len(spans)} times — only the last definition takes effect.",
            span=spans[0],
            related_spans=spans[1:],
            hint=f"Rename or remove duplicate '{name}' definitions introduced by concurrent edits.",
        ))


def _detect_indent_breaks(
    pr: ParseResult, source: str, out: list[ConflictReport]
) -> None:
    """
    Detect indentation-related merge conflicts.

    In Python, concurrent edits to adjacent lines can produce blocks
    with inconsistent indentation (mix of tabs/spaces, or a block body
    that backtracks too far).  tree-sitter marks these as ERROR nodes
    inside block structures (if_statement, for_statement, function_definition).

    We identify them by:
      1. An ERROR node whose source contains newlines (i.e. spans lines).
      2. The ERROR node's parent being an indented block type.
    """
    BLOCK_PARENTS = {
        "block", "if_statement", "for_statement", "while_statement",
        "function_definition", "class_definition", "with_statement",
        "try_statement", "except_clause",
    }

    def _scan(node: ASTNode, parent_type: Optional[str] = None) -> None:
        if node.is_error:
            src_slice = pr.source[node.span.start_byte:node.span.end_byte]
            spans_lines = b"\n" in src_slice
            in_block = parent_type in BLOCK_PARENTS
            if spans_lines or in_block:
                ct = ConflictType.INDENT_BREAK
                out.append(ConflictReport(
                    conflict_type=ct,
                    severity=SEVERITY[ct],
                    message=(
                        f"Indentation conflict at line {node.span.start_row + 1}. "
                        "Concurrent edits produced inconsistent block indentation."
                    ),
                    span=node.span,
                    hint="Re-indent the block manually. Ensure all lines in the "
                         "block use consistent 4-space indentation.",
                ))
        for child in node.children:
            _scan(child, node.node_type)

    _scan(pr.root)


def _detect_missing_returns(
    pr: ParseResult, source: str, out: list[ConflictReport]
) -> None:
    """
    Flag functions that have a return statement in one branch but not another.

    Heuristic: if a function_definition body contains at least one
    return_statement, but at least one if/else branch inside it has no
    return_statement child, we flag it.

    This catches the common concurrent-edit scenario where one user adds
    an early-return guard and another user adds an else-branch without a
    matching return.
    """

    def _has_child_type(node: ASTNode, target: str) -> bool:
        return any(c.node_type == target for c in node.children)

    def _count_returns(node: ASTNode) -> int:
        count = 1 if node.node_type == "return_statement" else 0
        for child in node.children:
            count += _count_returns(child)
        return count

    def _scan_function(node: ASTNode) -> None:
        if node.node_type != "function_definition":
            for child in node.children:
                _scan_function(child)
            return

        func_name = node.name or "<anonymous>"
        body = next((c for c in node.children if c.node_type == "block"), None)
        if body is None:
            return

        total_returns = _count_returns(body)
        if total_returns == 0:
            # No return at all — normal for void functions, skip
            for child in node.children:
                _scan_function(child)
            return

        # Look for if_statement blocks where some branches lack returns
        for child in body.children:
            if child.node_type != "if_statement":
                continue
            branches = [c for c in child.children if c.node_type in ("block", "else_clause")]
            branch_returns = [_count_returns(b) for b in branches]
            if len(branch_returns) > 1 and 0 in branch_returns:
                ct = ConflictType.MISSING_RETURN
                out.append(ConflictReport(
                    conflict_type=ct,
                    severity=SEVERITY[ct],
                    message=(
                        f"Function '{func_name}' may be missing a return "
                        f"in one or more branches (line {child.span.start_row + 1})."
                    ),
                    span=child.span,
                    hint=f"Ensure all branches of '{func_name}' explicitly return a value "
                         "or raise an exception.",
                ))

        for child in node.children:
            _scan_function(child)

    _scan_function(pr.root)
