import logging

# Configure logging
logging.basicConfig(filename='app.log', level=logging.ERROR, format='%(asctime)s - %(levelname)s - %(message)s')

def inputConversion():
    '''
    Take a string input from the user, 
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    user_input = input("Please enter a number: ")
    
    try:
        converted_input = int(user_input)
    except ValueError as e:
        logging.error(f"Conversion error: {e}")
        raise ValueError("Invalid input. Please enter a valid integer.") from e
    
    return converted_input
