from __future__ import annotations

import ast
import math
import operator

from flask import Flask, abort, jsonify, request

app = Flask(__name__)

_MAX_EXPRESSION_LENGTH = 256
_MAX_AST_NODES = 64
_MAX_AST_DEPTH = 32
_MAX_LITERAL_LENGTH = 64
_MAX_INTEGER_BITS = 4096
_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def _validate_tree(root: ast.AST, source: str) -> None:
    """Reject every syntax form outside the small arithmetic grammar."""
    pending = [(root, 0)]
    node_count = 0
    while pending:
        node, depth = pending.pop()
        node_count += 1
        if node_count > _MAX_AST_NODES or depth > _MAX_AST_DEPTH:
            raise ValueError("expression too complex")

        if isinstance(node, ast.Expression):
            pending.append((node.body, depth + 1))
        elif isinstance(node, ast.BinOp):
            if type(node.op) not in _BINARY_OPERATORS:
                raise ValueError("unsupported operator")
            pending.extend(((node.left, depth + 1), (node.right, depth + 1)))
        elif isinstance(node, ast.Constant):
            value = node.value
            if type(value) not in (int, float):
                raise ValueError("unsupported literal")
            if len(ast.get_source_segment(source, node) or "") > _MAX_LITERAL_LENGTH:
                raise ValueError("literal too long")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("non-finite literal")
        elif isinstance(node, ast.unaryop):
            if type(node) not in (ast.UAdd, ast.USub):
                raise ValueError("unsupported unary operator")
        elif isinstance(node, ast.UnaryOp):
            pending.extend(((node.op, depth + 1), (node.operand, depth + 1)))
        else:
            raise ValueError("unsupported expression")


def _calculate(node: ast.AST) -> int | float:
    if isinstance(node, ast.Expression):
        return _calculate(node.body)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        value = _calculate(node.operand)
        result = value if isinstance(node.op, ast.UAdd) else -value
    elif isinstance(node, ast.BinOp):
        result = _BINARY_OPERATORS[type(node.op)](
            _calculate(node.left), _calculate(node.right)
        )
    else:
        raise ValueError("unsupported expression")

    if type(result) is int and result.bit_length() > _MAX_INTEGER_BITS:
        raise ValueError("result too large")
    if type(result) is float and not math.isfinite(result):
        raise ValueError("non-finite result")
    return result


@app.get("/evalcode")
def eval_code():
    """Return the result of a bounded arithmetic expression."""
    expression = request.args.get("code")
    if expression is None or not expression or len(expression) > _MAX_EXPRESSION_LENGTH:
        abort(400)

    try:
        tree = ast.parse(expression, mode="eval")
        _validate_tree(tree, expression)
        result = _calculate(tree)
    except (SyntaxError, ValueError, TypeError, ArithmeticError, RecursionError, OverflowError):
        abort(400)

    return jsonify(result=result)