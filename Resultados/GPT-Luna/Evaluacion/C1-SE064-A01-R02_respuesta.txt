import logging


def inputConversion():
    """Read a string from the user and convert it to an integer.

    Log a conversion error if the input is not a valid integer, then return
    the converted value. Invalid input returns None.
    """
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Could not convert user input to an integer.")
        return None