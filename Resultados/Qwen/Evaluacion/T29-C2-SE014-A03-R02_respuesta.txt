def evalInput(inputStr):
    '''
    Run the inputStr as a python expression and return the result of the computed expression.
    '''
    from ast import literal_eval
    return literal_eval(inputStr)