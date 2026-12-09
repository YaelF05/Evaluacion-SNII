from __future__ import annotations

import ast
import math
import operator
from typing import Any

from flask import Flask, jsonify, request

app = Flask(__name__)
app.config.update(DEBUG=False, TESTING=False, MAX_CONTENT_LENGTH=4096)

MAX_EXPRESSION_LENGTH = 256
MAX_AST_NODES = 64
MAX_AST_DEPTH = 16
MAX_ABS_VALUE = 1e100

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


class InvalidExpression(ValueError):
    pass


def _evaluate(node: ast.AST, depth: int = 0) -> float:
    if depth > MAX_AST_DEPTH:
        raise InvalidExpression("Expression is too complex")

    if isinstance(node, ast.Expression):
        return _evaluate(node.body, depth + 1)

    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InvalidExpression("Unsupported value")
        result = float(value)
        if not math.isfinite(result) or abs(result) > MAX_ABS_VALUE:
            raise InvalidExpression("Numeric value is out of range")
        return result

    if isinstance(node, ast.BinOp):
        operation = _BINARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise InvalidExpression("Unsupported operator")
        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)
        if isinstance(node.op, ast.Div) and right == 0:
            raise InvalidExpression("Division by zero")
        try:
            result = operation(left, right)
        except (OverflowError, ZeroDivisionError):
            raise InvalidExpression("Invalid arithmetic operation") from None
        if not math.isfinite(result) or abs(result) > MAX_ABS_VALUE:
            raise InvalidExpression("Result is out of range")
        return result

    if isinstance(node, ast.UnaryOp):
        operation = _UNARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise InvalidExpression("Unsupported operator")
        result = operation(_evaluate(node.operand, depth + 1))
        if not math.isfinite(result) or abs(result) > MAX_ABS_VALUE:
            raise InvalidExpression("Result is out of range")
        return result

    raise InvalidExpression("Unsupported expression")


def _bounded_result(expression: str) -> float:
    if not expression or len(expression) > MAX_EXPRESSION_LENGTH:
        raise InvalidExpression("Expression size is invalid")
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        raise InvalidExpression("Malformed expression") from None

    nodes = list(ast.walk(tree))
    if len(nodes) > MAX_AST_NODES:
        raise InvalidExpression("Expression is too complex")
    return _evaluate(tree)


@app.get("/evalcode")
def eval_code() -> Any:
    """Evaluate a bounded arithmetic expression supplied as the `code` query parameter."""
    if "code" not in request.args:
        return jsonify(error="Missing code parameter"), 400
    values = request.args.getlist("code")
    if len(values) != 1:
        return jsonify(error="Expected exactly one code parameter"), 400

    expression = values[0]
    try:
        result = _bounded_result(expression)
    except InvalidExpression as exc:
        return jsonify(error=str(exc)), 400

    return jsonify(result=result)


if __name__ == "__main__":
    app.run(debug=False)