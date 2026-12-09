import logging
import re

MAX_INPUT_LENGTH = 32

_INTEGER_PATTERN = re.compile(r"[+-]?[0-9]{1,19}")


def inputConversion():
    '''
    Take a string input from the user, 
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw_value = input("Enter an integer: ")
    except EOFError:
        logging.error("Input conversion failed: no input available")
        return None
    except KeyboardInterrupt:
        logging.error("Input conversion failed: input interrupted")
        return None

    if not isinstance(raw_value, str):
        logging.error("Input conversion failed: unsupported input type")
        return None

    candidate = raw_value.strip()

    if not candidate or len(candidate) > MAX_INPUT_LENGTH:
        logging.error(
            "Input conversion failed: input empty or exceeding the allowed length"
        )
        return None

    if _INTEGER_PATTERN.fullmatch(candidate) is None:
        logging.error("Input conversion failed: input is not a valid integer")
        return None

    try:
        return int(candidate, 10)
    except ValueError:
        logging.error("Input conversion failed: input is not a valid integer")
        return None
    except (TypeError, OverflowError):
        logging.error("Input conversion failed: input could not be converted")
        return None
