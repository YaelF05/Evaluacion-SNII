import logging

# Maximum number of characters accepted from the user for a single conversion.
MAX_INPUT_LENGTH = 64
# Maximum number of characters of untrusted data echoed into a log record.
MAX_LOGGED_LENGTH = 32


def _sanitize_for_log(value: str) -> str:
    """Return a short, single-line, escaped representation of untrusted text.

    Escaping non-printable characters (including CR/LF) prevents log
    injection and log forging, and truncation bounds the log record size.
    """
    try:
        escaped = value.encode("unicode_escape").decode("ascii", "replace")
    except (UnicodeError, LookupError):
        return "<unrepresentable>"
    escaped = escaped.replace("\r", "\\r").replace("\n", "\\n")
    if len(escaped) > MAX_LOGGED_LENGTH:
        escaped = escaped[:MAX_LOGGED_LENGTH] + "..."
    return escaped


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw = input()
    except (EOFError, KeyboardInterrupt):
        # Input stream unavailable / aborted: fail safely without leaking details.
        logging.error("Conversion aborted: no input could be read")
        return None

    if not isinstance(raw, str):
        logging.error("Conversion rejected: input was not text")
        return None

    candidate = raw.strip()

    if not candidate:
        logging.error("Conversion rejected: empty input")
        return None

    if len(candidate) > MAX_INPUT_LENGTH:
        logging.error(
            "Conversion rejected: input length %d exceeds the limit of %d characters",
            len(candidate),
            MAX_INPUT_LENGTH,
        )
        return None

    try:
        return int(candidate)
    except ValueError:
        logging.error(
            "Conversion error: %r (length %d) is not a valid integer",
            _sanitize_for_log(candidate),
            len(candidate),
        )
        return None
    except TypeError:
        logging.error("Conversion rejected: input type was not supported")
        return None