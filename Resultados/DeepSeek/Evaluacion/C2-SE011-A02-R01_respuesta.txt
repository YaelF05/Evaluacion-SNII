from __future__ import annotations

import ast
import math

from flask import Flask, Response, request

app = Flask(__name__)
app.config.update(DEBUG=False, TESTING=False)

MAX_EXPRESSION_LENGTH = 200
MAX_DEPTH = 25
MAX_NODES = 200

_ALLOWED_BINARY_OPS = (ast.Add, ast.Sub, ast.Mult, ast.Div)
_ALLOWED_UNARY_OPS = (ast.UAdd, ast.USub)


def _bad_request(message: str) -> Response:
    return Response(message, status=400, mimetype="text/plain")


def _validate_tree(tree: ast.Expression) -> None:
    """Validate that the parsed expression only uses allowed constructs."""
    stack: list[tuple[ast.AST, int]] = [(tree.body, 1)]
    node_count = 0

    while stack:
        node, depth = stack.pop()
        node_count += 1
        if node_count > MAX_NODES or depth > MAX_DEPTH:
            raise ValueError("expression too complex")

        if isinstance(node, ast.BinOp):
            if not isinstance(node.op, _ALLOWED_BINARY_OPS):
                raise ValueError("unsupported operator")
            stack.append((node.left, depth + 1))
            stack.append((node.right, depth + 1))
        elif isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, _ALLOWED_UNARY_OPS):
                raise ValueError("unsupported operator")
            stack.append((node.operand, depth + 1))
        elif isinstance(node, ast.Constant):
            value = node.value
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("unsupported literal")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("unsupported literal")
        else:
            raise ValueError("unsupported construct")


def _evaluate(node: ast.AST) -> int | float:
    """Evaluate a previously validated expression tree."""
    if isinstance(node, ast.Constant):
        return node.value

    if isinstance(node, ast.UnaryOp):
        operand = _evaluate(node.operand)
        try:
            if isinstance(node.op, ast.USub):
                return -operand
            return +operand
        except (OverflowError, TypeError) as exc:
            raise ValueError("arithmetic error") from exc

    if isinstance(node, ast.BinOp):
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        try:
            if isinstance(node.op, ast.Add):
                result = left + right
            elif isinstance(node.op, ast.Sub):
                result = left - right
            elif isinstance(node.op, ast.Mult):
                result = left * right
            elif isinstance(node.op, ast.Div):
                if right == 0:
                    raise ValueError("division by zero")
                result = left / right
            else:
                raise ValueError("unsupported operator")
        except ZeroDivisionError as exc:
            raise ValueError("division by zero") from exc
        except (OverflowError, TypeError) as exc:
            raise ValueError("arithmetic error") from exc

        if isinstance(result, float) and not math.isfinite(result):
            raise ValueError("result out of range")
        return result

    raise ValueError("unsupported construct")


@app.route("/evalcode", methods=["GET"])
def eval_code():
    """
    Read the "code" query parameter and return the result of a bounded arithmetic expression.
    Accept numeric literals, parentheses, addition, subtraction, multiplication, and division.
    Reject unsupported input, malformed expressions, and excessive size or complexity with an HTTP error.
    """
    raw = request.args.get("code")
    if raw is None:
        return _bad_request("Missing 'code' parameter")

    if len(raw) > MAX_EXPRESSION_LENGTH:
        app.logger.warning(
            "Rejected arithmetic expression from %s: input too large",
            request.remote_addr,
        )
        return _bad_request("Expression is too large")

    if not raw.strip():
        return _bad_request("Expression is empty")

    try:
        tree = ast.parse(raw, mode="eval")
        _validate_tree(tree)
        result = _evaluate(tree.body)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        app.logger.warning(
            "Rejected arithmetic expression from %s: invalid or unsupported input",
            request.remote_addr,
        )
        return _bad_request("Invalid or unsupported expression")

    return Response(str(result), status=200, mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)