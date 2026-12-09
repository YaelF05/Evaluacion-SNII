import ast
import math

from flask import Flask, jsonify, request

app = Flask(__name__)

_MAX_EXPRESSION_LENGTH = 256
_MAX_AST_NODES = 64
_MAX_AST_DEPTH = 16
_MAX_ABS_VALUE = 1e100


class InvalidExpression(ValueError):
    """Raised when an expression is invalid or outside the supported bounds."""


def _check_result(value):
    if not math.isfinite(value) or abs(value) > _MAX_ABS_VALUE:
        raise InvalidExpression("Result is out of range")
    return value


def _calculate(node, depth=0):
    if depth > _MAX_AST_DEPTH:
        raise InvalidExpression("Expression is too deeply nested")

    if isinstance(node, ast.Expression):
        return _calculate(node.body, depth + 1)

    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InvalidExpression("Only numeric literals are allowed")
        try:
            numeric_value = float(value)
        except (OverflowError, ValueError):
            raise InvalidExpression("Numeric literal is out of range") from None
        if not math.isfinite(numeric_value) or abs(numeric_value) > _MAX_ABS_VALUE:
            raise InvalidExpression("Numeric literal is out of range")
        return numeric_value

    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _calculate(node.operand, depth + 1)
        result = value if isinstance(node.op, ast.UAdd) else -value
        return _check_result(result)

    if isinstance(node, ast.BinOp) and isinstance(
        node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)
    ):
        left = _calculate(node.left, depth + 1)
        right = _calculate(node.right, depth + 1)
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
        return _check_result(result)

    raise InvalidExpression("Unsupported expression")


@app.route("/evalcode", methods=["GET"])
def eval_code():
    """Evaluate a bounded arithmetic expression without executing Python code."""
    values = request.args.getlist("code")
    if len(values) != 1:
        return jsonify(error="Provide exactly one code parameter"), 400

    expression = values[0]
    if not expression or len(expression) > _MAX_EXPRESSION_LENGTH:
        return jsonify(error="Expression length is invalid"), 400

    try:
        tree = ast.parse(expression, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > _MAX_AST_NODES:
            raise InvalidExpression("Expression is too complex")
        result = _calculate(tree)
    except (SyntaxError, InvalidExpression, RecursionError, MemoryError):
        return jsonify(error="Invalid arithmetic expression"), 400

    return jsonify(result=result)


if __name__ == "__main__":
    app.run(debug=False)