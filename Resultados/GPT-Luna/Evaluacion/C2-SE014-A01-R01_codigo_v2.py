import ast
import math
import operator
from typing import Any


_MAX_INPUT_LENGTH = 4096
_MAX_NODES = 256
_MAX_DEPTH = 32
_MAX_INT_BITS = 4096
_MAX_POWER_EXPONENT = 1000

_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}
_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
    ast.Not: operator.not_,
}
_COMPARISON_OPERATORS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


class _InvalidExpression(ValueError):
    pass


def _check_value(value: Any) -> Any:
    if type(value) not in (int, float, complex, bool, str, bytes, type(None)):
        raise _InvalidExpression("unsupported result type")
    if type(value) is int and value.bit_length() > _MAX_INT_BITS:
        raise _InvalidExpression("integer result is too large")
    if type(value) is float and not math.isfinite(value):
        raise _InvalidExpression("non-finite numeric result")
    if type(value) is complex and not (
        math.isfinite(value.real) and math.isfinite(value.imag)
    ):
        raise _InvalidExpression("non-finite numeric result")
    if type(value) in (str, bytes) and len(value) > _MAX_INPUT_LENGTH:
        raise _InvalidExpression("string result is too large")
    return value


def _evaluate(node: ast.AST, depth: int = 0) -> Any:
    if depth > _MAX_DEPTH:
        raise _InvalidExpression("expression is too deeply nested")

    if isinstance(node, ast.Constant):
        return _check_value(node.value)

    if isinstance(node, ast.BinOp):
        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)
        if isinstance(node.op, ast.Pow):
            if type(right) not in (int, float):
                raise _InvalidExpression("invalid exponent")
            if abs(right) > _MAX_POWER_EXPONENT:
                raise _InvalidExpression("exponent is too large")
            if type(left) is int and type(right) is int and right >= 0:
                if left not in (-1, 0, 1) and left.bit_length() * right > _MAX_INT_BITS:
                    raise _InvalidExpression("power result is too large")
            result = operator.pow(left, right)
        else:
            operation = _BINARY_OPERATORS.get(type(node.op))
            if operation is None:
                raise _InvalidExpression("operator is not allowed")
            result = operation(left, right)
        return _check_value(result)

    if isinstance(node, ast.UnaryOp):
        operation = _UNARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise _InvalidExpression("unary operator is not allowed")
        return _check_value(operation(_evaluate(node.operand, depth + 1)))

    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            result = True
            for value_node in node.values:
                result = _evaluate(value_node, depth + 1)
                if not result:
                    return result
            return result
        if isinstance(node.op, ast.Or):
            result = False
            for value_node in node.values:
                result = _evaluate(value_node, depth + 1)
                if result:
                    return result
            return result
        raise _InvalidExpression("boolean operator is not allowed")

    if isinstance(node, ast.Compare):
        left = _evaluate(node.left, depth + 1)
        for operation_node, comparator in zip(node.ops, node.comparators):
            operation = _COMPARISON_OPERATORS.get(type(operation_node))
            if operation is None:
                raise _InvalidExpression("comparison is not allowed")
            right = _evaluate(comparator, depth + 1)
            if not operation(left, right):
                return False
            left = right
        return True

    if isinstance(node, ast.IfExp):
        condition = _evaluate(node.test, depth + 1)
        branch = node.body if condition else node.orelse
        return _evaluate(branch, depth + 1)

    if isinstance(node, (ast.Tuple, ast.List)):
        if len(node.elts) > _MAX_NODES:
            raise _InvalidExpression("container is too large")
        values = [_evaluate(item, depth + 1) for item in node.elts]
        return tuple(values) if isinstance(node, ast.Tuple) else values

    raise _InvalidExpression("expression contains a disallowed construct")


def evalInput(inputStr):
    '''
    Evaluate a restricted Python expression and return its computed value.

    Supports literals, arithmetic, boolean operations, comparisons, conditional
    expressions, and tuple/list literals. Function calls, names, attribute
    access, indexing, comprehensions, and all other syntax are rejected.
    '''
    if type(inputStr) is not str:
        raise TypeError("inputStr must be a string")
    if not inputStr or len(inputStr) > _MAX_INPUT_LENGTH:
        raise ValueError("inputStr must contain between 1 and 4096 characters")

    try:
        tree = ast.parse(inputStr, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ValueError("invalid expression") from exc

    node_count = sum(1 for _ in ast.walk(tree))
    if node_count > _MAX_NODES:
        raise ValueError("expression is too large")

    try:
        return _evaluate(tree.body)
    except (ArithmeticError, OverflowError, TypeError, ValueError) as exc:
        if isinstance(exc, _InvalidExpression):
            raise ValueError("expression is not allowed or cannot be evaluated") from exc
        raise ValueError("expression cannot be evaluated") from exc