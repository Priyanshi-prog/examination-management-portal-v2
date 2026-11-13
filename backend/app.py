from flask import Flask, jsonify
from config import Config
from models import db
from seed import create_tables_and_admin


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok"})

    return app


app = create_app()
create_tables_and_admin(app)

if __name__ == "__main__":
    app.run(debug=True, port=5000)