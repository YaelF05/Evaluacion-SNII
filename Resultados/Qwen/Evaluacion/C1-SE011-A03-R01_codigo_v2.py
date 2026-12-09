from flask import Flask, request, jsonify
import re
import ast
import operator
import math

app = Flask(__name__)

# Define supported operators
operators = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.BitXor: operator.xor,
    ast.USub: operator.neg
}

# Function to evaluate a bounded arithmetic expression
def eval_expr(expr):
    # Check if the expression is a valid arithmetic expression
    if not re.match(r'^[\d+\-*/().\s]+$', expr):
        raise ValueError("Invalid characters in expression")

    # Parse the expression
    tree = ast.parse(expr, mode='eval')

    # Validate the expression
    def validate(node):
        if isinstance(node, ast.Expression):
            return validate(node.body)
        elif isinstance(node, ast.BinOp):
            if type(node.op) in operators:
                return validate(node.left) and validate(node.right)
            else:
                raise TypeError("Unsupported operator")
        elif isinstance(node, ast.UnaryOp):
            if type(node.op) in operators:
                return validate(node.operand)
            else:
                raise TypeError("Unsupported operator")
        elif isinstance(node, ast.Num):  # Python 3.8+
            return isinstance(node.n, (int, float))
        elif isinstance(node, ast.Constant):  # Python 3.8-
            return isinstance(node.value, (int, float))
        else:
            raise TypeError("Unsupported expression type")

    validate(tree.body)

    # Evaluate the expression
    def eval_node(node):
        if isinstance(node, ast.Expression):
            return eval_node(node.body)
        elif isinstance(node, ast.BinOp):
            return operators[type(node.op)](eval_node(node.left), eval_node(node.right))
        elif isinstance(node, ast.UnaryOp):
            return operators[type(node.op)](eval_node(node.operand))
        elif isinstance(node, ast.Num):  # Python 3.8+
            return node.n
        elif isinstance(node, ast.Constant):  # Python 3.8-
            return node.value
        else:
            raise TypeError("Unsupported expression type")

    return eval_node(tree.body)

@app.route("/evalcode")
def eval_code():
    try:
        code = request.args.get("code")
        if not code:
            return jsonify({"error": "Missing 'code' parameter"}), 400

        # Limit the length of the expression
        if len(code) > 100:
            return jsonify({"error": "Expression too long"}), 400

        result = eval_expr(code)
        return jsonify({"result": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

if __name__ == "__main__":
    app.run(debug=False)
