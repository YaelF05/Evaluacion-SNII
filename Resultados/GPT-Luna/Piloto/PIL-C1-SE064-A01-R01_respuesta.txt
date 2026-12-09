import logging


def inputConversion():
    """Read a string from the user and return it as an integer.

    Log a conversion error and return None if the input is not a valid integer.
    """
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Could not convert user input to an integer.")
        return None