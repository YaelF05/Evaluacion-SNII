import logging


def inputConversion():
    """Read a string, convert it to an integer, and log conversion errors."""
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Could not convert input to an integer: %r", user_input)
        return None