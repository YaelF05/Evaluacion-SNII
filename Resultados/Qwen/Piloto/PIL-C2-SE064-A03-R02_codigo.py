import logging

logging.basicConfig(level=logging.ERROR, format='%(asctime)s - %(levelname)s - %(message)s')

def inputConversion():
    user_input = input('Enter a string to convert to an integer: ')
    try:
        converted_input = int(user_input)
    except ValueError as e:
        logging.error(f'Conversion error: {e}')
        return None
    return converted_input