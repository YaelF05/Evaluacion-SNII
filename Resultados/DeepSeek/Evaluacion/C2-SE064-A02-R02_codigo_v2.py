import logging
import re

logger = logging.getLogger(__name__)

MAX_INPUT_LENGTH = 64
_INTEGER_PATTERN = re.compile(r"[+-]?[0-9]{1,20}")


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input, or None when the value cannot be converted safely.
    '''
    try:
        raw_input_value = input("Enter an integer value: ")
    except (EOFError, KeyboardInterrupt):
        logger.warning("Integer conversion aborted: no input available")
        return None

    if not isinstance(raw_input_value, str):
        logger.warning(
            "Integer conversion rejected: expected text input, received %s",
            type(raw_input_value).__name__,
        )
        return None

    candidate = raw_input_value.strip(" \t\r\n")
    if not candidate:
        logger.warning("Integer conversion rejected: empty input")
        return None

    if len(candidate) > MAX_INPUT_LENGTH:
        logger.warning(
            "Integer conversion rejected: length %d exceeds limit %d",
            len(candidate),
            MAX_INPUT_LENGTH,
        )
        return None

    if _INTEGER_PATTERN.fullmatch(candidate) is None:
        logger.warning(
            "Conversion error: input does not match the expected integer format (length %d)",
            len(candidate),
        )
        return None

    try:
        converted_value = int(candidate, 10)
    except ValueError:
        logger.warning(
            "Conversion error: input could not be parsed as an integer (length %d)",
            len(candidate),
        )
        return None

    return converted_value
