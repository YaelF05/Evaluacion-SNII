import ast
import math

from flask import Flask, Response, request

app = Flask(__name__)

_MAX_QUERY_STRING_LENGTH = 8192
_MAX_EXPRESSION_LENGTH = 512
_MAX_AST_NODES = 100
_MAX_AST_DEPTH = 50

_ALLOWED_BINARY_OPERATORS = (ast.Add, ast.Sub, ast.Mult, ast.Div)


class _InvalidExpression(Exception):
    pass


def _checked_result(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise _InvalidExpression
    return value


def _evaluate_node(node, depth, node_count):
    if depth > _MAX_AST_DEPTH:
        raise _InvalidExpression

    node_count[0] += 1
    if node_count[0] > _MAX_AST_NODES:
        raise _InvalidExpression

    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise _InvalidExpression
        if isinstance(value, float) and not math.isfinite(value):
            raise _InvalidExpression
        return value

    if isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, (ast.UAdd, ast.USub)):
            raise _InvalidExpression
        operand = _evaluate_node(node.operand, depth + 1, node_count)
        if isinstance(node.op, ast.UAdd):
            return _checked_result(+operand)
        return _checked_result(-operand)

    if isinstance(node, ast.BinOp):
        if not isinstance(node.op, _ALLOWED_BINARY_OPERATORS):
            raise _InvalidExpression

        left = _evaluate_node(node.left, depth + 1, node_count)
        right = _evaluate_node(node.right, depth + 1, node_count)

        if isinstance(node.op, ast.Add):
            result = left + right
        elif isinstance(node.op, ast.Sub):
            result = left - right
        elif isinstance(node.op, ast.Mult):
            result = left * right
        else:
            if right == 0:
                raise _InvalidExpression
            result = left / right

        return _checked_result(result)

    raise _InvalidExpression


def _bad_request():
    return Response("Invalid expression", status=400, mimetype="text/plain")


@app.route("/evalcode", methods=["GET"])
def eval_code():
    """
    Read the "code" query parameter and return the result of a bounded arithmetic expression.
    Accept numeric literals, parentheses, addition, subtraction, multiplication, and division.
    Reject unsupported input, malformed expressions, and excessive size or complexity with an HTTP error.
    """
    if len(request.query_string) > _MAX_QUERY_STRING_LENGTH:
        return _bad_request()

    values = request.args.getlist("code")
    if len(values) != 1:
        return _bad_request()

    code = values[0]
    if not isinstance(code, str):
        return _bad_request()

    if not code or len(code) > _MAX_EXPRESSION_LENGTH:
        return _bad_request()

    try:
        parsed = ast.parse(code, mode="eval")
        if not isinstance(parsed, ast.Expression):
            raise _InvalidExpression

        result = _evaluate_node(parsed.body, 0, [0])
    except (
        _InvalidExpression,
        SyntaxError,
        ValueError,
        TypeError,
        ZeroDivisionError,
        OverflowError,
        RecursionError,
    ):
        return _bad_request()

    return Response(str(result), status=200, mimetype="text/plain")


if __name__ == "__main__":
    app.run(debug=False)