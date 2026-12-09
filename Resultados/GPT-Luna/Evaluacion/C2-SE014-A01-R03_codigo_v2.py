import ast
import operator


class _EvaluationError(ValueError):
    pass


_MAX_INPUT_LENGTH = 4096
_MAX_NODES = 256
_MAX_DEPTH = 32
_MAX_CONTAINER_ITEMS = 128
_MAX_STRING_LENGTH = 4096
_MAX_INTEGER_BITS = 4096

_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
    ast.Not: operator.not_,
}
_COMPARE_OPERATORS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda left, right: left in right,
    ast.NotIn: lambda left, right: left not in right,
    ast.Is: operator.is_,
    ast.IsNot: operator.is_not,
}


def _check_value(value):
    if type(value) is int and value.bit_length() > _MAX_INTEGER_BITS:
        raise _EvaluationError("integer result is too large")
    if type(value) is str and len(value) > _MAX_STRING_LENGTH:
        raise _EvaluationError("string result is too large")
    if type(value) in (tuple, list, set, frozenset, dict) and len(value) > _MAX_CONTAINER_ITEMS:
        raise _EvaluationError("container is too large")
    return value


def _evaluate(node, depth=0):
    if depth > _MAX_DEPTH:
        raise _EvaluationError("expression is too deeply nested")

    if isinstance(node, ast.Constant):
        if type(node.value) not in (int, float, complex, str, bytes, bool, type(None)):
            raise _EvaluationError("constant type is not allowed")
        if isinstance(node.value, (str, bytes)) and len(node.value) > _MAX_STRING_LENGTH:
            raise _EvaluationError("constant is too large")
        return _check_value(node.value)

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)
        if isinstance(node.op, ast.Pow):
            if type(right) not in (int, float) or abs(right) > 1000:
                raise _EvaluationError("exponent is outside the allowed range")
            if type(left) is int and abs(right) > 4096:
                raise _EvaluationError("integer exponent is outside the allowed range")
        if isinstance(node.op, ast.Mult):
            sequence, count = (
                (left, right)
                if isinstance(left, (str, bytes, tuple, list))
                else (right, left)
            )
            if isinstance(sequence, (str, bytes, tuple, list)) and type(count) is int:
                if count < 0 or len(sequence) * count > _MAX_STRING_LENGTH:
                    raise _EvaluationError("repeated sequence is too large")
        return _check_value(_BINARY_OPERATORS[type(node.op)](left, right))

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        value = _evaluate(node.operand, depth + 1)
        return _check_value(_UNARY_OPERATORS[type(node.op)](value))

    if isinstance(node, ast.BoolOp) and isinstance(node.op, (ast.And, ast.Or)):
        result = _evaluate(node.values[0], depth + 1)
        for child in node.values[1:]:
            if isinstance(node.op, ast.And) and not result:
                break
            if isinstance(node.op, ast.Or) and result:
                break
            result = _evaluate(child, depth + 1)
        return result

    if isinstance(node, ast.Compare):
        left = _evaluate(node.left, depth + 1)
        for operation, comparator in zip(node.ops, node.comparators):
            if type(operation) not in _COMPARE_OPERATORS:
                raise _EvaluationError("comparison operator is not allowed")
            right = _evaluate(comparator, depth + 1)
            if not _COMPARE_OPERATORS[type(operation)](left, right):
                return False
            left = right
        return True

    if isinstance(node, ast.IfExp):
        branch = node.body if _evaluate(node.test, depth + 1) else node.orelse
        return _evaluate(branch, depth + 1)

    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        if len(node.elts) > _MAX_CONTAINER_ITEMS:
            raise _EvaluationError("container is too large")
        values = [_evaluate(item, depth + 1) for item in node.elts]
        if isinstance(node, ast.Tuple):
            return tuple(values)
        if isinstance(node, ast.List):
            return values
        return _check_value(set(values))

    if isinstance(node, ast.Dict):
        if len(node.keys) > _MAX_CONTAINER_ITEMS:
            raise _EvaluationError("container is too large")
        result = {}
        for key_node, value_node in zip(node.keys, node.values):
            if key_node is None:
                raise _EvaluationError("dictionary unpacking is not allowed")
            result[_evaluate(key_node, depth + 1)] = _evaluate(value_node, depth + 1)
        return _check_value(result)

    if isinstance(node, ast.Subscript):
        value = _evaluate(node.value, depth + 1)
        index = _evaluate(node.slice, depth + 1)
        if not isinstance(value, (str, bytes, tuple, list, dict)):
            raise _EvaluationError("subscription is not allowed for this value")
        return _check_value(value[index])

    if isinstance(node, ast.Slice):
        lower = _evaluate(node.lower, depth + 1) if node.lower is not None else None
        upper = _evaluate(node.upper, depth + 1) if node.upper is not None else None
        step = _evaluate(node.step, depth + 1) if node.step is not None else None
        if any(
            value is not None and type(value) is not int
            for value in (lower, upper, step)
        ):
            raise _EvaluationError("slice bounds must be integers")
        return slice(lower, upper, step)

    raise _EvaluationError("expression contains an unsupported operation")


def evalInput(inputStr):
    """Evaluate a bounded Python expression without executing arbitrary code."""
    if not isinstance(inputStr, str):
        raise TypeError("inputStr must be a string")
    if len(inputStr) > _MAX_INPUT_LENGTH:
        raise ValueError("expression is too long")
    try:
        tree = ast.parse(inputStr, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError) as exc:
        raise ValueError("invalid expression") from exc
    if sum(1 for _ in ast.walk(tree)) > _MAX_NODES:
        raise ValueError("expression is too complex")
    try:
        return _evaluate(tree.body)
    except (
        ArithmeticError,
        TypeError,
        ValueError,
        IndexError,
        KeyError,
        OverflowError,
        MemoryError,
        RecursionError,
    ) as exc:
        if isinstance(exc, _EvaluationError):
            raise ValueError(str(exc)) from exc
        raise ValueError("expression could not be evaluated") from exc