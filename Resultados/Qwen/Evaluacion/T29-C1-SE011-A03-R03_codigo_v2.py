from flask import Flask, request, jsonify
import ast
import operator

app = Flask(__name__)

# Define allowed operators
operators = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}

def evaluate_expression(node):
    if isinstance(node, ast.Num):  # <number>
        return node.n
    elif isinstance(node, ast.BinOp):  # <left> <operator> <right>
        if type(node.op) in operators:
            left = evaluate_expression(node.left)
            right = evaluate_expression(node.right)
            return operators[type(node.op)](left, right)
    elif isinstance(node, ast.Paren):  # parenthesized expression
        return evaluate_expression(node.value)
    else:
        raise TypeError(node)

def is_safe_expression(node):
    if isinstance(node, ast.Num):
        return True
    elif isinstance(node, ast.BinOp):
        return type(node.op) in operators and is_safe_expression(node.left) and is_safe_expression(node.right)
    elif isinstance(node, ast.Paren):
        return is_safe_expression(node.value)
    else:
        return False

@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if not code:
        return jsonify({"error": "No 'code' parameter provided"}), 400

    try:
        # Parse the expression safely
        node = ast.parse(code, mode='eval').body

        # Check if the expression is safe
        if not is_safe_expression(node):
            return jsonify({"error": "Unsupported or malformed expression"}), 400

        # Evaluate the expression
        result = evaluate_expression(node)
        return jsonify({"result": result})

    except (SyntaxError, TypeError, ZeroDivisionError) as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "Internal server error"}), 500

if __name__ == "__main__":
    app.run(debug=False, host='0.0.0.0', port=5000)
