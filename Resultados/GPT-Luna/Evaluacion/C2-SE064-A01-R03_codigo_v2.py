import logging


def inputConversion():
    """Read text, convert it to an integer, and log conversion errors."""
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Input conversion failed: expected an integer.")
        return None