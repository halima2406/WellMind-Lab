"""Pages de l'application, regroupées par partie du sujet."""
from app.routes.administration import bp as admin_bp
from app.routes.authentification import bp as auth_bp
from app.routes.principal import bp as principal_bp
from app.routes.questionnaire import bp as questionnaire_bp


def enregistrer_blueprints(app):
    app.register_blueprint(principal_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(questionnaire_bp)
    app.register_blueprint(admin_bp)
