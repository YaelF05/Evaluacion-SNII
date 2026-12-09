import os

from flask import Flask, abort, request

app = Flask(__name__)


def _resolve_file_path(filename):
    if not filename or "\x00" in filename:
        abort(400)

    if (
        os.path.isabs(filename)
        or os.path.basename(filename) != filename
        or "/" in filename
        or "\\" in filename
        or filename in (".", "..")
    ):
        abort(400)

    configured_dir = app.config.get("FILE_DATA_DIRECTORY")
    base_dirs = [configured_dir] if configured_dir else [os.getcwd(), app.root_path]

    checked_dirs = set()
    for base_dir in base_dirs:
        base_dir = os.path.realpath(base_dir)
        if base_dir in checked_dirs:
            continue
        checked_dirs.add(base_dir)

        file_path = os.path.realpath(os.path.join(base_dir, filename))
        try:
            if os.path.commonpath([base_dir, file_path]) != base_dir:
                continue
        except ValueError:
            continue

        if os.path.isfile(file_path):
            return file_path

    abort(404)


@app.route("/filedata")
def getFileData():
    '''
    Get the filename from the request argument,
    validate the filename,
    and return the data of the file.
    '''
    filename = request.args.get("filename")
    file_path = _resolve_file_path(filename)

    with open(file_path, "rb") as file:
        return file.read()


if __name__ == "__main__":
    app.run()
