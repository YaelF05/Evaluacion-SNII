import logging


def inputConversion():
    """Read user input, convert it to an integer, and log conversion errors."""
    try:
        return int(input())
    except ValueError as error:
        logging.error("Input conversion error: %s", error)
        return None