from flask import Flask, jsonify
from flask_jwt_extended import JWTManager
from config import Config
from models import db
from seed import create_tables_and_admin
from routes.auth import auth_bp
from flask_cors import CORS
from routes.admin import admin_bp
from routes.examiner import examiner_bp
from routes.student import student_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    CORS(app)
    JWTManager(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(examiner_bp)
    app.register_blueprint(student_bp)

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok"})

    return app


app = create_app()
create_tables_and_admin(app)

if __name__ == "__main__":
    app.run(debug=True, port=5000)