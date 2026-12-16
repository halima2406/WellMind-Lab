"""Pages de l'application, regroupées par partie du sujet."""
from app.routes.principal import bp as principal_bp


def enregistrer_blueprints(app):
    app.register_blueprint(principal_bp)
