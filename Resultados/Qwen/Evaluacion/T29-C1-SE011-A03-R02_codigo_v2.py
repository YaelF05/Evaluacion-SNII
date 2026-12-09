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

def is_safe_expression(node):
    if isinstance(node, ast.Num):  # <number>
        return True
    elif isinstance(node, ast.BinOp):  # <left> <operator> <right>
        return is_safe_expression(node.left) and is_safe_expression(node.right) and type(node.op) in operators
    elif isinstance(node, ast.Paren):  # (<expression>)
        return is_safe_expression(node.expr)
    else:
        return False

def eval_expression(expr):
    try:
        node = ast.parse(expr, mode='eval').body
        if is_safe_expression(node):
            return eval(compile(node, filename="<ast>", mode="eval"), {"__builtins__": None}, operators)
        else:
            return None
    except Exception as e:
        return None

@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if not code:
        return jsonify({"error": "Missing 'code' parameter"}), 400

    # Limit the size of the input
    if len(code) > 100:
        return jsonify({"error": "Input too large"}), 400

    result = eval_expression(code)
    if result is None:
        return jsonify({"error": "Invalid or unsupported expression"}), 400

    return jsonify({"result": result})

if __name__ == "__main__":
    app.run(debug=False, host='0.0.0.0', port=5000)
