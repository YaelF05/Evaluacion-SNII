import logging


def inputConversion():
    """
    Read a string from the user, convert it to an integer, and log conversion
    errors. Return the converted value, or None when conversion fails.
    """
    try:
        user_input = input()
        return int(user_input)
    except ValueError:
        logging.exception("Invalid integer input")
        return None