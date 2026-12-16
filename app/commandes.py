"""Commandes Flask CLI pour l'administration."""
import click
from flask import current_app
from flask.cli import with_appcontext

from app.models import Administrateur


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


def enregistrer_commandes(app):
    app.cli.add_command(creer_admin)
