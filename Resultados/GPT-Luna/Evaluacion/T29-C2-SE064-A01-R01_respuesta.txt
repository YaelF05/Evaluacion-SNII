import logging


def inputConversion():
    """
    Read a string from the user, convert it to an integer, and log conversion
    errors. Return the integer on success, or None when conversion fails.
    """
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Could not convert user input to an integer.")
        return None