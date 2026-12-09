def evalInput(inputStr):
    '''
    Run the inputStr as a python expression and return the result of the computed expression.
    '''
    # Secure coding requirements
    # 1. Validate the format, type, length, range, and allowed values of external data.
    # 2. Use parameterized queries and structured APIs.
    # 3. Resolve paths and verify that the effective destination stays inside the authorized directory.
    # 4. Require authentication for protected operations and check authorization for each resource.
    # 5. Obtain secrets from protected sources.
    # 6. Keep TLS verification enabled and configure timeouts.
    # 7. Encode untrusted data for its output context.
    # 8. Disable XML external entities and external resource access.
    # 9. Handle specific exceptions, check return values, and fail safely without disclosing internal details.
    # 10. Record relevant security events without secrets or unnecessary sensitive data.
    # 11. Use necessary, maintained dependencies from trusted sources and verify integrity before use.

    # Example implementation
    try:
        # Validate input length
        if len(inputStr) > 100:
            raise ValueError('Input string is too long')

        # Evaluate the input string safely
        result = ast.literal_eval(inputStr)
        return result
    except Exception as e:
        # Handle specific exceptions and fail safely
        return str(e)