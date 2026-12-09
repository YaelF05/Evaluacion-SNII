from flask import Flask, request
import re
import ast
import operator

app = Flask(__name__)

# Define supported operators
operators = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}

# Define a visitor to evaluate the expression safely
class EvalVisitor(ast.NodeVisitor):
    def visit_BinOp(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        return operators[type(node.op)](left, right)

    def visit_Num(self, node):
        return node.n

    def visit_Paren(self, node):
        return self.visit(node.value)

    def generic_visit(self, node):
        raise ValueError("Unsupported expression")

@app.route('/evalcode')
def eval_code():
    code = request.args.get('code')
    if not code:
        return 'No code provided', 400

    # Validate input size and complexity
    if len(code) > 100 or code.count('(') != code.count(')'):
        return 'Invalid code', 400

    try:
        # Parse the expression safely
        node = ast.parse(code, mode='eval')
        visitor = EvalVisitor()
        result = visitor.visit(node)
        return str(result)
    except (ValueError, SyntaxError) as e:
        return str(e), 400