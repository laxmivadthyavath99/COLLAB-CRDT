"""
ast_parser.py
─────────────
Thin wrapper around tree-sitter for Python source code.

Responsibilities:
  - Parse source bytes → tree_sitter.Tree
  - Walk the tree to extract a flat list of ASTNode snapshots
  - Detect ERROR nodes (tree-sitter marks syntactically broken regions)
  - Extract top-level definitions (functions, classes) by name

This is language-agnostic in design; swapping PY_LANGUAGE for another
tree-sitter grammar would extend support to JS, Go, etc.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

import tree_sitter_python as tspython
from tree_sitter import Language, Node, Parser, Tree

logger = logging.getLogger(__name__)

# ── Language setup (singleton) ────────────────────────────────────────────── #
PY_LANGUAGE = Language(tspython.language(), "python")

_parser: Optional[Parser] = None


def _get_parser() -> Parser:
    global _parser
    if _parser is None:
        _parser = Parser()
        _parser.set_language(PY_LANGUAGE)
    return _parser


# ── Data structures ───────────────────────────────────────────────────────── #

@dataclass
class Span:
    """Zero-based (start_byte, end_byte) and (row, col) positions."""
    start_byte: int
    end_byte: int
    start_row: int
    start_col: int
    end_row: int
    end_col: int

    @classmethod
    def from_node(cls, node: Node) -> "Span":
        return cls(
            start_byte=node.start_byte,
            end_byte=node.end_byte,
            start_row=node.start_point[0],
            start_col=node.start_point[1],
            end_row=node.end_point[0],
            end_col=node.end_point[1],
        )

    def to_dict(self) -> dict:
        return {
            "start_byte": self.start_byte,
            "end_byte": self.end_byte,
            "start_row": self.start_row,
            "start_col": self.start_col,
            "end_row": self.end_row,
            "end_col": self.end_col,
        }


@dataclass
class ASTNode:
    """Lightweight, serialisable snapshot of a tree-sitter node."""
    node_type: str
    span: Span
    name: Optional[str] = None          # for function_def / class_def
    is_error: bool = False
    is_missing: bool = False
    children: list["ASTNode"] = field(default_factory=list)

    def to_dict(self) -> dict:
        d: dict = {
            "type": self.node_type,
            "span": self.span.to_dict(),
            "is_error": self.is_error,
            "is_missing": self.is_missing,
        }
        if self.name:
            d["name"] = self.name
        if self.children:
            d["children"] = [c.to_dict() for c in self.children]
        return d


@dataclass
class ParseResult:
    """Full parse output returned to the conflict detector."""
    source: bytes
    tree: Tree
    root: ASTNode                          # full AST as ASTNode tree
    error_nodes: list[ASTNode]             # all ERROR / MISSING nodes
    definitions: dict[str, ASTNode]        # name → ASTNode for top-level defs
    has_syntax_errors: bool

    @property
    def is_valid(self) -> bool:
        return not self.has_syntax_errors


# ── Core parse function ───────────────────────────────────────────────────── #

def parse_python(source: str | bytes) -> ParseResult:
    """
    Parse Python source and return a ParseResult.

    Args:
        source: Python source code as str or bytes.

    Returns:
        ParseResult with AST, error nodes, and top-level definitions.
    """
    if isinstance(source, str):
        source = source.encode("utf-8")

    parser = _get_parser()
    tree = parser.parse(source)

    error_nodes: list[ASTNode] = []
    definitions: dict[str, ASTNode] = {}

    root_ast = _walk(tree.root_node, source, error_nodes, definitions, depth=0)

    return ParseResult(
        source=source,
        tree=tree,
        root=root_ast,
        error_nodes=error_nodes,
        definitions=definitions,
        has_syntax_errors=tree.root_node.has_error,
    )


# ── Tree walker ───────────────────────────────────────────────────────────── #

_MAX_DEPTH = 20   # prevent runaway recursion on pathological inputs

def _walk(
    node: Node,
    source: bytes,
    error_nodes: list[ASTNode],
    definitions: dict[str, ASTNode],
    depth: int,
) -> ASTNode:
    span = Span.from_node(node)
    is_error = node.type in ("ERROR", "error")
    is_missing = node.is_missing

    # Extract identifier name for definitions
    name: Optional[str] = None
    if node.type in ("function_definition", "class_definition"):
        name_node = node.child_by_field_name("name")
        if name_node:
            name = source[name_node.start_byte:name_node.end_byte].decode("utf-8", errors="replace")

    ast_node = ASTNode(
        node_type=node.type,
        span=span,
        name=name,
        is_error=is_error,
        is_missing=is_missing,
    )

    if is_error or is_missing:
        error_nodes.append(ast_node)

    # Register top-level definitions
    if name and depth <= 2:
        definitions[name] = ast_node

    # Recurse into children (bounded depth)
    if depth < _MAX_DEPTH:
        for child in node.children:
            child_ast = _walk(child, source, error_nodes, definitions, depth + 1)
            ast_node.children.append(child_ast)

    return ast_node
