import logging

logger = logging.getLogger(__name__)


def inputConversion():
    """Read a string from the user, convert it to an integer, and return it.

    If conversion fails, log the error and return None.
    """
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logger.exception("Could not convert user input to an integer")
        return None