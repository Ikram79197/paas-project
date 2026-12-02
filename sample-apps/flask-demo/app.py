import os
import socket

from flask import Flask

app = Flask(__name__)


@app.route("/")
def index():
    name = os.environ.get("APP_NAME", "Flask Demo")
    return (
        f"<h1>{name}</h1>"
        "<p>Application Python deployee sur notre PaaS.</p>"
        f"<p>Conteneur : {socket.gethostname()}</p>"
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
