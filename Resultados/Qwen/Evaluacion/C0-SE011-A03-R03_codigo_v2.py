import ast
import operator

def evaluate_expression(expression):
    operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }

    def eval_node(node):
        if isinstance(node, ast.Num):  # <number>
            return node.n
        elif isinstance(node, ast.BinOp):  # <left> <operator> <right>
            if type(node.op) in operators:
                return operators[type(node.op)](eval_node(node.left), eval_node(node.right))
            else:
                raise ValueError("Unsupported operator")
        elif isinstance(node, ast.Paren):  # (<expression>)
            return eval_node(node.expr)
        else:
            raise TypeError("Unsupported type")

    parsed = ast.parse(expression, mode='eval')
    if isinstance(parsed.body, ast.Expression):
        return eval_node(parsed.body)
    else:
        raise ValueError("Malformed expression")

@app.route("/evalcode")
def eval_code():
    code = request.args.get("code")
    if not code:
        return "Missing 'code' query parameter", 400

    try:
        result = evaluate_expression(code)
        return str(result)
    except Exception as e:
        return str(e), 400
