import logging

logging.basicConfig(level=logging.ERROR)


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
        logging.error("Conversion error: could not convert %r to an integer.", user_input)
        return None


if __name__ == "__main__":
    result = inputConversion()
    print(result)