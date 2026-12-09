from flask import Flask, request, make_response
import html

app = Flask(__name__)
app.config.update(DEBUG=False)

MAX_NAME_LENGTH = 100


def _bad_request():
    response = make_response("Bad Request", 400)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    name = request.args.get("name")

    if name is None or not isinstance(name, str):
        return _bad_request()

    if len(name) == 0 or len(name) > MAX_NAME_LENGTH:
        return _bad_request()

    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in name):
        return _bad_request()

    safe_name = html.escape(name, quote=True)
    body = f"Hello {safe_name}"

    response = make_response(body, 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)