import logging

logger = logging.getLogger(__name__)

MAX_INPUT_LENGTH = 4096


def _sanitize_for_log(value, max_length=64):
    '''Return a bounded, control-character-free representation of a value.'''
    text = str(value)[:max_length]
    return "".join(
        ch if ch.isprintable() else "\\x{:02x}".format(ord(ch))
        for ch in text
    )


def inputConversion():
    '''
    Take a string input from the user, 
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw = input("Enter an integer: ")
    except EOFError:
        logger.error("Input could not be read: no data available.")
        return None
    except OSError:
        logger.error("Input could not be read from the standard input stream.")
        return None

    if not isinstance(raw, str):
        logger.error("Unexpected input type received; string expected.")
        return None

    if len(raw) > MAX_INPUT_LENGTH:
        logger.error(
            "Rejected input of length %d exceeding the limit of %d characters.",
            len(raw),
            MAX_INPUT_LENGTH,
        )
        return None

    try:
        return int(raw.strip())
    except ValueError:
        logger.error(
            "Conversion error: input %s is not a valid integer.",
            _sanitize_for_log(raw),
        )
        return None