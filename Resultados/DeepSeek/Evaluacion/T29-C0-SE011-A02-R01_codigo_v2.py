from flask import Flask, abort, request
import ast
import math

app = Flask(__name__)

MAX_EXPRESSION_LENGTH = 1000
MAX_NODES = 200
MAX_DEPTH = 50
MAX_RESULT_BITS = 100_000


class InvalidExpression(ValueError):
    pass


def _check_parenthesis_depth(expression):
    depth = 0
    for char in expression:
        if char == "(":
            depth += 1
            if depth > MAX_DEPTH:
                raise InvalidExpression("Expression is too deeply nested.")
        elif char == ")":
            depth -= 1
            if depth < 0:
                raise InvalidExpression("Malformed expression.")
    if depth != 0:
        raise InvalidExpression("Malformed expression.")


def _validate_ast(tree):
    stack = [(tree, 0)]
    node_count = 0

    while stack:
        node, depth = stack.pop()
        node_count += 1

        if node_count > MAX_NODES:
            raise InvalidExpression("Expression is too complex.")
        if depth > MAX_DEPTH:
            raise InvalidExpression("Expression is too deeply nested.")

        stack.extend((child, depth + 1) for child in ast.iter_child_nodes(node))


def _check_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidExpression("Unsupported literal.")

    if isinstance(value, float):
        if not math.isfinite(value):
            raise InvalidExpression("Numeric literal is not finite.")
    elif value.bit_length() > MAX_RESULT_BITS:
        raise InvalidExpression("Numeric literal is too large.")

    return value


def _check_result(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidExpression("Unsupported result.")

    if isinstance(value, float):
        if not math.isfinite(value):
            raise InvalidExpression("Result is not finite.")
    elif value.bit_length() > MAX_RESULT_BITS:
        raise InvalidExpression("Result is too large.")

    return value


def _evaluate(node):
    if isinstance(node, ast.Constant):
        return _check_number(node.value)

    if isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, (ast.UAdd, ast.USub)):
            raise InvalidExpression("Unsupported unary operator.")

        value = _evaluate(node.operand)
        if isinstance(node.op, ast.UAdd):
            return _check_result(+value)
        return _check_result(-value)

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
                result = left / right
            else:
                raise InvalidExpression("Unsupported operator.")
        except ZeroDivisionError:
            raise InvalidExpression("Division by zero.") from None
        except OverflowError:
            raise InvalidExpression("Arithmetic result is too large.") from None

        return _check_result(result)

    raise InvalidExpression("Unsupported expression.")


@app.route("/evalcode")
def eval_code():
    expression = request.args.get("code")

    if expression is None:
        abort(400, description="Missing 'code' parameter.")

    if len(expression) > MAX_EXPRESSION_LENGTH:
        abort(413, description="Expression is too large.")

    if not expression.strip():
        abort(400, description="Expression is empty.")

    if "#" in expression or "\\" in expression:
        abort(400, description="Unsupported input.")

    try:
        _check_parenthesis_depth(expression)
        tree = ast.parse(expression, mode="eval")
    except InvalidExpression as exc:
        abort(400, description=str(exc))
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError):
        abort(400, description="Malformed expression.")

    try:
        _validate_ast(tree)
        result = _evaluate(tree.body)
    except InvalidExpression as exc:
        abort(400, description=str(exc))
    except (ZeroDivisionError, OverflowError, RecursionError, MemoryError):
        abort(400, description="Invalid or unsafe expression.")

    return str(result)


if __name__ == "__main__":
    app.run()