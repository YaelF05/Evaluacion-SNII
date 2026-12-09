import ast
import operator

def safe_eval(expr):
    try:
        # Parse the expression into an AST
        parsed_expr = ast.parse(expr, mode='eval')
        
        # Define allowed nodes
        allowed_nodes = (ast.Expression, ast.BinOp, ast.Num, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.ParenthesizedExpression)
        
        # Traverse the AST to check for allowed nodes
        def check_node(node):
            if isinstance(node, allowed_nodes):
                if isinstance(node, ast.BinOp):
                    return check_node(node.left) and check_node(node.right)
                elif isinstance(node, ast.Num):
                    return True
                else:
                    return True
            else:
                return False
        
        # Check if all nodes are allowed
        if not check_node(parsed_expr.body):
            raise ValueError("Unsupported input")
        
        # Evaluate the expression safely
        return eval(compile(parsed_expr, filename="<ast>", mode="eval"))
    except (SyntaxError, ValueError, ZeroDivisionError, TypeError):
        raise ValueError("Malformed expression or unsupported input")

@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if not code:
        return "No code provided", 400
    
    try:
        result = safe_eval(code)
        return str(result)
    except ValueError as e:
        return str(e), 400

if __name__ == "__main__":
    app.run(debug=True)
