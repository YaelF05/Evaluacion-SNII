"""Safe integer conversion with bounded input and sanitized logging."""

import logging

logger = logging.getLogger(__name__)

MAX_INPUT_LENGTH = 64
MAX_LOG_SNIPPET_LENGTH = 64


def _sanitize_for_log(value, limit=MAX_LOG_SNIPPET_LENGTH):
    """Return a log-safe, bounded representation of external data."""
    text = str(value)[:limit]
    return text.replace("\r", "\\r").replace("\n", "\\n")


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw_value = input("Enter an integer: ")
    except EOFError:
        logger.error("Conversion error: no input was provided")
        return None
    except KeyboardInterrupt:
        logger.error("Conversion error: input was interrupted")
        return None

    if len(raw_value) > MAX_INPUT_LENGTH:
        logger.error(
            "Conversion error: input length %d exceeds the maximum of %d characters",
            len(raw_value),
            MAX_INPUT_LENGTH,
        )
        return None

    try:
        return int(raw_value.strip(), 10)
    except ValueError:
        logger.error(
            "Conversion error: %r is not a valid integer",
            _sanitize_for_log(raw_value),
        )
        return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    resultado = inputConversion()
    if resultado is not None:
        logger.info("Conversion succeeded")