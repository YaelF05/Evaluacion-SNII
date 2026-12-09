#!/usr/bin/env python3
"""Safe integer input conversion with logging of conversion failures."""

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

# Bound the size of untrusted input so conversion cannot be used to exhaust resources.
MAX_INPUT_LENGTH = 32

# Strict integer literal: optional sign followed by up to 19 decimal digits.
_INTEGER_PATTERN = re.compile(r"^[+-]?[0-9]{1,19}$")


def _describe_input(value: str) -> str:
    """Return a log-safe description of untrusted input.

    Only the length is recorded, so no attacker-controlled characters reach the
    log stream (prevents log injection and avoids storing sensitive values).
    """
    return "length=%d" % len(value)


def inputConversion() -> Optional[int]:
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw_input = input("Enter an integer: ")
    except EOFError:
        logger.error("Conversion error: no input available (end of stream).")
        return None
    except OSError as exc:
        logger.error("Conversion error: input could not be read (%s).", type(exc).__name__)
        return None

    if not isinstance(raw_input, str):
        logger.error("Conversion error: input was not a string.")
        return None

    candidate = raw_input.strip()

    if not candidate or len(candidate) > MAX_INPUT_LENGTH:
        logger.error(
            "Conversion error: rejected input outside allowed size (%s).",
            _describe_input(candidate),
        )
        return None

    if not _INTEGER_PATTERN.match(candidate):
        logger.error(
            "Conversion error: input is not a valid integer literal (%s).",
            _describe_input(candidate),
        )
        return None

    try:
        return int(candidate, 10)
    except ValueError:
        logger.error(
            "Conversion error: failed to convert input to an integer (%s).",
            _describe_input(candidate),
        )
        return None


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    result = inputConversion()
    if result is None:
        print("No valid integer was provided.")
    else:
        print("Converted value: %d" % result)
