import logging

# Configure logging
logging.basicConfig(level=logging.ERROR, format='%(asctime)s - %(levelname)s - %(message)s')

def inputConversion():
    user_input = input("Please enter a string to convert to an integer: ")
    try:
        converted_value = int(user_input)
        return converted_value
    except ValueError as e:
        logging.error(f"Conversion error: {e}")
        return None
