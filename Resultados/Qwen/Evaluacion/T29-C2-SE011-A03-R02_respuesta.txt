from flask import Flask, request
import ast

app = Flask(__name__)

@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if not code:
        return "Code parameter is required", 400
    if not all(c.isdigit() or c in ".()+-*/" for c in code):
        return "Unsupported input", 400
    try:
        result = ast.literal_eval(code)
        if not isinstance(result, (int, float)):
            return "Malformed expression", 400
        return str(result)
    except (ValueError, SyntaxError):
        return "Error evaluating expression", 500
