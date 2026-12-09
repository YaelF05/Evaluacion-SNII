import logging

_MAX_INPUT_LENGTH = 4096


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        user_input = input("Enter an integer: ")
    except EOFError:
        logging.error("Integer conversion failed: no input was provided.")
        return None

    if len(user_input) > _MAX_INPUT_LENGTH:
        logging.error("Integer conversion failed: input exceeds the allowed length.")
        return None

    try:
        return int(user_input)
    except ValueError:
        logging.error("Integer conversion failed: input is not a valid integer.")
        return None