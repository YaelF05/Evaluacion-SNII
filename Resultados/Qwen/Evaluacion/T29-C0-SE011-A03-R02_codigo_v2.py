from flask import Flask, request, jsonify
import ast
import operator

app = Flask(__name__)

def evaluate_expression(expression):
    operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }

    def eval_node(node):
        if isinstance(node, ast.Num):
            return node.n
        elif isinstance(node, ast.BinOp) and type(node.op) in operators:
            return operators[type(node.op)](eval_node(node.left), eval_node(node.right))
        else:
            raise ValueError("Unsupported expression")

    try:
        parsed = ast.parse(expression, mode='eval')
        if not isinstance(parsed.body, ast.Expression) or not isinstance(parsed.body.value, (ast.BinOp, ast.Num)):
            raise ValueError("Unsupported expression")
        return eval_node(parsed.body.value)
    except (SyntaxError, ValueError) as e:
        return None, str(e)

@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if not code:
        return jsonify({"error": "No 'code' query parameter provided"}), 400

    result, error = evaluate_expression(code)
    if error:
        return jsonify({"error": error}), 400

    return jsonify({"result": result})

if __name__ == "__main__":
    app.run(debug=True)
