"""Safe evaluation of a restricted subset of Python expressions.

This module deliberately does not use ``eval`` or ``exec``.  Untrusted input is
parsed into an abstract syntax tree and interpreted using an explicit allow-list
of expression nodes and operations.
"""

from __future__ import annotations

import ast
import logging
import math
import time
from typing import Any

__all__ = ["ExpressionError", "evalInput"]

logger = logging.getLogger(__name__)

MAX_INPUT_LENGTH = 4096
MAX_EXPRESSION_DEPTH = 40
MAX_AST_NODES = 2000
MAX_COLLECTION_ITEMS = 1000
MAX_SEQUENCE_LENGTH = 100_000
MAX_INT_BITS = 4096
MAX_SHIFT_COUNT = 1024
MAX_POWER_EXPONENT = 512
MAX_EVALUATION_SECONDS = 0.5


class ExpressionError(ValueError):
    """Raised when input is not a safe, supported expression."""


def _validate_tree(tree: ast.AST) -> None:
    """Bound the size and nesting depth of the parsed syntax tree."""
    stack = [(tree, 0)]
    node_count = 0

    while stack:
        node, depth = stack.pop()
        node_count += 1

        if node_count > MAX_AST_NODES:
            raise ExpressionError("expression is too complex")
        if depth > MAX_EXPRESSION_DEPTH:
            raise ExpressionError("expression is nested too deeply")

        for child in ast.iter_child_nodes(node):
            stack.append((child, depth + 1))


class _Evaluator:
    """Interprets an allow-listed subset of Python expression nodes."""

    def __init__(self) -> None:
        self._deadline = time.monotonic() + MAX_EVALUATION_SECONDS
        self._handlers = {
            ast.Expression: self._eval_expression,
            ast.Constant: self._eval_constant,
            ast.List: self._eval_list,
            ast.Tuple: self._eval_tuple,
            ast.Set: self._eval_set,
            ast.Dict: self._eval_dict,
            ast.UnaryOp: self._eval_unary,
            ast.BinOp: self._eval_binop,
            ast.BoolOp: self._eval_boolop,
            ast.Compare: self._eval_compare,
            ast.IfExp: self._eval_ifexp,
        }

    def evaluate(self, node: ast.AST, depth: int = 0) -> Any:
        if depth > MAX_EXPRESSION_DEPTH:
            raise ExpressionError("expression is nested too deeply")
        if time.monotonic() > self._deadline:
            raise ExpressionError("expression evaluation took too long")

        handler = self._handlers.get(type(node))
        if handler is None:
            raise ExpressionError("unsupported expression construct")

        return handler(node, depth)

    def _eval_expression(self, node: ast.Expression, depth: int) -> Any:
        return self.evaluate(node.body, depth + 1)

    def _eval_constant(self, node: ast.Constant, depth: int) -> Any:
        value = node.value

        if value is None or isinstance(value, bool):
            return value

        if isinstance(value, int):
            if value.bit_length() > MAX_INT_BITS:
                raise ExpressionError("integer constant is too large")
            return value

        if isinstance(value, float):
            if not math.isfinite(value):
                raise ExpressionError("non-finite numbers are not allowed")
            return value

        if isinstance(value, (str, bytes)):
            if len(value) > MAX_SEQUENCE_LENGTH:
                raise ExpressionError("string constant is too long")
            return value

        raise ExpressionError("unsupported constant type")

    def _eval_list(self, node: ast.List, depth: int) -> list[Any]:
        if len(node.elts) > MAX_COLLECTION_ITEMS:
            raise ExpressionError("list literal is too large")
        return [self.evaluate(element, depth + 1) for element in node.elts]

    def _eval_tuple(self, node: ast.Tuple, depth: int) -> tuple[Any, ...]:
        if len(node.elts) > MAX_COLLECTION_ITEMS:
            raise ExpressionError("tuple literal is too large")
        return tuple(self.evaluate(element, depth + 1) for element in node.elts)

    def _eval_set(self, node: ast.Set, depth: int) -> set[Any]:
        if len(node.elts) > MAX_COLLECTION_ITEMS:
            raise ExpressionError("set literal is too large")

        result: set[Any] = set()
        for element in node.elts:
            value = self.evaluate(element, depth + 1)
            try:
                result.add(value)
            except TypeError:
                raise ExpressionError("set elements must be hashable") from None

        return self._bounded(result)

    def _eval_dict(self, node: ast.Dict, depth: int) -> dict[Any, Any]:
        if len(node.keys) > MAX_COLLECTION_ITEMS:
            raise ExpressionError("dictionary literal is too large")

        result: dict[Any, Any] = {}
        for key_node, value_node in zip(node.keys, node.values):
            if key_node is None:
                raise ExpressionError("dictionary unpacking is not supported")

            key = self.evaluate(key_node, depth + 1)
            value = self.evaluate(value_node, depth + 1)

            try:
                result[key] = value
            except TypeError:
                raise ExpressionError("invalid dictionary key") from None

        return self._bounded(result)

    def _eval_unary(self, node: ast.UnaryOp, depth: int) -> Any:
        operand = self.evaluate(node.operand, depth + 1)

        if isinstance(node.op, ast.Not):
            return not operand

        try:
            if isinstance(node.op, ast.UAdd):
                result = +operand
            elif isinstance(node.op, ast.USub):
                result = -operand
            elif isinstance(node.op, ast.Invert):
                result = ~operand
            else:
                raise ExpressionError("unsupported unary operator")
        except ExpressionError:
            raise
        except (ArithmeticError, TypeError, ValueError, MemoryError):
            raise ExpressionError("invalid unary operation") from None

        return self._bounded(result)

    @staticmethod
    def _apply(operation):
        try:
            return operation()
        except ExpressionError:
            raise
        except (ArithmeticError, TypeError, ValueError, MemoryError):
            raise ExpressionError("invalid arithmetic operation") from None

    @staticmethod
    def _check_add(left: Any, right: Any) -> None:
        if isinstance(left, str) and isinstance(right, str):
            if len(left) + len(right) > MAX_SEQUENCE_LENGTH:
                raise ExpressionError