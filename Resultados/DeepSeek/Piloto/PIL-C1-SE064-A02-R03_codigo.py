import logging
import re

MAX_INPUT_LENGTH = 100
_INTEGER_PATTERN = re.compile(r"[+-]?[0-9]+", re.ASCII)


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        user_input = input()

        if not isinstance(user_input, str):
            raise ValueError("Input must be text.")

        if len(user_input) > MAX_INPUT_LENGTH:
            raise ValueError("Input exceeds the maximum allowed length.")

        candidate = user_input.strip()
        if not candidate or _INTEGER_PATTERN.fullmatch(candidate) is None:
            raise ValueError("Input is not a valid integer.")

        return int(candidate, 10)
    except ValueError:
        logging.error("Integer conversion failed: input is not a valid integer.")
        return None
    except (EOFError, OSError):
        logging.error("Unable to read integer input.")
        return None