import logging


def inputConversion():
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Could not convert input to an integer: %r", user_input)
        return None