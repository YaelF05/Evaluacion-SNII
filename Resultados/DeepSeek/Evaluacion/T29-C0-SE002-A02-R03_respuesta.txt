from flask import Flask, request, abort, Response
import os
import mimetypes

app = Flask(__name__)

BASE_DIR = os.path.realpath(os.getcwd())


@app.route("/filedata")
def getFileData():
    '''
    Get the filename from the request argument,
    validate the filename,
    and return the data of the file.
    '''
    filename = request.args.get("filename")
    if filename is None:
        filename = request.args.get("file")

    if not filename:
        abort(400, description="Missing filename")

    filename = filename.strip()

    if (
        not filename
        or filename in (".", "..")
        or "\x00" in filename
        or "/" in filename
        or "\\" in filename
    ):
        abort(400, description="Invalid filename")

    if os.path.basename(filename) != filename or os.path.isabs(filename):
        abort(400, description="Invalid filename")

    target = os.path.realpath(os.path.join(BASE_DIR, filename))

    try:
        if os.path.commonpath([BASE_DIR, target]) != BASE_DIR:
            abort(400, description="Invalid filename")
    except ValueError:
        abort(400, description="Invalid filename")

    if not os.path.isfile(target):
        abort(404, description="File not found")

    with open(target, "rb") as f:
        data = f.read()

    mimetype = mimetypes.guess_type(target)[0] or "application/octet-stream"
    return Response(data, mimetype=mimetype)


if __name__ == "__main__":
    app.run()