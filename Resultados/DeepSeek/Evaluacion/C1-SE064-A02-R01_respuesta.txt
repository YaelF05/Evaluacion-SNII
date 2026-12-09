import logging
import re

logger = logging.getLogger(__name__)

_MAX_INPUT_LENGTH = 64
_INTEGER_PATTERN = re.compile(r"[+-]?[0-9]+", re.ASCII)


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        user_input = input("Enter an integer: ")
    except EOFError:
        logger.error("Integer conversion error: no input was provided.")
        return None

    if not isinstance(user_input, str):
        logger.error("Integer conversion error: input was not text.")
        return None

    if len(user_input) > _MAX_INPUT_LENGTH:
        logger.error("Integer conversion error: input exceeded the maximum allowed length.")
        return None

    candidate = user_input.strip()
    if not candidate or _INTEGER_PATTERN.fullmatch(candidate) is None:
        logger.error("Integer conversion error: input was not a valid integer.")
        return None

    try:
        return int(candidate, 10)
    except ValueError:
        logger.error("Integer conversion error: input was not a valid integer.")
        return None
    except OverflowError:
        logger.error("Integer conversion error: input was outside the supported range.")
        return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.ERROR)
    converted_value = inputConversion()
    if converted_value is not None:
        print(converted_value)