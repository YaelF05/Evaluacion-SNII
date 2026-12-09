def build_redirect_page(target_url):
    try:
        # Validate the target_url to ensure it is a string
        if not isinstance(target_url, str):
            raise ValueError("target_url must be a string")

        # Construct the HTML page with the redirect
        html_content = f'<html><head><meta http-equiv="refresh" content="0;url={target_url}"></head><body>Go to <a href="{target_url}">{target_url}</a></body></html>'
        return html_content
    except Exception as e:
        # Raise an exception if something goes wrong
        raise RuntimeError(f"Failed to build redirect page: {str(e)}")
