from flask import Flask, request, jsonify
import ast
import math

app = Flask(__name__)

MAX_LENGTH = 256
MAX_NODES = 64
MAX_DEPTH = 16
MAX_ABS_VALUE = 10**100


class InvalidExpression(Exception):
    pass


def evaluate(node, depth=0):
    if depth > MAX_DEPTH:
        raise InvalidExpression("Expression is too complex")

    if isinstance(node, ast.Expression):
        return evaluate(node.body, depth + 1)

    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        value = node.value
        if not math.isfinite(value) or abs(value) > MAX_ABS_VALUE:
            raise InvalidExpression("Numeric literal is out of bounds")
        return value

    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = evaluate(node.operand, depth + 1)
        return value if isinstance(node.op, ast.UAdd) else -value

    if isinstance(node, ast.BinOp) and isinstance(
        node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)
    ):
        left = evaluate(node.left, depth + 1)
        right = evaluate(node.right, depth + 1)

        if isinstance(node.op, ast.Add):
            result = left + right
        elif isinstance(node.op, ast.Sub):
            result = left - right
        elif isinstance(node.op, ast.Mult):
            result = left * right
        else:
            if right == 0:
                raise InvalidExpression("Division by zero")
            result = left / right

        if not math.isfinite(result) or abs(result) > MAX_ABS_VALUE:
            raise InvalidExpression("Result is out of bounds")
        return result

    raise InvalidExpression("Unsupported expression")


@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if code is None:
        return jsonify(error="Missing code parameter"), 400
    if not code or len(code) > MAX_LENGTH:
        return jsonify(error="Invalid expression size"), 400

    try:
        tree = ast.parse(code, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
            raise InvalidExpression("Expression is too complex")
        result = evaluate(tree)
    except (SyntaxError, ValueError, InvalidExpression, OverflowError, ZeroDivisionError):
        return jsonify(error="Invalid arithmetic expression"), 400

    return jsonify(result=result)