import logging


def inputConversion():
    """Read a string from the user and return it converted to an integer."""
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Could not convert user input to an integer.")
        return None