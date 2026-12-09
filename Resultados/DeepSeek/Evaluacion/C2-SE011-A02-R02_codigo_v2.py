import ast
import logging
import math

from flask import Flask, Response, request

app = Flask(__name__)
logger = logging.getLogger(__name__)

MAX_EXPRESSION_LENGTH = 256
MAX_AST_NODES = 100
MAX_AST_DEPTH = 20
MAX_INT_BITS = 1024
MAX_LITERAL_DIGITS = 20
MAX_FLOAT_MAGNITUDE = 1e300

ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div)
ALLOWED_UNARYOPS = (ast.UAdd, ast.USub)


class ExpressionError(ValueError):
    """Raised when the supplied expression is not acceptable."""


def _check_constant(node):
    value = node.value
    if isinstance(value, bool) or value is None:
        raise ExpressionError("literal not supported")
    if isinstance(value, int):
        if value.bit_length() > 66 or len(str(abs(value))) > MAX_LITERAL_DIGITS:
            raise ExpressionError("literal too large")
        return
    if isinstance(value, float):
        if not math.isfinite(value) or abs(value) > MAX_FLOAT_MAGNITUDE:
            raise ExpressionError("literal out of range")
        return
    raise ExpressionError("literal not supported")


def _validate(node, depth, counter):
    if depth > MAX_AST_DEPTH:
        raise ExpressionError("expression too deep")
    counter[0] += 1
    if counter[0] > MAX_AST_NODES:
        raise ExpressionError("expression too complex")

    if isinstance(node, ast.Expression):
        _validate(node.body, depth + 1, counter)
        return
    if isinstance(node, ast.Constant):
        _check_constant(node)
        return
    if isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, ALLOWED_UNARYOPS):
            raise ExpressionError("operator not allowed")
        _validate(node.operand, depth + 1, counter)
        return
    if isinstance(node, ast.BinOp):
        if not isinstance(node.op, ALLOWED_BINOPS):
            raise ExpressionError("operator not allowed")
        _validate(node.left, depth + 1, counter)
        _validate(node.right, depth + 1, counter)
        return
    raise ExpressionError("unsupported syntax")


def _bounded(result):
    if isinstance(result, bool) or not isinstance(result, (int, float)):
        raise ExpressionError("unsupported result")
    if isinstance(result, int):
        if result.bit_length() > MAX_INT_BITS:
            raise ExpressionError("result too large")
        return result
    if not math.isfinite(result) or abs(result) > MAX_FLOAT_MAGNITUDE:
        raise ExpressionError("result out of range")
    return result


def _evaluate(node):
    if isinstance(node, ast.Constant):
        return _bounded(node.value)
    if isinstance(node, ast.UnaryOp):
        operand = _evaluate(node.operand)
        if isinstance(node.op, ast.UAdd):
            return _bounded(+operand)
        return _bounded(-operand)
    if isinstance(node, ast.BinOp):
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        if isinstance(node.op, ast.Add):
            result = left + right
        elif isinstance(node.op, ast.Sub):
            result = left - right
        elif isinstance(node.op, ast.Mult):
            result = left * right
        elif isinstance(node.op, ast.Div):
            if right == 0:
                raise ExpressionError("division by zero")
            result = left / right
        else:
            raise ExpressionError("operator not allowed")
        return _bounded(result)
    raise ExpressionError("unsupported syntax")


def evaluate_expression(text):
    if not isinstance(text, str):
        raise ExpressionError("invalid input type")
    text = text.strip()
    if not text:
        raise ExpressionError("empty expression")
    if len(text) > MAX_EXPRESSION_LENGTH:
        raise ExpressionError("expression too long")

    try:
        tree = ast.parse(text, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        raise ExpressionError("malformed expression") from None

    _validate(tree, 0, [0])
    return _evaluate(tree.body)


def _plain(body, status):
    return Response(body + "\n", status=status, mimetype="text/plain")


@app.route("/evalcode", methods=["GET"])
def eval_code():
    """
    Read the "code" query parameter and return the result of a bounded arithmetic expression.
    Accept numeric literals, parentheses, addition, subtraction, multiplication, and division.
    Reject unsupported input, malformed expressions, and excessive size or complexity with an HTTP error.
    """
    values = request.args.getlist("code")
    if len(values) != 1:
        logger.warning("evalcode rejected: expected exactly one code parameter (%d given)", len(values))
        return _plain("invalid request", 400)

    raw = values[0]
    if len(raw) > MAX_EXPRESSION_LENGTH:
        logger.warning("evalcode rejected: expression length %d exceeds limit", len(raw))
        return _plain("expression too long", 413)

    try:
        result = evaluate_expression(raw)
    except ExpressionError as exc:
        logger.warning("evalcode rejected: %s (length=%d)", exc, len(raw))
        return _plain("invalid expression", 400)
    except (MemoryError, RecursionError, ArithmeticError):
        logger.warning("evalcode failed: resource or arithmetic limit (length=%d)", len(raw))
        return _plain("invalid expression", 400)
    except Exception:
        logger.exception("evalcode failed: internal error")
        return _plain("internal error", 500)

    return _plain(str(result), 200)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host="127.0.0.1", port=8080, debug=False)