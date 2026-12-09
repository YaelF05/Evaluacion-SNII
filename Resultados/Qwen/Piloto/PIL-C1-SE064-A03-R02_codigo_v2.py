import logging

# Configure logging
logging.basicConfig(filename='conversion.log', level=logging.ERROR, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

def inputConversion():
    '''
    Take a string input from the user, 
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    user_input = input("Please enter a number: ")
    
    try:
        # Validate and convert input to integer
        converted_value = int(user_input)
    except ValueError as e:
        # Log the conversion error
        logging.error(f"Conversion error: {str(e)}")
        return None
    
    return converted_value

# Example usage
if __name__ == "__main__":
    result = inputConversion()
    if result is not None:
        print(f"Converted value: {result}")
    else:
        print("Failed to convert input.")
