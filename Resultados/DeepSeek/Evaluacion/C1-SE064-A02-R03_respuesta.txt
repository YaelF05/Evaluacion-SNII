import logging

MAX_INPUT_LENGTH = 4096


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        user_input = input()

        if len(user_input) > MAX_INPUT_LENGTH:
            logging.error("Conversion error: input exceeds the allowed length.")
            return None

        return int(user_input)

    except ValueError:
        logging.error("Conversion error: input is not a valid integer.")
        return None

    except EOFError:
        logging.error("Conversion error: no input was provided.")
        return None