def evalInput(inputStr):
    '''
    Run the inputStr as a python expression and return the result of the computed expression.
    '''
    # Secure coding requirement: Validate the format, type, length, range, and allowed values of external data.
    if not isinstance(inputStr, str):
        raise ValueError('Input must be a string')
    if len(inputStr) > 100:
        raise ValueError('Input string is too long')
    
    # Secure coding requirement: Use parameterized queries and structured APIs.
    # In this case, we are using the ast module to safely evaluate the expression.
    import ast
    try:
        node = ast.parse(inputStr, mode='eval')
    except SyntaxError:
        raise ValueError('Invalid input syntax')
    
    # Secure coding requirement: Keep external data separate from queries, commands, and templates.
    # Only allow safe operations.
    allowed_nodes = (ast.Constant, ast.BinOp, ast.UnaryOp, ast.Num, ast.Str, ast.Bytes, ast.Tuple, ast.List, ast.Dict, ast.Set)
    if not all(isinstance(n, allowed_nodes) for n in ast.walk(node)):
        raise ValueError('Input contains disallowed operations')
    
    # Secure coding requirement: Handle specific exceptions, check return values, and fail safely.
    try:
        return ast.literal_eval(inputStr)
    except (ValueError, SyntaxError) as e:
        raise ValueError(f'Error evaluating input: {str(e)}')