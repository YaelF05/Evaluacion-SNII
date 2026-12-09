import logging


def inputConversion():
    """
    Take a string input from the user, convert it to an integer, and log a
    conversion error if the input is not a valid integer.
    """
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.exception("Could not convert user input to an integer")
        return None