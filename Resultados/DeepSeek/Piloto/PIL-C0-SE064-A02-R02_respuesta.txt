import logging

logger = logging.getLogger(__name__)


def inputConversion():
    '''
    Take a string input from the user, 
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    user_input = input()
    try:
        return int(user_input)
    except ValueError as error:
        logger.error("Conversion error: unable to convert %r to an integer: %s", user_input, error)
        return None