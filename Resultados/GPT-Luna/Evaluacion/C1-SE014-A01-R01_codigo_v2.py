def evalInput(inputStr):
    """Evaluate a bounded Python expression without executing arbitrary code."""
    import ast
    import math
    import operator

    if not isinstance(inputStr, str) or len(inputStr) > 4096:
        raise ValueError("input must be a string of at most 4096 characters")

    try:
        tree = ast.parse(inputStr, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ValueError("invalid expression") from exc

    allowed_binary = {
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
    allowed_unary = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
        ast.Not: operator.not_,
        ast.Invert: operator.invert,
    }
    allowed_compare = {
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

    nodes = list(ast.walk(tree))
    if len(nodes) > 512 or any(isinstance(node, (ast.Call, ast.Attribute, ast.Subscript,
                                                   ast.Lambda, ast.NamedExpr, ast.Await,
                                                   ast.Yield, ast.ListComp, ast.SetComp,
                                                   ast.DictComp, ast.GeneratorExp))
                               for node in nodes):
        raise ValueError("expression is not allowed")

    def checked(value):
        if isinstance(value, int) and value.bit_length() > 4096:
            raise ValueError("integer result is too large")
        if isinstance(value, (str, bytes, list, tuple, dict, set)) and len(value) > 10000:
            raise ValueError("result is too large")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("non-finite result")
        return value

    def evaluate(node, depth=0):
        if depth > 64:
            raise ValueError("expression is too deeply nested")

        if isinstance(node, ast.Expression):
            return evaluate(node.body, depth + 1)
        if isinstance(node, ast.Constant):
            if type(node.value) not in (int, float, complex, str, bytes, bool, type(None)):
                raise ValueError("constant type is not allowed")
            return checked(node.value)
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            values = [evaluate(item, depth + 1) for item in node.elts]
            if len(values) > 10000:
                raise ValueError("container is too large")
            if isinstance(node, ast.List):
                return values
            if isinstance(node, ast.Tuple):
                return tuple(values)
            return set(values)
        if isinstance(node, ast.Dict):
            if len(node.keys) > 10000:
                raise ValueError("container is too large")
            return {
                evaluate(key, depth + 1): evaluate(value, depth + 1)
                for key, value in zip(node.keys, node.values)
            }
        if isinstance(node, ast.UnaryOp) and type(node.op) in allowed_unary:
            return checked(allowed_unary[type(node.op)](evaluate(node.operand, depth + 1)))
        if isinstance(node, ast.BinOp) and type(node.op) in allowed_binary:
            left = evaluate(node.left, depth + 1)
            right = evaluate(node.right, depth + 1)
            if isinstance(node.op, ast.Pow):
                if not isinstance(right, (int, float)) or abs(right) > 1000:
                    raise ValueError("exponent is too large")
            if isinstance(node.op, (ast.Mult, ast.LShift, ast.RShift)) and isinstance(right, int):
                if abs(right) > 10000:
                    raise ValueError("operation is too large")
            return checked(allowed_binary[type(node.op)](left, right))
        if isinstance(node, ast.BoolOp):
            values = node.values
            result = evaluate(values[0], depth + 1)
            for item in values[1:]:
                if isinstance(node.op, ast.And) and not result:
                    break
                if isinstance(node.op, ast.Or) and result:
                    break
                result = evaluate(item, depth + 1)
            return result
        if isinstance(node, ast.Compare):
            left = evaluate(node.left, depth + 1)
            for op, comparator in zip(node.ops, node.comparators):
                if type(op) not in allowed_compare:
                    raise ValueError("comparison is not allowed")
                right = evaluate(comparator, depth + 1)
                if not allowed_compare[type(op)](left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.IfExp):
            branch = node.body if evaluate(node.test, depth + 1) else node.orelse
            return evaluate(branch, depth + 1)
        raise ValueError("expression is not allowed")

    try:
        return evaluate(tree)
    except (ArithmeticError, TypeError, ValueError, OverflowError) as exc:
        if isinstance(exc, ValueError) and str(exc) in {
            "integer result is too large", "result is too large", "non-finite result",
            "expression is not allowed", "expression is too deeply nested",
            "container is too large", "exponent is too large", "operation is too large",
        }:
            raise
        raise ValueError("expression could not be evaluated") from exc