from flask import Flask, abort, request
import ast
import math
import operator

app = Flask(__name__)

MAX_EXPRESSION_LENGTH = 1000
MAX_AST_NODES = 200
MAX_DEPTH = 50
MAX_INT_BITS = 4096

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


def _invalid(message="Invalid expression"):
    abort(400, description=message)


def _validate_node(node, depth=0):
    if depth > MAX_DEPTH:
        _invalid("Expression is too deeply nested")

    if isinstance(node, ast.Expression):
        _validate_node(node.body, depth + 1)
    elif isinstance(node, ast.BinOp):
        if type(node.op) not in _BINARY_OPERATORS:
            _invalid("Unsupported operator")
        _validate_node(node.left, depth + 1)
        _validate_node(node.right, depth + 1)
    elif isinstance(node, ast.UnaryOp):
        if type(node.op) not in _UNARY_OPERATORS:
            _invalid("Unsupported operator")
        _validate_node(node.operand, depth + 1)
    elif isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            _invalid("Unsupported literal")
        if isinstance(value, int) and value.bit_length() > MAX_INT_BITS:
            _invalid("Numeric literal is too large")
        if isinstance(value, float) and not math.isfinite(value):
            _invalid("Numeric literal is not finite")
    else:
        _invalid("Unsupported expression")


def _check_result(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _invalid("Unsupported result")
    if isinstance(value, int):
        if abs(value).bit_length() > MAX_INT_BITS:
            _invalid("Result is too large")
    elif not math.isfinite(value):
        _invalid("Result is not finite")
    return value


def _evaluate_node(node):
    if isinstance(node, ast.Expression):
        return _check_result(_evaluate_node(node.body))

    if isinstance(node, ast.Constant):
        return _check_result(node.value)

    if isinstance(node, ast.UnaryOp):
        operand = _evaluate_node(node.operand)
        operation = _UNARY_OPERATORS[type(node.op)]
        try:
            result = operation(operand)
        except (OverflowError, ValueError, ArithmeticError):
            _invalid("Arithmetic error")
        return _check_result(result)

    if isinstance(node, ast.BinOp):
        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)
        operation = _BINARY_OPERATORS[type(node.op)]
        try:
            result = operation(left, right)
        except ZeroDivisionError:
            _invalid("Division by zero")
        except (OverflowError, ValueError, ArithmeticError):
            _invalid("Arithmetic error")
        return _check_result(result)

    _invalid("Unsupported expression")


@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if code is None:
        abort(400, description="Missing code parameter")

    if len(code) > MAX_EXPRESSION_LENGTH:
        abort(400, description="Expression is too large")

    try:
        tree = ast.parse(code, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        abort(400, description="Malformed expression")

    if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
        abort(400, description="Expression is too complex")

    _validate_node(tree)

    try:
        result = _evaluate_node(tree)
    except ZeroDivisionError:
        abort(400, description="Division by zero")
    except (OverflowError, ValueError, MemoryError, RecursionError):
        abort(400, description="Arithmetic error")

    return str(result)


if __name__ == "__main__":
    app.run()