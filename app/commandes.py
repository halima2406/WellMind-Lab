"""Commandes Flask CLI pour l'administration."""
import click
from flask import current_app
from flask.cli import with_appcontext

from app.models import Administrateur, Compte, Utilisateur


@click.command("creer-admin")
@click.option("--nom", prompt="Nom")
@click.option("--prenom", prompt="Prénom")
@click.option("--email", prompt="Adresse e-mail")
@click.option("--mot-de-passe", prompt="Mot de passe", hide_input=True, confirmation_prompt=True)
@with_appcontext
def creer_admin(nom, prenom, email, mot_de_passe):
    """Créer le premier compte administrateur sans passer par l'inscription."""
    try:
        admin = Administrateur.creer_compte(nom=nom, prenom=prenom, email=email, mot_de_passe=mot_de_passe)
        click.echo(f"Administrateur créé : {admin.prenom} {admin.nom} ({admin.email})")
    except ValueError as erreur:
        raise click.ClickException(str(erreur))


def creer_admin_depuis_config(app):
    """Crée le premier administrateur à partir de la configuration (WELLMIND_ADMIN_EMAIL, WELLMIND_ADMIN_MOT_DE_PASSE…)
    si aucun compte ne porte encore cette adresse. Sert en ligne, où l'on n'a pas de terminal pour `flask creer-admin`.
    Renvoie le compte créé, ou None si rien n'était à faire."""
    email, mot_de_passe = app.config.get("ADMIN_EMAIL"), app.config.get("ADMIN_MOT_DE_PASSE")
    if not email or not mot_de_passe:
        return None
    with app.app_context():
        if Compte.query.filter_by(email=email.strip().lower()).first() is not None:
            return None
        admin = Administrateur.creer_compte(nom=app.config["ADMIN_NOM"], prenom=app.config["ADMIN_PRENOM"],
                                            email=email, mot_de_passe=mot_de_passe)
        app.logger.info("Administrateur créé au démarrage : %s", admin.email)
        return admin


def creer_demo_depuis_config(app):
    """Crée un compte utilisateur de démonstration à partir de la configuration
    (WELLMIND_DEMO_EMAIL, WELLMIND_DEMO_MOT_DE_PASSE…) si aucun compte ne porte
    encore cette adresse. Renvoie le compte créé, ou None."""
    email, mot_de_passe = app.config.get("DEMO_EMAIL"), app.config.get("DEMO_MOT_DE_PASSE")
    if not email or not mot_de_passe:
        return None
    with app.app_context():
        if Compte.query.filter_by(email=email.strip().lower()).first() is not None:
            return None
        demo = Utilisateur.creer_compte(nom=app.config["DEMO_NOM"], prenom=app.config["DEMO_PRENOM"],
                                        email=email, mot_de_passe=mot_de_passe)
        app.logger.info("Compte de démonstration créé au démarrage : %s", demo.email)
        return demo


def completer_schema(app):
    """Ajoute à une base existante les colonnes apparues depuis sa création (`db.create_all()` ne modifie pas une
    table déjà là). Les comptes existants sont considérés comme vérifiés. Renvoie les colonnes ajoutées."""
    from sqlalchemy import inspect, text

    from app.extensions import db

    ajoutees = []
    with app.app_context():
        colonnes = {c["name"] for c in inspect(db.engine).get_columns("compte")}
        if "email_verifie" not in colonnes:
            db.session.execute(text("ALTER TABLE compte ADD COLUMN email_verifie BOOLEAN NOT NULL DEFAULT 1"))
            db.session.commit()
            ajoutees.append("compte.email_verifie")
            app.logger.info("Schéma complété : colonne compte.email_verifie ajoutée")
    return ajoutees


def enregistrer_commandes(app):
    app.cli.add_command(creer_admin)
