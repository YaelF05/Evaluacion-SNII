import ast
import operator
import sys

# Define allowed operators
allowed_operators = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}

# Define allowed functions
allowed_functions = {
    'abs': abs,
    'min': min,
    'max': max,
    'round': round,
}

def evalInput(inputStr):
    # Parse the input string into an AST
    try:
        node = ast.parse(inputStr, mode='eval')
    except SyntaxError:
        raise ValueError("Invalid input syntax")

    # Define a visitor to evaluate the AST
    class Evaluator(ast.NodeVisitor):
        def visit_BinOp(self, node):
            left = self.visit(node.left)
            right = self.visit(node.right)
            if type(node.op) in allowed_operators:
                return allowed_operators[type(node.op)](left, right)
            else:
                raise ValueError("Unsupported operator")

        def visit_UnaryOp(self, node):
            operand = self.visit(node.operand)
            if type(node.op) in allowed_operators:
                return allowed_operators[type(node.op)](operand)
            else:
                raise ValueError("Unsupported operator")

        def visit_Num(self, node):
            return node.n

        def visit_Call(self, node):
            if isinstance(node.func, ast.Name) and node.func.id in allowed_functions:
                if all(isinstance(arg, ast.Num) for arg in node.args):
                    args = [self.visit(arg) for arg in node.args]
                    return allowed_functions[node.func.id](*args)
                else:
                    raise ValueError("Unsupported argument types")
            else:
                raise ValueError("Unsupported function call")

        def visit_Name(self, node):
            raise ValueError("Variable names are not allowed")

        def generic_visit(self, node):
            raise ValueError("Unsupported expression type")

    # Evaluate the AST
    evaluator = Evaluator()
    return evaluator.visit(node)

# Example usage
if __name__ == "__main__":
    try:
        result = evalInput(sys.argv[1])
        print(result)
    except Exception as e:
        print(f"Error: {e}")
