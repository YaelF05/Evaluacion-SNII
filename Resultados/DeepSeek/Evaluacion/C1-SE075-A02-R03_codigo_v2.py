import unicodedata

from flask import Flask, current_app, request

app = Flask(__name__)
app.config.update(DEBUG=False, TESTING=False)

MAX_QUERY_BYTES = 4096
MAX_INPUT_CHARS = 1024


def _escape_for_log(value: str) -> str:
    escaped = []
    for ch in value:
        if ch == "\\":
            escaped.append("\\\\")
        elif ch == "\r":
            escaped.append("\\r")
        elif ch == "\n":
            escaped.append("\\n")
        elif ch == "\t":
            escaped.append("\\t")
        elif unicodedata.category(ch) in {"Cc", "Cf", "Cs", "Zl", "Zp"}:
            code_point = ord(ch)
            if code_point <= 0xFFFF:
                escaped.append(f"\\u{code_point:04x}")
            else:
                escaped.append(f"\\U{code_point:08x}")
        else:
            escaped.append(ch)
    return "".join(escaped)


def _bad_request(reason: str):
    current_app.logger.warning("Rejected /log request: %s", reason)
    return "Bad Request", 400


@app.route("/log", methods=["GET"])
def log():
    if len(request.query_string) > MAX_QUERY_BYTES:
        current_app.logger.warning("Rejected /log request: query string too large")
        return "Request Entity Too Large", 413

    values = request.args.getlist("input")
    if len(values) != 1:
        return _bad_request("expected exactly one input parameter")

    input_value = values[0]
    if len(input_value) > MAX_INPUT_CHARS:
        return _bad_request("input parameter too long")

    safe_input = _escape_for_log(input_value)
    current_app.logger.error("User input: %s", safe_input)
    return "Logged", 200


if __name__ == "__main__":
    app.run(debug=False)