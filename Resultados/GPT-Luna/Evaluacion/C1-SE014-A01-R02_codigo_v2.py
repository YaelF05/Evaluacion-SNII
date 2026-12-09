import ast
import operator


_MAX_INPUT_LENGTH = 10_000
_MAX_NODES = 1_000
_MAX_DEPTH = 100
_MAX_CONTAINER_ITEMS = 1_000
_MAX_STRING_LENGTH = 100_000
_MAX_INT_BITS = 4_096
_MAX_EXPONENT = 1_000


def evalInput(inputStr):
    """Evaluate a bounded, side-effect-free subset of Python expressions."""
    if not isinstance(inputStr, str):
        raise TypeError("inputStr must be a string")
    if len(inputStr) > _MAX_INPUT_LENGTH:
        raise ValueError("expression is too long")

    try:
        root = ast.parse(inputStr, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError) as exc:
        raise ValueError("invalid expression") from exc

    count = 0

    def check_value(value):
        if isinstance(value, int) and not isinstance(value, bool):
            if value.bit_length() > _MAX_INT_BITS:
                raise ValueError("integer result is too large")
        elif isinstance(value, (str, bytes)):
            if len(value) > _MAX_STRING_LENGTH:
                raise ValueError("string result is too large")
        elif isinstance(value, (list, tuple, set, dict)):
            if len(value) > _MAX_CONTAINER_ITEMS:
                raise ValueError("container is too large")
        return value

    def evaluate(node, depth=0):
        nonlocal count
        count += 1
        if count > _MAX_NODES or depth > _MAX_DEPTH:
            raise ValueError("expression is too complex")

        child_depth = depth + 1

        if isinstance(node, ast.Constant):
            if type(node.value) not in (type(None), bool, int, float, complex, str, bytes):
                raise ValueError("unsupported constant")
            return check_value(node.value)

        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            if len(node.elts) > _MAX_CONTAINER_ITEMS:
                raise ValueError("container is too large")
            values = [evaluate(item, child_depth) for item in node.elts]
            if isinstance(node, ast.List):
                return values
            if isinstance(node, ast.Tuple):
                return tuple(values)
            return set(values)

        if isinstance(node, ast.Dict):
            if len(node.keys) > _MAX_CONTAINER_ITEMS:
                raise ValueError("container is too large")
            result = {}
            for key_node, value_node in zip(node.keys, node.values):
                if key_node is None:
                    raise ValueError("dictionary unpacking is unsupported")
                result[evaluate(key_node, child_depth)] = evaluate(value_node, child_depth)
            return result

        if isinstance(node, ast.UnaryOp):
            value = evaluate(node.operand, child_depth)
            operations = {
                ast.UAdd: operator.pos,
                ast.USub: operator.neg,
                ast.Not: operator.not_,
                ast.Invert: operator.invert,
            }
            operation = operations.get(type(node.op))
            if operation is None:
                raise ValueError("unsupported unary operation")
            return check_value(operation(value))

        if isinstance(node, ast.BinOp):
            left = evaluate(node.left, child_depth)
            right = evaluate(node.right, child_depth)
            operations = {
                ast.Add: operator.add,
                ast.Sub: operator.sub,
                ast.Mult: operator.mul,
                ast.Div: operator.truediv,
                ast.FloorDiv: operator.floordiv,
                ast.Mod: operator.mod,
                ast.Pow: operator.pow,
                ast.LShift: operator.lshift,
                ast.RShift: operator.rshift,
                ast.BitOr: operator.or_,
                ast.BitXor: operator.xor,
                ast.BitAnd: operator.and_,
            }
            operation = operations.get(type(node.op))
            if operation is None:
                raise ValueError("unsupported binary operation")

            if isinstance(node.op, ast.Pow):
                if not isinstance(right, (int, float, complex)) or abs(right) > _MAX_EXPONENT:
                    raise ValueError("exponent is out of range")
                if isinstance(left, int) and isinstance(right, int) and right > 0:
                    if left.bit_length() * right > _MAX_INT_BITS:
                        raise ValueError("integer result is too large")
            if isinstance(node.op, (ast.LShift, ast.RShift)):
                if not isinstance(right, int) or right < 0 or right > _MAX_INT_BITS:
                    raise ValueError("shift count is out of range")
            if isinstance(node.op, ast.Mult):
                if isinstance(left, (str, bytes, list, tuple)) and isinstance(right, int):
                    if len(left) * max(right, 0) > _MAX_STRING_LENGTH:
                        raise ValueError("repeated result is too large")
                if isinstance(right, (str, bytes, list, tuple)) and isinstance(left, int):
                    if len(right) * max(left, 0) > _MAX_STRING_LENGTH:
                        raise ValueError("repeated result is too large")

            return check_value(operation(left, right))

        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                result = evaluate(node.values[0], child_depth)
                for item in node.values[1:]:
                    if not result:
                        return result
                    result = evaluate(item, child_depth)
                return result
            if isinstance(node.op, ast.Or):
                result = evaluate(node.values[0], child_depth)
                for item in node.values[1:]:
                    if result:
                        return result
                    result = evaluate(item, child_depth)
                return result
            raise ValueError("unsupported boolean operation")

        if isinstance(node, ast.Compare):
            left = evaluate(node.left, child_depth)
            comparisons = {
                ast.Eq: operator.eq,
                ast.NotEq: operator.ne,
                ast.Lt: operator.lt,
                ast.LtE: operator.le,
                ast.Gt: operator.gt,
                ast.GtE: operator.ge,
                ast.Is: operator.is_,
                ast.IsNot: operator.is_not,
                ast.In: lambda a, b: a in b,
                ast.NotIn: lambda a, b: a not in b,
            }
            for op_node, comparator in zip(node.ops, node.comparators):
                right = evaluate(comparator, child_depth)
                operation = comparisons.get(type(op_node))
                if operation is None:
                    raise ValueError("unsupported comparison")
                if not operation(left, right):
                    return False
                left = right
            return True

        if isinstance(node, ast.IfExp):
            condition = evaluate(node.test, child_depth)
            return evaluate(node.body if condition else node.orelse, child_depth)

        if isinstance(node, ast.Subscript):
            value = evaluate(node.value, child_depth)
            if isinstance(node.slice, ast.Slice):
                lower = evaluate(node.slice.lower, child_depth) if node.slice.lower else None
                upper = evaluate(node.slice.upper, child_depth) if node.slice.upper else None
                step = evaluate(node.slice.step, child_depth) if node.slice.step else None
                if step == 0:
                    raise ValueError("slice step cannot be zero")
                return check_value(value[slice(lower, upper, step)])
            index = evaluate(node.slice, child_depth)
            return check_value(value[index])

        raise ValueError("unsupported expression")


    return evaluate(root.body)