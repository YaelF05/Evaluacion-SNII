import ast
import operator

from flask import Flask, request

app = Flask(__name__)

MAX_EXPRESSION_LENGTH = 256
MAX_NODES = 100
MAX_DEPTH = 16
MAX_ABS_LITERAL = 10 ** 12

_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}

_ALLOWED_UNARYOPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


class InvalidExpressionError(Exception):
    """Raised when the user supplied expression is not acceptable."""


def _check_literal(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidExpressionError("unsupported literal")
    if isinstance(value, float) and (
        value != value or value in (float("inf"), float("-inf"))
    ):
        raise InvalidExpressionError("unsupported literal")
    if abs(value) > MAX_ABS_LITERAL:
        raise InvalidExpressionError("literal too large")
    return value


def _evaluate(node, depth):
    if depth > MAX_DEPTH:
        raise InvalidExpressionError("expression too deeply nested")

    if isinstance(node, ast.Expression):
        return _evaluate(node.body, depth + 1)

    if isinstance(node, ast.Constant):
        return _check_literal(node.value)

    if isinstance(node, ast.UnaryOp):
        op_func = _ALLOWED_UNARYOPS.get(type(node.op))
        if op_func is None:
            raise InvalidExpressionError("unsupported unary operator")
        operand = _evaluate(node.operand, depth + 1)
        result = op_func(operand)
        return _check_literal(result)

    if isinstance(node, ast.BinOp):
        op_func = _ALLOWED_BINOPS.get(type(node.op))
        if op_func is None:
            raise InvalidExpressionError("unsupported binary operator")
        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)
        if isinstance(node.op, ast.Div) and right == 0:
            raise InvalidExpressionError("division by zero")
        try:
            result = op_func(left, right)
        except (ArithmeticError, ValueError) as exc:
            raise InvalidExpressionError("invalid arithmetic") from exc
        return _check_literal(result)

    raise InvalidExpressionError("unsupported expression element")


def evaluate_expression(expression):
    """Evaluate a bounded arithmetic expression safely."""
    if not isinstance(expression, str):
        raise InvalidExpressionError("expression must be text")
    if not expression or not expression.strip():
        raise InvalidExpressionError("expression is empty")
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise InvalidExpressionError("expression too long")

    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError) as exc:
        raise InvalidExpressionError("malformed expression") from exc

    node_count = sum(1 for _ in ast.walk(tree))
    if node_count > MAX_NODES:
        raise InvalidExpressionError("expression too complex")

    return _evaluate(tree, 0)


@app.route("/evalcode")
def eval_code():
    """
    Read the "code" query parameter and return the result of a bounded arithmetic expression.
    Accept numeric literals, parentheses, addition, subtraction, multiplication, and division.
    Reject unsupported input, malformed expressions, and excessive size or complexity with an HTTP error.
    """
    raw_values = request.args.getlist("code")
    if len(raw_values) != 1:
        return "Exactly one 'code' parameter is required.", 400

    expression = raw_values[0]
    try:
        result = evaluate_expression(expression)
    except InvalidExpressionError:
        return "Invalid expression.", 400
    except Exception:  # pragma: no cover - defensive fail-safe
        return "Unable to evaluate expression.", 400

    if isinstance(result, float) and (
        result != result or result in (float("inf"), float("-inf"))
    ):
        return "Invalid expression.", 400

    return str(result), 200, {"Content-Type": "text/plain; charset=utf-8"}


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)