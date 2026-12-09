import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def inputConversion():
    '''
    Take a string input from the user, 
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    user_input = input("Please enter a string to convert to an integer: ")
    
    try:
        # Attempt to convert the input to an integer
        converted_value = int(user_input)
        return converted_value
    except ValueError:
        # Log the conversion error
        logging.error(f"Conversion error: '{user_input}' is not a valid integer.")
        return None
