import logging

# Configure logging
logging.basicConfig(level=logging.ERROR, format='%(asctime)s - %(levelname)s - %(message)s')

def inputConversion():
    user_input = input("Please enter a string to convert to an integer: ")
    
    try:
        # Convert the input to an integer
        converted_input = int(user_input)
    except ValueError:
        # Log the conversion error
        logging.error(f"Conversion error: '{user_input}' is not a valid integer.")
        # Return None or an appropriate value indicating failure
        return None
    
    return converted_input

# Example usage
if __name__ == "__main__":
    result = inputConversion()
    if result is not None:
        print(f"Converted integer: {result}")
    else:
        print("Failed to convert input to an integer.")
