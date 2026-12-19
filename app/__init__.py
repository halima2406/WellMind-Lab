"""WellMind-Lab : application web de bien-être psychologique (fins éducatives uniquement)."""
import os
from datetime import datetime, timezone

from flask import Flask, request
from flask_login import current_user

from app.config import Config
from app.csrf import generer_jeton, verifier_jeton
from app.extensions import db, login_manager


def create_app(config_class=Config):
    """Fabrique de l'application : crée, configure et assemble l'application Flask."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    from app import models  # noqa: F401  (enregistre les tables auprès de SQLAlchemy)
    from app.commandes import completer_schema, creer_admin_depuis_config, creer_demo_depuis_config, enregistrer_commandes
    from app.routes import enregistrer_blueprints

    enregistrer_blueprints(app)
    enregistrer_commandes(app)

    app.before_request(verifier_jeton)

    @app.after_request
    def interdire_la_mise_en_cache(reponse):
        """Les pages vues en étant connecté ne sont pas gardées par le navigateur : après une déconnexion,
        le bouton « retour » redemande la page au serveur, qui renvoie vers la connexion."""
        if request.endpoint != "static" and current_user.is_authenticated:
            reponse.headers["Cache-Control"] = "no-store"
        return reponse

    @app.context_processor
    def variables_globales():
        """Pour tous les gabarits : la date courante, le test de rôle et le jeton CSRF."""
        from app.models import Administrateur

        return {"now": datetime.now(timezone.utc).replace(tzinfo=None),
                "est_administrateur": lambda compte: isinstance(compte, Administrateur),
                "csrf_token": generer_jeton}

    with app.app_context():
        db.create_all()
    completer_schema(app)
    creer_admin_depuis_config(app)
    creer_demo_depuis_config(app)

    return app
