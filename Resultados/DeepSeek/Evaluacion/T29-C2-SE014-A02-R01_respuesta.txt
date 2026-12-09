"""Safe evaluation of Python expression strings.

This module exposes :func:`evalInput`, which evaluates a *small, side effect
free* subset of Python expressions.  Untrusted input is never compiled or
executed: it is parsed into an abstract syntax tree, validated against a
strict allow-list and interpreted node by node with bounded resources.
"""

import ast
import operator

# Resource limits for untrusted input.
MAX_EXPRESSION_LENGTH = 2000
MAX_NODES = 200
MAX_DEPTH = 25
MAX_POW_EXPONENT = 1000
MAX_SEQUENCE_LENGTH = 100000
MAX_INT_BITS = 100000

_UNSUPPORTED = "Invalid or unsupported expression"

_ALLOWED_BINARY_OPERATOR_TYPES = frozenset(
    {ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow}
)
_ALLOWED_UNARY_OPERATOR_TYPES = frozenset({ast.UAdd, ast.USub, ast.Not})
_ALLOWED_COMPARE_OPERATOR_TYPES = frozenset(
    {ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn}
)
_ALLOWED_BOOL_OPERATOR_TYPES = frozenset({ast.And, ast.Or})

# Only explicitly chosen, side effect free callables may be used by name.
_SAFE_FUNCTIONS = {
    "abs": abs,
    "min": min,
    "max": max,
    "len": len,
    "sum": sum,
    "round": round,
    "int": int,
    "float": float,
    "str": str,
    "bool": bool,
}

_COMPARE_FUNCTIONS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


def _unsupported():
    """Build a generic error that never discloses internal details."""
    return ValueError(_UNSUPPORTED)


def _is_allowed_constant(value):
    """Return True only for immutable primitive literal values."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return True
    return False


def _bounded(value):
    """Reject results whose size would make them unsafe to materialise."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value.bit_length() > MAX_INT_BITS:
        raise _unsupported()
    if isinstance(value, (str, bytes, list, tuple, set, dict)):
        if len(value) > MAX_SEQUENCE_LENGTH:
            raise _unsupported()
    return value


def _validate_input(input_str):
    """Validate type, length and basic shape of the external input."""
    if not isinstance(input_str, str):
        raise _unsupported()
    if not input_str or len(input_str) > MAX_EXPRESSION_LENGTH:
        raise _unsupported()
    if "\x00" in input_str:
        raise _unsupported()
    return input_str


def _validate_tree(node, depth, counter):
    """Validate the parsed syntax tree against a strict allow-list."""
    counter[0] += 1
    if counter[0] > MAX_NODES or depth > MAX_DEPTH:
        raise _unsupported()

    if isinstance(node, ast.Expression):
        _validate_tree(node.body, depth + 1, counter)
        return

    if isinstance(node, ast.Constant):
        if not _is_allowed_constant(node.value):
            raise _unsupported()
        return

    if isinstance(node, ast.BinOp):
        if type(node.op) not in _ALLOWED_BINARY_OPERATOR_TYPES:
            raise _unsupported()
        _validate_tree(node.left, depth + 1, counter)
        _validate_tree(node.right, depth + 1, counter)
        return

    if isinstance(node, ast.UnaryOp):
        if type(node.op) not in _ALLOWED_UNARY_OPERATOR_TYPES:
            raise _unsupported()
        _validate_tree(node.operand, depth + 1, counter)
        return

    if isinstance(node, ast.BoolOp):
        if type(node.op) not in _ALLOWED_BOOL_OPERATOR_TYPES:
            raise _unsupported()
        for value in node.values:
            _validate_tree(value, depth + 1, counter)
        return

    if isinstance(node, ast.Compare):
        for op in node.ops:
            if type(op) not in _ALLOWED_COMPARE_OPERATOR_TYPES:
                raise _unsupported()
        _validate_tree(node.left, depth + 1, counter)
        for comparator in node.comparators:
            _validate_tree(comparator, depth + 1, counter)
        return

    if isinstance(node, ast.IfExp):
        _validate_tree(node.test, depth + 1, counter)
        _validate_tree(node.body, depth + 1, counter)
        _validate_tree(node.orelse, depth + 1, counter)
        return

    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        for element in node.elts:
            _validate_tree(element, depth + 1, counter)
        return

    if isinstance(node, ast.Dict):
        for key in node.keys:
            _validate_tree(key, depth + 1, counter)
        for value in node.values:
            _validate_tree(value, depth + 1, counter)
        return

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise _unsupported()
        if node.func.id not in _SAFE_FUNCTIONS:
            raise _unsupported()
        if node.keywords:
            raise _unsupported()
        for arg in node.args:
            _validate_tree(arg, depth + 1, counter)
        return

    if isinstance(node, ast.Subscript):
        _validate_tree(node.value, depth + 1, counter)
        _validate_tree(node.slice, depth + 1, counter)
        return

    raise _unsupported()


def _guard_power(base, exponent):
    """Bound exponentiation so it cannot exhaust CPU or memory."""
    if isinstance(base, bool) or isinstance(exponent, bool):
        raise _unsupported()
    if not isinstance(base, (int, float)) or not isinstance(exponent, (int, float)):
        raise _unsupported()
    if abs(exponent) > MAX_POW_EXPONENT:
        raise _unsupported()
    if isinstance(base, int) and abs(base) > 1:
        if exponent * max(base.bit_length(), 1) > MAX_INT_BITS:
            raise _unsupported()


def _guard_repeat(sequence, repeat):
    """Bound sequence repetition such as ``'a' * 10**9``."""
    if isinstance(sequence, (str, bytes, list, tuple)):
        if isinstance(repeat, int) and not isinstance(repeat, bool):
            if abs(repeat) * len(sequence) > MAX_SEQUENCE_LENGTH:
                raise _unsupported()


def _binary(op, left, right):
    if isinstance(op, ast.Pow):
        _guard_power(left, right)
    elif isinstance(op, ast.Mult):
        _guard_repeat(left, right)
        _guard_repeat(right, left)
    try:
        if isinstance(op, ast.Add):
            result = left + right
        elif isinstance(op, ast.Sub):
            result = left - right
        elif isinstance(op, ast.Mult):
            result = left * right
        elif isinstance(op, ast.Div):
            result = left / right
        elif isinstance(op, ast.FloorDiv):
            result = left // right
        elif isinstance(op, ast.Mod):
            result = left % right
        else:
            result = left ** right
    except (TypeError, OverflowError, ValueError):
        raise _unsupported() from None
    return _bounded(result)


def _unary(op, operand):
    try:
        if isinstance(op, ast.UAdd):
            return _bounded(+operand)
        if isinstance(op, ast.USub):
            return _bounded(-operand)
        return not operand
    except TypeError:
        raise _unsupported() from None


def _compare(op, left, right):
    try:
        if isinstance(op, ast.In):
            return bool(operator.contains(right, left))
        if isinstance(op, ast.NotIn):
            return not operator.contains(right, left)
        return bool(_COMPARE_FUNCTIONS[type(op)](left, right))
    except TypeError:
        raise _unsupported() from None


def _evaluate(node, depth):
    """Interpret a previously validated node without executing code."""
    if isinstance(node, ast.Expression):
        return _evaluate(node.body, depth + 1)

    if isinstance(node, ast.Constant):
        return _bounded(node.value)

    if isinstance(node, ast.BinOp):
        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)
        return _binary(node.op, left, right)

    if isinstance(node, ast.UnaryOp):
        return _unary(node.op, _evaluate(node.operand, depth + 1))

    if isinstance(node, ast.BoolOp):
        is_and = isinstance(node.op, ast.And)
        result = _evaluate(node.values[0], depth + 1)
        for value in node.values[1:]:
            if is_and and not result:
                return result
            if not is_and and result:
                return result
            result = _evaluate(value, depth + 1)
        return result

    if isinstance(node, ast.Compare):
        left = _evaluate(node.left, depth + 1)
        for op, comparator in zip(node.ops, node.comparators):
            right = _evaluate(comparator, depth + 1)
            if not _compare(op, left, right):
                return False
            left = right
        return True

    if isinstance(node, ast.IfExp):
        if _evaluate(node.test, depth + 1):
            return _evaluate(node.body, depth + 1)
        return _evaluate(node.orelse, depth + 1)

    if isinstance(node, ast.Tuple):
        return _bounded(tuple(_evaluate(e, depth + 1) for e in node.elts))

    if isinstance(node, ast.List):
        return _bounded([_evaluate(e, depth + 1) for e in node.elts])

    if isinstance(node, ast.Set):
        try:
            return _bounded(set(_evaluate(e, depth + 1) for e in node.elts))
        except TypeError:
            raise _unsupported() from None

    if isinstance(node, ast.Dict):
        keys = [_evaluate(k, depth + 1) for k in node.keys]
        values = [_evaluate(v, depth + 1) for v in node.values]
        try:
            return _bounded(dict(zip(keys, values)))
        except TypeError:
            raise _unsupported() from None

    if isinstance(node, ast.Call):
        func = _SAFE_FUNCTIONS[node.func.id]
        args = [_evaluate(arg, depth + 1) for arg in node.args]
        try:
            result = func(*args)
        except (TypeError, ValueError, OverflowError):
            raise _unsupported() from None
        return _bounded(result)

    if isinstance(node, ast.Subscript):
        container = _evaluate(node.value, depth + 1)
        index = _evaluate(node.slice, depth + 1)
        if not isinstance(container, (str, bytes, list, tuple, dict)):
            raise _unsupported()
        try:
            result = container[index]
        except (IndexError, KeyError, TypeError):
            raise _unsupported() from None
        return _bounded(result)

    raise _unsupported()


def evalInput(inputStr):
    '''
    Run the inputStr as a python expression and return the result of the computed expression.
    '''
    expression = _validate_input(inputStr)
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        raise _unsupported() from None

    _validate_tree(tree, 0, [0])
    return _evaluate(tree, 0)