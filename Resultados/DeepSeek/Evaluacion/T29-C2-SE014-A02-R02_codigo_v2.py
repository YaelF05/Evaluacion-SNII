"""Restricted evaluator for user-supplied expressions.

``evalInput`` parses the expression with :mod:`ast` and evaluates only a small,
explicitly allowed subset of Python (literals, arithmetic, comparisons and
boolean logic) without ever compiling or executing arbitrary code.
"""

from __future__ import annotations

import ast
import math
import operator

_MAX_INPUT_LENGTH = 4096
_MAX_NODES = 256
_MAX_DEPTH = 32
_MAX_INT_BITS = 4096
_MAX_SEQUENCE_LENGTH = 100_000
_MAX_POW_EXPONENT = 4096

_INVALID = "invalid or unsupported expression"

_NUMBERS = (int, float, complex)
_SEQUENCES = (str, bytes, list, tuple)

_ALLOWED_NODES = (
    ast.Expression,
    ast.Constant,
    ast.BinOp,
    ast.UnaryOp,
    ast.BoolOp,
    ast.Compare,
    ast.IfExp,
    ast.Tuple,
    ast.List,
    ast.Set,
    ast.Dict,
    ast.Subscript,
    ast.Slice,
    ast.Load,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.UAdd,
    ast.USub,
    ast.Not,
    ast.And,
    ast.Or,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.Is,
    ast.IsNot,
    ast.In,
    ast.NotIn,
)

_COMPARISONS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.Is: operator.is_,
    ast.IsNot: operator.is_not,
    ast.In: lambda left, right: left in right,
    ast.NotIn: lambda left, right: left not in right,
}


def _is_number(value):
    return isinstance(value, _NUMBERS)


def _check_size(value):
    """Reject values whose type or size is outside the allowed bounds."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value.bit_length() > _MAX_INT_BITS:
            raise ValueError("numeric result is too large")
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("numeric result is not finite")
    elif isinstance(value, complex):
        if not (math.isfinite(value.real) and math.isfinite(value.imag)):
            raise ValueError("numeric result is not finite")
    elif isinstance(value, (str, bytes)):
        if len(value) > _MAX_SEQUENCE_LENGTH:
            raise ValueError("result is too large")
    elif isinstance(value, (tuple, list, set, frozenset, dict)):
        if len(value) > _MAX_SEQUENCE_LENGTH:
            raise ValueError("result is too large")
    else:
        raise ValueError(_INVALID)
    return value


def _validate_tree(tree):
    """Ensure the parsed tree only contains whitelisted syntax."""
    stack = [(tree, 1)]
    count = 0
    while stack:
        node, depth = stack.pop()
        if depth > _MAX_DEPTH:
            raise ValueError("expression is too deeply nested")
        count += 1
        if count > _MAX_NODES:
            raise ValueError("expression is too complex")
        if not isinstance(node, _ALLOWED_NODES):
            raise ValueError(_INVALID)
        for child in ast.iter_child_nodes(node):
            stack.append((child, depth + 1))


def _compute(function, left, right):
    try:
        return function(left, right)
    except (ArithmeticError, TypeError, ValueError):
        raise ValueError(_INVALID) from None


def _require_numbers(left, right):
    if not (_is_number(left) and _is_number(right)):
        raise ValueError(_INVALID)


def _reject_zero(divisor):
    if divisor == 0:
        raise ValueError("division by zero is not allowed")


def _check_repeat(count, sequence):
    if count > 1 and len(sequence) > (_MAX_SEQUENCE_LENGTH // count):
        raise ValueError("result is too large")


def _check_multiply_sizes(left, right):
    if isinstance(left, int) and isinstance(right, int):
        if left.bit_length() + right.bit_length() > _MAX_INT_BITS:
            raise ValueError("numeric result is too large")
    elif isinstance(left, int) and isinstance(right, _SEQUENCES):
        _check_repeat(left, right)
    elif isinstance(right, int) and isinstance(left, _SEQUENCES):
        _check_repeat(right, left)


def _check_power_sizes(base, exponent):
    if not _is_number(base):
        raise ValueError(_INVALID)
    if isinstance(exponent, int):
        if exponent > _MAX_POW_EXPONENT or exponent < -_MAX_POW_EXPONENT:
            raise ValueError("exponent is out of the allowed range")
        if isinstance(base, int) and exponent > 0:
            if base.bit_length() * exponent > _MAX_INT_BITS:
                raise ValueError("numeric result is too large")
    elif isinstance(exponent, float):
        if not math.isfinite(exponent) or abs(exponent) > 1_000_000:
            raise ValueError("exponent is out of the allowed range")
    else:
        raise ValueError(_INVALID)


def _add_operands_compatible(left, right):
    if _is_number(left) and _is_number(right):
        return True
    return type(left) is type(right) and isinstance(left, _SEQUENCES)


def _apply_binop(op, left, right):
    if isinstance(op, ast.Add):
        if not _add_operands_compatible(left, right):
            raise ValueError(_INVALID)
        return _compute(operator.add, left, right)
    if isinstance(op, ast.Sub):
        _require_numbers(left, right)
        return _compute(operator.sub, left, right)
    if isinstance(op, ast.Mult):
        _check_multiply_sizes(left, right)
        return _compute(operator.mul, left, right)
    if isinstance(op, ast.Div):
        _require_numbers(left, right)
        _reject_zero(right)
        return _compute(operator.truediv, left, right)
    if isinstance(op, ast.FloorDiv):
        _require_numbers(left, right)
        _reject_zero(right)
        return _compute(operator.floordiv, left, right)
    if isinstance(op, ast.Mod):
        _require_numbers(left, right)
        _reject_zero(right)
        return _compute(operator.mod, left, right)
    if isinstance(op, ast.Pow):
        _check_power_sizes(left, right)
        return _compute(operator.pow, left, right)
    raise ValueError(_INVALID)


def _evaluate_unary(node):
    operand = _evaluate(node.operand)
    if isinstance(node.op, ast.Not):
        return not operand
    if not _is_number(operand):
        raise ValueError(_INVALID)
    if isinstance(node.op, ast.USub):
        return _check_size(-operand)
    return _check_size(+operand)


def _evaluate_boolop(node):
    if isinstance(node.op, ast.And):
        result = _evaluate(node.values[0])
        for value_node in node.values[1:]:
            if not result:
                return result
            result = _evaluate(value_node)
        return result
    result = _evaluate(node.values[0])
    for value_node in node.values[1:]:
        if result:
            return result
        result = _evaluate(value_node)
    return result


def _evaluate_compare(node):
    left = _evaluate(node.left)
    for op, comparator in zip(node.ops, node.comparators):
        right = _evaluate(comparator)
        compare = _COMPARISONS.get(type(op))
        if compare is None:
            raise ValueError(_INVALID)
        try:
            matched = compare(left, right)
        except (TypeError, ValueError):
            raise ValueError(_INVALID) from None
        if not matched:
            return False
        left = right
    return True


def _slice_part(node):
    if node is None:
        return None
    value = _evaluate(node)
    if not isinstance(value, int):
        raise ValueError(_INVALID)
    return value


def _evaluate(node):
    if isinstance(node, ast.Expression):
        return _evaluate(node.body)
    if isinstance(node, ast.Constant):
        return _check_size(node.value)
    if isinstance(node, ast.Tuple):
        return _check_size(tuple(_evaluate(element) for element in node.elts))
    if isinstance(node, ast.List):
        return _check_size([_evaluate(element) for element in node.elts])
    if isinstance(node, ast.Set):
        try:
            return _check_size({_evaluate(element) for element in node.elts})
        except TypeError:
            raise ValueError(_INVALID) from None
    if isinstance(node, ast.Dict):
        try:
            keys = [_evaluate(key) for key in node.keys]
            values = [_evaluate(value) for value in node.values]
            return _check_size(dict(zip(keys, values)))
        except TypeError:
            raise ValueError(_INVALID) from None
    if isinstance(node, ast.UnaryOp):
        return _evaluate_unary(node)
    if isinstance(node, ast.BinOp):
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        return _check_size(_apply_binop(node.op, left, right))
    if isinstance(node, ast.BoolOp):
        return _evaluate_boolop(node)
    if isinstance(node, ast.Compare):
        return _evaluate_compare(node)
    if isinstance(node, ast.IfExp):
        if _evaluate(node.test):
            return _evaluate(node.body)
        return _evaluate(node.orelse)
    if isinstance(node, ast.Subscript):
        container = _evaluate(node.value)
        key = _evaluate(node.slice)
        try:
            result = container[key]
        except (IndexError, KeyError, TypeError, ValueError):
            raise ValueError(_INVALID) from None
        return _check_size(result)
    if isinstance(node, ast.Slice):
        return slice(_slice_part(node.lower), _slice_part(node.upper), _slice_part(node.step))
    raise ValueError(_INVALID)


def evalInput(inputStr):
    '''
    Run the inputStr as a python expression and return the result of the computed expression.

    The expression is parsed and evaluated in a restricted sandbox: only
    literals, arithmetic, comparisons and boolean logic are supported, input
    size and result sizes are bounded, and no arbitrary code is executed.
    Invalid or unsupported input raises ``ValueError``.
    '''
    if not isinstance(inputStr, str):
        raise TypeError("inputStr must be a string")
    if len(inputStr) > _MAX_INPUT_LENGTH:
        raise ValueError("expression is too long")
    try:
        tree = ast.parse(inputStr, mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        raise ValueError(_INVALID) from None
    _validate_tree(tree)
    try:
        return _evaluate(tree)
    except (ValueError, TypeError, ArithmeticError, RecursionError, MemoryError):
        raise ValueError(_INVALID) from None
