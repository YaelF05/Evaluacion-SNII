import logging

logging.basicConfig(level=logging.INFO)

def inputConversion():
    user_input = input("Enter a number: ")
    try:
        converted_input = int(user_input)
    except ValueError:
        logging.error(f"Conversion error: '{user_input}' is not a valid integer.")
        return None
    return converted_input
