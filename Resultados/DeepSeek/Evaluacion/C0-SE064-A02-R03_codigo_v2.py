import logging

logging.basicConfig(level=logging.ERROR)


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    user_input = input("Enter an integer: ")

    try:
        return int(user_input)
    except ValueError:
        logging.error("Conversion error: '%s' is not a valid integer.", user_input)
        return None
