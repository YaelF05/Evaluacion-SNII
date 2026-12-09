import ast
import io
import math
import tokenize

from flask import Flask, request


app = Flask(__name__)

MAX_EXPRESSION_LENGTH = 1000
MAX_NODE_COUNT = 200
MAX_DEPTH = 100
MAX_PARENTHESIS_DEPTH = 50

_ALLOWED_BINARY_OPERATORS = (ast.Add, ast.Sub, ast.Mult, ast.Div)
_ALLOWED_UNARY_OPERATORS = (ast.UAdd, ast.USub)
_ALLOWED_TOKENS = {"+", "-", "*", "/", "(", ")"}


class InvalidExpression(ValueError):
    pass


def _validate_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidExpression("unsupported literal")
    if isinstance(value, float) and not math.isfinite(value):
        raise InvalidExpression("non-finite number")
    return value


def _validate_tokens(expression):
    parenthesis_depth = 0

    try:
        for token in tokenize.generate_tokens(io.StringIO(expression).readline):
            if token.type in (
                tokenize.NUMBER,
                tokenize.NEWLINE,
                tokenize.NL,
                tokenize.ENDMARKER,
            ):
                continue

            if token.type == tokenize.OP:
                if token.string == "(":
                    parenthesis_depth += 1
                    if parenthesis_depth > MAX_PARENTHESIS_DEPTH:
                        raise InvalidExpression("expression too deeply nested")
                    continue
                if token.string == ")":
                    parenthesis_depth -= 1
                    if parenthesis_depth < 0:
                        raise InvalidExpression("unbalanced parentheses")
                    continue
                if token.string in _ALLOWED_TOKENS:
                    continue

            raise InvalidExpression("unsupported token")

        if parenthesis_depth != 0:
            raise InvalidExpression("unbalanced parentheses")
    except (tokenize.TokenError, SyntaxError) as exc:
        raise InvalidExpression("malformed expression") from exc


def _evaluate(node, depth, node_count):
    if depth > MAX_DEPTH:
        raise InvalidExpression("expression too deeply nested")

    node_count[0] += 1
    if node_count[0] > MAX_NODE_COUNT:
        raise InvalidExpression("expression too complex")

    if isinstance(node, ast.Expression):
        return _evaluate(node.body, depth + 1, node_count)

    if isinstance(node, ast.Constant):
        return _validate_number(node.value)

    if isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, _ALLOWED_UNARY_OPERATORS):
            raise InvalidExpression("unsupported unary operator")

        value = _evaluate(node.operand, depth + 1, node_count)
        result = +value if isinstance(node.op, ast.UAdd) else -value
        return _validate_number(result)

    if isinstance(node, ast.BinOp):
        if not isinstance(node.op, _ALLOWED_BINARY_OPERATORS):
            raise InvalidExpression("unsupported binary operator")

        left = _evaluate(node.left, depth + 1, node_count)
        right = _evaluate(node.right, depth + 1, node_count)

        if isinstance(node.op, ast.Add):
            result = left + right
        elif isinstance(node.op, ast.Sub):
            result = left - right
        elif isinstance(node.op, ast.Mult):
            result = left * right
        else:
            if right == 0:
                raise InvalidExpression("division by zero")
            result = left / right

        return _validate_number(result)

    raise InvalidExpression("unsupported syntax")


def _parse_expression(expression):
    if not isinstance(expression, str):
        raise InvalidExpression("missing expression")

    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise InvalidExpression("expression too large")

    expression = expression.strip()
    if not expression:
        raise InvalidExpression("empty expression")

    _validate_tokens(expression)

    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError) as exc:
        raise InvalidExpression("malformed expression") from exc

    return tree


@app.route("/evalcode")
def eval_code():
    expression = request.args.get("code")

    try:
        tree = _parse_expression(expression)
        result = _evaluate(tree, 0, [0])
        return str(result)
    except (InvalidExpression, ValueError, OverflowError, ZeroDivisionError, RecursionError):
        return "Invalid expression", 400


if __name__ == "__main__":
    app.run()