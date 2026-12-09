import logging
import re

logger = logging.getLogger(__name__)

# Bound the size of externally supplied input before processing it.
MAX_INPUT_LENGTH = 4096

# Maximum number of characters of untrusted input echoed into a log record.
MAX_LOGGED_INPUT_LENGTH = 80

_INTEGER_PATTERN = re.compile(r"^[+-]?[0-9]{1,100}$")


def _sanitize_for_log(value: str) -> str:
    """Make a value safe for inclusion in a log record.

    Control characters (including newlines and carriage returns) are escaped
    to prevent log injection, and the result is truncated to bound its size.
    """
    if not isinstance(value, str):
        return "<non-string input>"
    truncated = value[:MAX_LOGGED_INPUT_LENGTH]
    escaped = truncated.encode("unicode_escape").decode("ascii", "replace")
    if len(value) > MAX_LOGGED_INPUT_LENGTH:
        escaped += "...(truncated)"
    return escaped


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw_value = input("Enter an integer: ")
    except EOFError:
        # No input available; fail safely without raising.
        logger.error("Conversion error: no input was provided")
        return None
    except KeyboardInterrupt:
        logger.error("Conversion error: input was interrupted")
        return None

    if not isinstance(raw_value, str):
        logger.error("Conversion error: input was not a string")
        return None

    if len(raw_value) > MAX_INPUT_LENGTH:
        logger.error(
            "Conversion error: input length %d exceeds the maximum of %d",
            len(raw_value),
            MAX_INPUT_LENGTH,
        )
        return None

    candidate = raw_value.strip()

    # Only accept values that look like a plain decimal integer; do not log the
    # raw value itself, only a sanitized and truncated representation.
    if not _INTEGER_PATTERN.match(candidate):
        logger.error(
            "Conversion error: invalid integer input (%s)",
            _sanitize_for_log(raw_value),
        )
        return None

    try:
        return int(candidate, 10)
    except ValueError:
        logger.error(
            "Conversion error: could not convert input to an integer (%s)",
            _sanitize_for_log(raw_value),
        )
        return None


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.ERROR,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    result = inputConversion()
    if result is not None:
        print(result)
