import logging

# Configure logging
logging.basicConfig(level=logging.ERROR, format='%(asctime)s - %(levelname)s - %(message)s')

def inputConversion():
    '''
    Take a string input from the user, 
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    user_input = input("Please enter a number: ")
    try:
        converted_input = int(user_input)
        return converted_input
    except ValueError:
        logging.error(f"Conversion error: '{user_input}' is not a valid integer.")
        return None

# Example usage
if __name__ == "__main__":
    result = inputConversion()
    if result is not None:
        print(f"Converted integer: {result}")
    else:
        print("Failed to convert input to an integer.")
