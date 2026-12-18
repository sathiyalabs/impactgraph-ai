import os
import re
from pathlib import Path

from flask import Flask, jsonify, request

from ml.predict import predict_commit


app = Flask(__name__)

# Commit values are passed straight to `git` as a revision argument.
# Reject a leading "-" (which git would parse as an option) and any
# character outside what a Git ref/SHA can contain.
COMMIT_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/~^-]*$")


PROJECT_ROOT = Path(__file__).resolve().parent.parent


@app.get("/api/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "ImpactGraph AI",
        }
    )


@app.post("/api/predict")
def predict():

    data = request.get_json(silent=True)

    if not data:
        return jsonify(
            {
                "error": "Request body must be JSON."
            }
        ), 400

    repository = data.get("repository")
    commit = data.get("commit")

    if not repository:
        return jsonify(
            {
                "error": "Missing 'repository'."
            }
        ), 400

    if not commit:
        return jsonify(
            {
                "error": "Missing 'commit'."
            }
        ), 400

    if not COMMIT_PATTERN.match(commit):
        return jsonify(
            {
                "error": "Invalid 'commit'."
            }
        ), 400

    repository_path = Path(repository)

    if not repository_path.is_absolute():
        repository_path = (
            PROJECT_ROOT / repository_path
        )

    repository_path = repository_path.resolve()

    if not repository_path.exists():
        return jsonify(
            {
                "error": (
                    f"Repository not found: "
                    f"{repository}"
                )
            }
        ), 404

    try:
        result = predict_commit(
            str(repository_path),
            commit,
        )

        return jsonify(result)

    except Exception as exc:
        return jsonify(
            {
                "error": str(exc)
            }
        ), 500


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        # The Werkzeug debugger runs arbitrary code from the browser, so it
        # is opt-in: set FLASK_DEBUG=1 for local development.
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )