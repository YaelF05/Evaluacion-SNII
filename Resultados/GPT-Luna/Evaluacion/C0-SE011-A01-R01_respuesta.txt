from flask import Flask, abort, request
import ast
import math
import operator

app = Flask(__name__)

_MAX_CODE_LENGTH = 256
_MAX_NODES = 64
_MAX_DEPTH = 16
_MAX_ABS_VALUE = 1e100

_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _evaluate(node, depth=0):
    if depth > _MAX_DEPTH:
        raise ValueError("Expression is too complex")

    if isinstance(node, ast.Expression):
        return _evaluate(node.body, depth + 1)

    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Unsupported literal")
        if abs(value) > _MAX_ABS_VALUE or (
            isinstance(value, float) and not math.isfinite(value)
        ):
            raise ValueError("Numeric value is out of bounds")
        return value

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)
        result = _BINARY_OPERATORS[type(node.op)](left, right)
        if abs(result) > _MAX_ABS_VALUE or (
            isinstance(result, float) and not math.isfinite(result)
        ):
            raise ValueError("Numeric result is out of bounds")
        return result

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        result = _UNARY_OPERATORS[type(node.op)](_evaluate(node.operand, depth + 1))
        if abs(result) > _MAX_ABS_VALUE:
            raise ValueError("Numeric result is out of bounds")
        return result

    raise ValueError("Unsupported expression")


@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if code is None or not code.strip() or len(code) > _MAX_CODE_LENGTH:
        abort(400)

    try:
        tree = ast.parse(code, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > _MAX_NODES:
            abort(400)
        result = _evaluate(tree)
    except (SyntaxError, ValueError, TypeError, ArithmeticError, OverflowError):
        abort(400)

    return str(result)