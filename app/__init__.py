import os

from flask import Flask

from app.extensions import db
from app.routes import register_routes
from app.seed import seed_database


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "cldae-mhs-demo-local-only"
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    db_path = os.path.join(base_dir, "data", "cldae_mhs.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    register_routes(app)

    with app.app_context():
        db.create_all()
        seed_database()

    @app.context_processor
    def inject_globals():
        return {"SYSTEM_NAME": "CLDAE-MHS 情绪辅助筛查系统"}

    return app
