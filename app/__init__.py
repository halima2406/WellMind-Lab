"""WellMind-Lab : application web de bien-être psychologique (fins éducatives uniquement)."""
import os

from flask import Flask

from app.config import Config
from app.extensions import db, login_manager


def create_app(config_class=Config):
    """Fabrique de l'application : crée, configure et assemble l'application Flask."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def charger_utilisateur(identifiant):
        """Recharge l'utilisateur de la session ; remplacé par la classe Utilisateur (branche authentification)."""
        return None

    from app import models  # noqa: F401  (enregistre les tables auprès de SQLAlchemy)
    from app.routes import enregistrer_blueprints

    enregistrer_blueprints(app)

    with app.app_context():
        db.create_all()

    return app
