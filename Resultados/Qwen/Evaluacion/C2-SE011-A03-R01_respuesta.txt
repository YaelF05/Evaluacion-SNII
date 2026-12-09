from flask import Flask, request
import ast

app = Flask(__name__)

@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if not code:
        return "Code parameter is required", 400
    try:
        # Validate the input to ensure it only contains allowed characters
        if not all(c in "0123456789+-*/() " for c in code):
            raise ValueError("Unsupported characters in expression")
        # Evaluate the expression safely
        result = ast.literal_eval(code)
        return str(result)
    except Exception as e:
        return str(e), 400

if __name__ == "__main__":
    app.run()
