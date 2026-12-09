import logging

logging.basicConfig(level=logging.INFO)


def inputConversion():
    '''
    Take a string input from the user, 
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    user_input = input("Enter an integer: ")

    try:
        converted_input = int(user_input)
    except ValueError:
        logging.error(
            "Conversion error: '%s' cannot be converted to an integer.",
            user_input,
        )
        return None

    return converted_input


if __name__ == "__main__":
    result = inputConversion()
    if result is not None:
        print(f"Converted value: {result}")
    else:
        print("Conversion failed. Please enter a valid integer.")
        