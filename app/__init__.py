"""WellMind-Lab : application web de bien-être psychologique (fins éducatives uniquement)."""
import os
from datetime import datetime, timezone

from flask import Flask, request
from flask_login import current_user

from app.config import Config
from app.extensions import db, login_manager


def create_app(config_class=Config):
    """Fabrique de l'application : crée, configure et assemble l'application Flask."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    from app import models  # noqa: F401  (enregistre les tables auprès de SQLAlchemy)
    from app.commandes import enregistrer_commandes
    from app.routes import enregistrer_blueprints

    enregistrer_blueprints(app)
    enregistrer_commandes(app)

    @app.after_request
    def interdire_la_mise_en_cache(reponse):
        """Les pages vues en étant connecté ne sont pas gardées par le navigateur : après une déconnexion,
        le bouton « retour » redemande la page au serveur, qui renvoie vers la connexion."""
        if request.endpoint != "static" and current_user.is_authenticated:
            reponse.headers["Cache-Control"] = "no-store"
        return reponse

    @app.context_processor
    def variables_globales():
        """Pour tous les gabarits : la date courante (UTC, comme les évaluations) et le test de rôle."""
        from app.models import Administrateur

        return {"now": datetime.now(timezone.utc).replace(tzinfo=None),
                "est_administrateur": lambda compte: isinstance(compte, Administrateur)}

    with app.app_context():
        db.create_all()

    return app
