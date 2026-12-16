"""WellMind-Lab : application web de bien-être psychologique (fins éducatives uniquement)."""
import os
from datetime import datetime, timezone

from flask import Flask, request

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
        """Aucune page n'est gardée par le navigateur : après une déconnexion, le bouton « retour »
        redemande la page au serveur, qui renvoie vers la connexion au lieu d'afficher une copie."""
        if request.endpoint != "static":
            reponse.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            reponse.headers["Pragma"] = "no-cache"
            reponse.headers["Expires"] = "0"
        return reponse

    @app.context_processor
    def variables_globales():
        """La date et l'heure courantes (UTC, comme les évaluations) pour tous les gabarits."""
        return {"now": datetime.now(timezone.utc).replace(tzinfo=None)}

    with app.app_context():
        db.create_all()

    return app
