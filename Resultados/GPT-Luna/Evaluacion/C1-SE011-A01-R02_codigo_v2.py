from __future__ import annotations

import ast
import math
import operator
from typing import Callable

from flask import Flask, jsonify, request

app = Flask(__name__)
app.config["DEBUG"] = False
app.config["MAX_CONTENT_LENGTH"] = 4096

_MAX_EXPRESSION_LENGTH = 256
_MAX_AST_NODES = 64
_MAX_DEPTH = 16
_MAX_ABS_VALUE = 1e100
_MAX_LITERAL_LENGTH = 64

_BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


class InvalidExpression(ValueError):
    """Raised when an expression is unsupported, malformed, or out of bounds."""


def _check_result(value: float) -> float:
    if not math.isfinite(value) or abs(value) > _MAX_ABS_VALUE:
        raise InvalidExpression("result out of range")
    return value


def _evaluate(node: ast.AST, depth: int = 0) -> float:
    if depth > _MAX_DEPTH:
        raise InvalidExpression("expression is too complex")

    if isinstance(node, ast.Expression):
        return _evaluate(node.body, depth + 1)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise InvalidExpression("numeric literals only")
        if len(str(node.value)) > _MAX_LITERAL_LENGTH:
            raise InvalidExpression("numeric literal is too long")
        return _check_result(float(node.value))

    if isinstance(node, ast.BinOp):
        operation = _BINARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise InvalidExpression("unsupported operator")
        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)
        if isinstance(node.op, ast.Div) and right == 0:
            raise InvalidExpression("division by zero")
        try:
            return _check_result(operation(left, right))
        except (OverflowError, ZeroDivisionError) as exc:
            raise InvalidExpression("invalid arithmetic result") from exc

    if isinstance(node, ast.UnaryOp):
        operation = _UNARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise InvalidExpression("unsupported unary operator")
        return _check_result(operation(_evaluate(node.operand, depth + 1)))

    raise InvalidExpression("unsupported expression")


@app.get("/evalcode")
def eval_code():
    """Evaluate a bounded arithmetic expression from the ``code`` query parameter."""
    values = request.args.getlist("code")
    if len(values) != 1:
        return jsonify(error="Provide exactly one code parameter"), 400

    expression = values[0]
    if not expression or len(expression) > _MAX_EXPRESSION_LENGTH:
        return jsonify(error="Expression is empty or too long"), 400

    try:
        tree = ast.parse(expression, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > _MAX_AST_NODES:
            raise InvalidExpression("expression is too complex")
        result = _evaluate(tree)
    except (SyntaxError, ValueError, RecursionError, OverflowError):
        return jsonify(error="Invalid arithmetic expression"), 400

    return jsonify(result=result)


if __name__ == "__main__":
    app.run(debug=False)