"""Safe evaluation of untrusted, Python-like expressions.

The public entry point is :func:`evalInput`.  Caller supplied text is never
passed to ``eval``/``exec``/``compile`` as general purpose code.  Instead the
text is parsed into an abstract syntax tree and interpreted by a whitelist
evaluator that only understands literal values and a small set of pure
operators.  Input length, tree size, nesting depth, repeated sequences,
integer magnitude and container sizes are all bounded so a hostile input
cannot exhaust CPU or memory.
"""

from __future__ import annotations

import ast
import logging
import operator
from typing import Any, Dict, Tuple

__all__ = ["evalInput"]

logger = logging.getLogger(__name__)

# --- Hard limits applied to every evaluation -------------------------------
MAX_INPUT_LENGTH = 4096          # characters accepted from the caller
MAX_NODES = 500                  # syntax tree nodes in one expression
MAX_DEPTH = 50                   # nesting depth of the syntax tree
MAX_SEQUENCE_LENGTH = 100_000    # elements/characters in any container/string
MAX_INT_BITS = 65_536            # bit length allowed for any integer value
MAX_SHIFT = 4096                 # bits allowed in a single shift operation
MAX_POWER_EXPONENT = 1024        # absolute integer exponent allowed

# Types that may appear in a result.
_SCALAR_TYPES: Tuple[type, ...] = (bool, int, float, complex, str, bytes, type(None))
_CONTAINER_TYPES: Tuple[type, ...] = (list, tuple, set, frozenset, dict)

# Syntax nodes the whitelist evaluator is able to handle.  Anything else
# (names, calls, attributes, lambdas, comprehensions, starred expressions,
# walrus, f-strings, ...) is rejected before evaluation starts.
_ALLOWED_NODES = frozenset(
    {
        ast.Expression,
        ast.Constant,
        ast.List,
        ast.Tuple,
        ast.Set,
        ast.Dict,
        ast.UnaryOp,
        ast.BinOp,
        ast.BoolOp,
        ast.Compare,
        ast.IfExp,
        ast.UAdd,
        ast.USub,
        ast.Not,
        ast.Invert,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.FloorDiv,
        ast.Mod,
        ast.Pow,
        ast.BitAnd,
        ast.BitOr,
        ast.BitXor,
        ast.LShift,
        ast.RShift,
        ast.And,
        ast.Or,
        ast.Eq,
        ast.NotEq,
        ast.Lt,
        ast.LtE,
        ast.Gt,
        ast.GtE,
        ast.In,
        ast.NotIn,
        ast.Is,
        ast.IsNot,
        ast.Load,
    }
)

_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.BitAnd: operator.and_,
    ast.BitOr: operator.or_,
    ast.BitXor: operator.xor,
}

_COMPARISON_OPERATORS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
    ast.Is: operator.is_,
    ast.IsNot: operator.is_not,
}


class _EvaluationError(Exception):
    """Raised internally when an expression is rejected."""


def _validate_tree(tree: ast.AST) -> None:
    """Walk the tree iteratively, checking node types, size and depth."""
    stack = [(tree, 0)]
    seen = 0
    while stack:
        node, depth = stack.pop()
        seen += 1
        if seen > MAX_NODES:
            raise _EvaluationError()
        if depth > MAX_DEPTH:
            raise _EvaluationError()
        if type(node) not in _ALLOWED_NODES:
            raise _EvaluationError()
        for child in ast.iter_child_nodes(node):
            stack.append((child, depth + 1))


def _evaluate_constant(value: Any) -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, (int, float, complex)):
        if isinstance(value, int) and value.bit_length() > MAX_INT_BITS:
            raise _EvaluationError()
        return value
    if isinstance(value, (str, bytes)):
        if len(value) > MAX_SEQUENCE_LENGTH:
            raise _EvaluationError()
        return value
    # Ellipsis, code objects and anything else unexpected.
    raise _EvaluationError()


def _check_int_size(value: Any) -> Any:
    if isinstance(value, int) and not isinstance(value, bool):
        if value.bit_length() > MAX_INT_BITS:
            raise _EvaluationError()
    return value


def _check_sequence_repetition(sequence: Any, count: Any) -> None:
    """Reject ``sequence * count`` before it allocates a huge object."""
    if not isinstance(sequence, (str, bytes, bytearray, list, tuple)):
        return
    if not isinstance(count, int) or isinstance(count, bool):
        return
    if count <= 0:
        return
    if len(sequence) * count > MAX_SEQUENCE_LENGTH:
        raise _EvaluationError()


def _safe_power(base: Any, exponent: Any) -> Any:
    int_base = isinstance(base, int) and not isinstance(base, bool)
    int_exponent = isinstance(exponent, int) and not isinstance(exponent, bool)
    if int_exponent:
        if exponent > MAX_POWER_EXPONENT or exponent < -MAX_POWER_EXPONENT:
            raise _EvaluationError()
        if exponent > 0 and int_base and base.bit_length() * exponent > MAX_INT_BITS:
            raise _EvaluationError()
    try:
        return base ** exponent
    except (OverflowError, ZeroDivisionError):
        raise _EvaluationError() from None


def _safe_lshift(left: Any, right: Any) -> Any:
    if not isinstance(left, int) or isinstance(left, bool):
        raise _EvaluationError()
    if not isinstance(right, int) or isinstance(right, bool):
        raise _EvaluationError()
    if right < 0 or right > MAX_SHIFT:
        raise _EvaluationError()
    if left.bit_length() + right > MAX_INT_BITS:
        raise _EvaluationError()
    return left << right


def _safe_rshift(left: Any, right: Any) -> Any:
    if not isinstance(left, int) or isinstance(left, bool):
        raise _EvaluationError()
    if not isinstance(right, int) or isinstance(right, bool):
        raise _EvaluationError()
    if right < 0 or right > MAX_INT_BITS:
        raise _EvaluationError()
    return left >> right


def _evaluate_binop(node: ast.BinOp) -> Any:
    left = _evaluate(node.left)
    right = _evaluate(node.right)
    op_type = type(node.op)

    if op_type is ast.Pow:
        return _check_int_size(_safe_power(left, right))
    if op_type is ast.Mult:
        _check_sequence_repetition(left, right)
        _check_sequence_repetition(right, left)
        return _check_int_size(operator.mul(left, right))
    if op_type is ast.LShift:
        return _check_int_size(_safe_lshift(left, right))
    if op_type is ast.RShift:
        return _check_int_size(_safe_rshift(left, right))
    if op_type is ast.Mod:
        # Old-style string formatting allows attacker controlled width, which
        # would allocate an arbitrarily large string; only numeric modulo.
        if isinstance(left, (str, bytes, bytearray)):
            raise _EvaluationError()
        return _check_int_size(operator.mod(left, right))

    handler = _BINARY_OPERATORS.get(op_type)
    if handler is None:
        raise _EvaluationError()
    return _check_int_size(handler(left, right))


def _evaluate_unaryop(node: ast.UnaryOp) -> Any:
    operand = _evaluate(node.operand)
    op_type = type(node.op)
    if op_type is ast.Not:
        return not operand
    if op_type is ast.UAdd:
        return _check_int_size(operator.pos(operand))
    if op_type is ast.USub:
        return _check_int_size(operator.neg(operand))
    if op_type is ast.Invert:
        return _check_int_size(operator.invert(operand))
    raise _EvaluationError()


def _evaluate_boolop(node: ast.BoolOp) -> Any:
    values = node.values
    if isinstance(node.op, ast.And):
        result: Any = True
        for value_node in values:
            result = _evaluate(value_node)
            if not result:
                return result
        return result
    if isinstance(node.op, ast.Or):
        result = False
        for value_node in values:
            result = _evaluate(value_node)
            if result:
                return result
        return result
    raise _EvaluationError()


def _evaluate_compare(node: ast.Compare) -> Any:
    left = _evaluate(node.left)
    for op, comparator in zip(node.ops, node.comparators):
        right = _evaluate(comparator)
        handler = _COMPARISON_OPERATORS.get(type(op))
        if handler is None:
            raise _EvaluationError()
        if not handler(left, right):
            return False
        left = right
    return True


def _evaluate(node: ast.AST) -> Any:
    node_type = type(node)

    if node_type is ast.Expression:
        return _evaluate(node.body)
    if node_type is ast.Constant:
        return _evaluate_constant(node.value)
    if node_type is ast.List:
        return [_evaluate(element) for element in node.elts]
    if node_type is ast.Tuple:
        return tuple(_evaluate(element) for element in node.elts)
    if node_type is ast.Set:
        return {_evaluate(element) for element in node.elts}
    if node_type is ast.Dict:
        result_dict: Dict[Any, Any] = {}
        for key_node, value_node in zip(node.keys, node.values):
            if key_node is None:  # ``{**other}`` unpacking
                raise _EvaluationError()
            result_dict[_evaluate(key_node)] = _evaluate(value_node)
        return result_dict
    if node_type is ast.BinOp:
        return _evaluate_binop(node)
    if node_type is ast.UnaryOp:
        return _evaluate_unaryop(node)
    if node_type is ast.BoolOp:
        return _evaluate_boolop(node)
    if node_type is ast.Compare:
        return _evaluate_compare(node)
    if node_type is ast.IfExp:
        if _evaluate(node.test):
            return _evaluate(node.body)
        return _evaluate(node.orelse)

    raise _EvaluationError()


def _validate_result(value: Any) -> Any:
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float, complex)):
        if isinstance(value, int) and value.bit_length() > MAX_INT_BITS:
            raise ValueError("expression result is too large")
        return value
    if isinstance(value, (str, bytes)):
        if len(value) > MAX_SEQUENCE_LENGTH:
            raise ValueError("expression result is too large")
        return value
    if isinstance(value, _CONTAINER_TYPES):
        if len(value) > MAX_SEQUENCE_LENGTH:
            raise ValueError("expression result is too large")
        return value
    raise ValueError("unsupported expression result")


def evalInput(inputStr):
    '''
    Run the inputStr as a python expression and return the result of the computed expression.
    '''
    if not isinstance(inputStr, str):
        raise TypeError("inputStr must be a string")

    if len(inputStr) > MAX_INPUT_LENGTH:
        logger.warning("Rejected expression: input exceeds maximum length")
        raise ValueError("expression is too long")

    if "\x00" in inputStr:
        logger.warning("Rejected expression: input contains a null byte")
        raise ValueError("invalid expression")

    try:
        tree = ast.parse(inputStr, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        logger.warning("Rejected expression: input could not be parsed")
        raise ValueError("invalid expression") from None

    try:
        _validate_tree(tree)
        result = _evaluate(tree.body)
    except _EvaluationError:
        logger.warning("Rejected expression: not permitted by the safe evaluator")
        raise ValueError("invalid expression") from None
    except (ZeroDivisionError, OverflowError, TypeError, MemoryError, RecursionError):
        logger.warning("Rejected expression: evaluation failed")
        raise ValueError("invalid expression") from None

    return _validate_result(result)
