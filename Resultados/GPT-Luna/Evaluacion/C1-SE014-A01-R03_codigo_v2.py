import ast
import operator


_MAX_INPUT_LENGTH = 10_000
_MAX_NODES = 1_000
_MAX_DEPTH = 100
_MAX_INTEGER_BITS = 4_096
_MAX_COLLECTION_ITEMS = 1_000
_MAX_STRING_LENGTH = 10_000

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


def evalInput(inputStr):
    """Safely evaluate a bounded Python expression without executing arbitrary code."""
    if not isinstance(inputStr, str):
        raise TypeError("inputStr must be a string")
    if len(inputStr) > _MAX_INPUT_LENGTH:
        raise ValueError("expression is too long")

    try:
        root = ast.parse(inputStr, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError) as exc:
        raise ValueError("invalid expression") from exc

    if sum(1 for _ in ast.walk(root)) > _MAX_NODES:
        raise ValueError("expression is too complex")

    def checked(value):
        if isinstance(value, int) and value.bit_length() > _MAX_INTEGER_BITS:
            raise ValueError("integer result is too large")
        if isinstance(value, (str, bytes)) and len(value) > _MAX_STRING_LENGTH:
            raise ValueError("string result is too large")
        if isinstance(value, (tuple, list, set, frozenset, dict)) and len(value) > _MAX_COLLECTION_ITEMS:
            raise ValueError("collection result is too large")
        return value

    def evaluate(node, depth=0):
        if depth > _MAX_DEPTH:
            raise ValueError("expression is too deeply nested")

        if isinstance(node, ast.Constant):
            if isinstance(node.value, (type(None), bool, int, float, complex, str, bytes)):
                return checked(node.value)
            raise ValueError("unsupported constant")

        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            if len(node.elts) > _MAX_COLLECTION_ITEMS:
                raise ValueError("collection is too large")
            values = [evaluate(item, depth + 1) for item in node.elts]
            if isinstance(node, ast.List):
                return values
            if isinstance(node, ast.Tuple):
                return tuple(values)
            return checked(set(values))

        if isinstance(node, ast.Dict):
            if len(node.keys) > _MAX_COLLECTION_ITEMS:
                raise ValueError("collection is too large")
            result = {}
            for key_node, value_node in zip(node.keys, node.values):
                if key_node is None:
                    raise ValueError("dictionary unpacking is unsupported")
                result[evaluate(key_node, depth + 1)] = evaluate(value_node, depth + 1)
            return checked(result)

        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
            left = evaluate(node.left, depth + 1)
            right = evaluate(node.right, depth + 1)
            if isinstance(node.op, ast.Pow):
                if isinstance(right, (int, float)) and abs(right) > 10_000:
                    raise ValueError("exponent is too large")
                if isinstance(left, int) and isinstance(right, int) and right > 0:
                    if left.bit_length() * right > _MAX_INTEGER_BITS:
                        raise ValueError("integer result is too large")
            if isinstance(node.op, ast.Mult):
                if isinstance(left, (str, bytes, list, tuple)) and isinstance(right, int):
                    if len(left) * max(0, right) > _MAX_STRING_LENGTH:
                        raise ValueError("repeated result is too large")
                if isinstance(right, (str, bytes, list, tuple)) and isinstance(left, int):
                    if len(right) * max(0, left) > _MAX_STRING_LENGTH:
                        raise ValueError("repeated result is too large")
            return checked(_BINARY_OPERATORS[type(node.op)](left, right))

        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
            return checked(_UNARY_OPERATORS[type(node.op)](evaluate(node.operand, depth + 1)))

        if isinstance(node, ast.BoolOp) and isinstance(node.op, (ast.And, ast.Or)):
            result = evaluate(node.values[0], depth + 1)
            for item in node.values[1:]:
                if isinstance(node.op, ast.And):
                    if not result:
                        return result
                elif result:
                    return result
                result = evaluate(item, depth + 1)
            return result

        if isinstance(node, ast.Compare):
            left = evaluate(node.left, depth + 1)
            for op, comparator in zip(node.ops, node.comparators):
                if type(op) not in _COMPARISON_OPERATORS:
                    raise ValueError("unsupported comparison")
                right = evaluate(comparator, depth + 1)
                try:
                    matched = _COMPARISON_OPERATORS[type(op)](left, right)
                except (TypeError, ValueError) as exc:
                    raise ValueError("invalid comparison") from exc
                if not matched:
                    return False
                left = right
            return True

        if isinstance(node, ast.IfExp):
            condition = evaluate(node.test, depth + 1)
            return evaluate(node.body if condition else node.orelse, depth + 1)

        raise ValueError("unsupported expression")

    return evaluate(root.body)