import logging

# Configure logging
logging.basicConfig(level=logging.ERROR, format='%(asctime)s - %(levelname)s - %(message)s')

def inputConversion():
    user_input = input("Please enter a number: ")
    try:
        converted_input = int(user_input)
    except ValueError:
        logging.error(f"Conversion error: '{user_input}' is not a valid integer.")
        return None
    return converted_input
