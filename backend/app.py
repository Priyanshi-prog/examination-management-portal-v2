from flask import Flask, jsonify
from flask_jwt_extended import JWTManager
from config import Config
from models import db
from seed import create_tables_and_admin
from routes.auth import auth_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    JWTManager(app)
    app.register_blueprint(auth_bp)

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok"})

    return app


app = create_app()
create_tables_and_admin(app)

if __name__ == "__main__":
    app.run(debug=True, port=5000)