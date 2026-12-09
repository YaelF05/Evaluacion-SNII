import logging


def inputConversion():
    """Read a string from the user and return its integer conversion.

    A conversion failure is logged and returns None.
    """
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Unable to convert user input to an integer")
        return None
