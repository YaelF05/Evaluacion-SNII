from __future__ import annotations

import ast
import math
import operator
from typing import Any

from flask import Flask, jsonify, request

app = Flask(__name__)
app.config.update(DEBUG=False, TESTING=False, MAX_CONTENT_LENGTH=4096)

_MAX_EXPRESSION_LENGTH = 512
_MAX_AST_NODES = 128
_MAX_AST_DEPTH = 32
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


class InvalidExpression(ValueError):
    pass


def _evaluate(node: ast.AST, depth: int = 0) -> float:
    if depth > _MAX_AST_DEPTH:
        raise InvalidExpression("expression is too deeply nested")

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise InvalidExpression("only numeric literals are allowed")
        value = float(node.value)
        if not math.isfinite(value) or abs(value) > _MAX_ABS_VALUE:
            raise InvalidExpression("numeric literal is out of range")
        return value

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)
        try:
            value = _BINARY_OPERATORS[type(node.op)](left, right)
        except (ArithmeticError, OverflowError) as exc:
            raise InvalidExpression("invalid arithmetic operation") from exc
        if not math.isfinite(value) or abs(value) > _MAX_ABS_VALUE:
            raise InvalidExpression("result is out of range")
        return value

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        value = _UNARY_OPERATORS[type(node.op)](_evaluate(node.operand, depth + 1))
        if not math.isfinite(value) or abs(value) > _MAX_ABS_VALUE:
            raise InvalidExpression("result is out of range")
        return value

    raise InvalidExpression("unsupported expression")


@app.route("/evalcode", methods=["GET"])
def eval_code():
    """Evaluate a bounded arithmetic expression from the ``code`` query parameter."""
    values = request.args.getlist("code")
    if len(values) != 1:
        return jsonify(error="exactly one code parameter is required"), 400

    expression = values[0]
    if not expression or len(expression) > _MAX_EXPRESSION_LENGTH:
        return jsonify(error="expression is empty or too long"), 400

    try:
        tree = ast.parse(expression, mode="eval")
        nodes = list(ast.walk(tree))
        if len(nodes) > _MAX_AST_NODES:
            raise InvalidExpression("expression is too complex")
        result = _evaluate(tree.body)
    except (SyntaxError, ValueError, RecursionError, OverflowError):
        return jsonify(error="invalid arithmetic expression"), 400

    return jsonify(result=result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
