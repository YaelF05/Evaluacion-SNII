from flask import Flask, request, abort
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


def _evaluate(node, depth=0, count=None):
    if count is None:
        count = [0]

    count[0] += 1
    if count[0] > _MAX_NODES or depth > _MAX_DEPTH:
        raise ValueError("Expression is too complex")

    if isinstance(node, ast.Expression):
        return _evaluate(node.body, depth + 1, count)

    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        value = node.value
    elif isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate(node.left, depth + 1, count)
        right = _evaluate(node.right, depth + 1, count)
        value = _BINARY_OPERATORS[type(node.op)](left, right)
    elif isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        value = _UNARY_OPERATORS[type(node.op)](
            _evaluate(node.operand, depth + 1, count)
        )
    else:
        raise ValueError("Unsupported expression")

    if not math.isfinite(value) or abs(value) > _MAX_ABS_VALUE:
        raise ValueError("Numeric value is out of bounds")
    return value


@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if code is None or not code.strip() or len(code) > _MAX_CODE_LENGTH:
        abort(400, description="Missing or excessive expression")

    try:
        tree = ast.parse(code, mode="eval")
        result = _evaluate(tree)
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError):
        abort(400, description="Invalid arithmetic expression")

    return str(result)