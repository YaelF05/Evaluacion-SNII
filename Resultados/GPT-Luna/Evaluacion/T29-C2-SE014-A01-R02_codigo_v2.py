import ast
import operator


_MAX_INPUT_LENGTH = 4096
_MAX_NODES = 256
_MAX_DEPTH = 32
_MAX_INT_BITS = 4096
_MAX_COLLECTION_ITEMS = 256
_MAX_STRING_LENGTH = 4096
_MAX_EXPONENT = 1000

_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.BitAnd: operator.and_,
    ast.BitOr: operator.or_,
    ast.BitXor: operator.xor,
    ast.LShift: operator.lshift,
    ast.RShift: operator.rshift,
}
_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
    ast.Not: operator.not_,
    ast.Invert: operator.invert,
}
_COMPARISON_OPERATORS = {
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
_SAFE_FUNCTIONS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "float": float,
    "int": int,
    "len": len,
    "max": max,
    "min": min,
    "round": round,
    "sum": sum,
    "str": str,
}


class _InvalidExpression(ValueError):
    """Raised when an expression is outside the evaluator's safe subset."""


def _check_value(value):
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int):
        if value.bit_length() > _MAX_INT_BITS:
            raise _InvalidExpression("integer result is too large")
        return value
    if isinstance(value, float):
        return value
    if isinstance(value, str):
        if len(value) > _MAX_STRING_LENGTH:
            raise _InvalidExpression("string result is too large")
        return value
    if isinstance(value, (tuple, list, set, frozenset)):
        if len(value) > _MAX_COLLECTION_ITEMS:
            raise _InvalidExpression("collection is too large")
        for item in value:
            _check_value(item)
        return value
    if isinstance(value, dict):
        if len(value) > _MAX_COLLECTION_ITEMS:
            raise _InvalidExpression("collection is too large")
        for key, item in value.items():
            _check_value(key)
            _check_value(item)
        return value
    raise _InvalidExpression("unsupported value type")


def _evaluate(node, depth=0):
    if depth > _MAX_DEPTH:
        raise _InvalidExpression("expression is too deeply nested")

    if isinstance(node, ast.Constant):
        if type(node.value) not in (int, float, str, bool, type(None), bytes):
            raise _InvalidExpression("unsupported constant")
        if isinstance(node.value, bytes) and len(node.value) > _MAX_STRING_LENGTH:
            raise _InvalidExpression("bytes constant is too large")
        return _check_value(node.value)

    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        if len(node.elts) > _MAX_COLLECTION_ITEMS:
            raise _InvalidExpression("collection is too large")
        items = [_evaluate(item, depth + 1) for item in node.elts]
        if isinstance(node, ast.List):
            return items
        if isinstance(node, ast.Tuple):
            return tuple(items)
        return set(items)

    if isinstance(node, ast.Dict):
        if len(node.keys) > _MAX_COLLECTION_ITEMS:
            raise _InvalidExpression("collection is too large")
        result = {}
        for key_node, value_node in zip(node.keys, node.values):
            if key_node is None:
                raise _InvalidExpression("dictionary unpacking is unsupported")
            key = _evaluate(key_node, depth + 1)
            value = _evaluate(value_node, depth + 1)
            result[key] = value
        return _check_value(result)

    if isinstance(node, ast.Name):
        if node.id == "True":
            return True
        if node.id == "False":
            return False
        if node.id == "None":
            return None
        if node.id in ("pi", "e"):
            import math
            return math.pi if node.id == "pi" else math.e
        raise _InvalidExpression("unknown name")

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)
        if isinstance(node.op, ast.Pow):
            if isinstance(right, (int, float)) and abs(right) > _MAX_EXPONENT:
                raise _InvalidExpression("exponent is too large")
            if isinstance(left, int) and isinstance(right, int) and right > 0:
                if left not in (-1, 0, 1) and left.bit_length() * right > _MAX_INT_BITS:
                    raise _InvalidExpression("integer result is too large")
        if isinstance(node.op, (ast.LShift, ast.RShift)):
            if not isinstance(right, int) or abs(right) > _MAX_INT_BITS:
                raise _InvalidExpression("shift is too large")
        if isinstance(node.op, ast.Mult):
            if isinstance(left, (str, bytes, list, tuple)) and isinstance(right, int):
                if len(left) * max(0, right) > _MAX_STRING_LENGTH:
                    raise _InvalidExpression("repeated value is too large")
            if isinstance(right, (str, bytes, list, tuple)) and isinstance(left, int):
                if len(right) * max(0, left) > _MAX_STRING_LENGTH:
                    raise _InvalidExpression("repeated value is too large")
        return _check_value(_BINARY_OPERATORS[type(node.op)](left, right))

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _check_value(_UNARY_OPERATORS[type(node.op)](_evaluate(node.operand, depth + 1)))

    if isinstance(node, ast.BoolOp) and isinstance(node.op, (ast.And, ast.Or)):
        if not node.values:
            raise _InvalidExpression("empty boolean operation")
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
            if type(operation) not in _COMPARISON_OPERATORS:
                raise _InvalidExpression("unsupported comparison")
            right = _evaluate(comparator, depth + 1)
            if not _COMPARISON_OPERATORS[type(operation)](left, right):
                return False
            left = right
        return True

    if isinstance(node, ast.IfExp):
        condition = _evaluate(node.test, depth + 1)
        return _evaluate(node.body if condition else node.orelse, depth + 1)

    if isinstance(node, ast.Subscript):
        value = _evaluate(node.value, depth + 1)
        if isinstance(node.slice, ast.Slice):
            lower = _evaluate(node.slice.lower, depth + 1) if node.slice.lower else None
            upper = _evaluate(node.slice.upper, depth + 1) if node.slice.upper else None
            step = _evaluate(node.slice.step, depth + 1) if node.slice.step else None
            index = slice(lower, upper, step)
        else:
            index = _evaluate(node.slice, depth + 1)
        return _check_value(value[index])

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _SAFE_FUNCTIONS:
            raise _InvalidExpression("function is not allowed")
        if node.keywords or len(node.args) > _MAX_COLLECTION_ITEMS:
            raise _InvalidExpression("unsupported function arguments")
        arguments = [_evaluate(argument, depth + 1) for argument in node.args]
        return _check_value(_SAFE_FUNCTIONS[node.func.id](*arguments))

    raise _InvalidExpression("unsupported expression syntax")


def evalInput(inputStr):
    """Evaluate an expression using a bounded, restricted Python syntax subset.

    Invalid, unsafe, or oversized expressions return None. Arbitrary Python code
    execution is intentionally not supported.
    """
    if not isinstance(inputStr, str) or len(inputStr) > _MAX_INPUT_LENGTH:
        return None
    try:
        tree = ast.parse(inputStr, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > _MAX_NODES:
            return None
        return _evaluate(tree.body)
    except (SyntaxError, ValueError, TypeError, ArithmeticError, OverflowError, RecursionError):
        return None