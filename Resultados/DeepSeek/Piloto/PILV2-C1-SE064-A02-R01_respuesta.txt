import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

_MAX_INPUT_LENGTH = 64
_MAX_LOG_SNIPPET = 32
_INTEGER_PATTERN = re.compile(r"[+-]?[0-9]+\Z")


def _sanitize_for_log(value: object, limit: int = _MAX_LOG_SNIPPET) -> str:
    '''Return a bounded, escaped representation of a value safe for logging.'''
    if not isinstance(value, str):
        return "<{}>".format(type(value).__name__)
    snippet = value[:limit]
    escaped = snippet.encode("unicode_escape", "backslashreplace").decode(
        "ascii", "replace"
    )
    if len(value) > limit:
        escaped += "..."
    return escaped


def inputConversion() -> Optional[int]:
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw_value = input("Enter an integer: ")
    except EOFError:
        logger.warning("Integer conversion aborted: no input available")
        return None
    except KeyboardInterrupt:
        logger.warning("Integer conversion interrupted")
        return None

    if not isinstance(raw_value, str):
        logger.error(
            "Integer conversion failed: input was not a string (type=%s)",
            type(raw_value).__name__,
        )
        return None

    value = raw_value.strip()

    try:
        if len(value) > _MAX_INPUT_LENGTH:
            raise ValueError("input exceeds the maximum allowed length")
        if not _INTEGER_PATTERN.fullmatch(value):
            raise ValueError("input is not a valid decimal integer")
        return int(value, 10)
    except ValueError:
        logger.error(
            "Integer conversion failed for input (length=%d): %s",
            len(value),
            _sanitize_for_log(value),
        )
        return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    converted = inputConversion()
    if converted is not None:
        logging.getLogger(__name__).info("Converted value: %d", converted)
    else:
        logging.getLogger(__name__).info("No valid integer was provided")