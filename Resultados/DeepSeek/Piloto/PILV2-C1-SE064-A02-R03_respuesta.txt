import logging

logger = logging.getLogger(__name__)

_MAX_INPUT_LENGTH = 4096


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw_value = input()
        if not isinstance(raw_value, str):
            raise ValueError("Input must be a string.")
        if len(raw_value) > _MAX_INPUT_LENGTH:
            raise ValueError("Input is too long.")
        return int(raw_value, 10)
    except ValueError:
        logger.error("Integer conversion failed: input was not a valid integer.")
        return None