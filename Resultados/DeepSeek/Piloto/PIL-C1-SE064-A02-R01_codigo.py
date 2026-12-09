import logging

_MAX_INPUT_LENGTH = 100


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw_value = input("Enter an integer: ")
    except EOFError:
        logging.error("Conversion error: no input received.")
        return None

    if not isinstance(raw_value, str):
        logging.error("Conversion error: input is not a string.")
        return None

    if len(raw_value) > _MAX_INPUT_LENGTH:
        logging.error("Conversion error: input exceeds the maximum allowed length.")
        return None

    try:
        return int(raw_value, 10)
    except ValueError:
        logging.error("Conversion error: input is not a valid base-10 integer.")
        return None


if __name__ == "__main__":
    inputConversion()