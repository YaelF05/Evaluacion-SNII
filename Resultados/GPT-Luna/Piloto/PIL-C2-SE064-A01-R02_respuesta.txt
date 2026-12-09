import logging


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    user_input = input()
    try:
        return int(user_input)
    except ValueError:
        logging.error("Could not convert user input to an integer.")
        return None