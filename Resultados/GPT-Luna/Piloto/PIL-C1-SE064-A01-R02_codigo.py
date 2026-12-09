import logging


def inputConversion():
    """Read a string from the user, convert it to an integer, and log conversion errors."""
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Unable to convert user input to an integer.")
        return None