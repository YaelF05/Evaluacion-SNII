import logging

# Configure logging
logging.basicConfig(level=logging.ERROR, filename='app.log', filemode='a',
                    format='%(asctime)s - %(levelname)s - %(message)s')

def inputConversion():
    user_input = input("Enter a number: ")
    try:
        converted_input = int(user_input)
        return converted_input
    except ValueError:
        logging.error(f"Conversion error: '{user_input}' is not a valid integer.")
        return None
