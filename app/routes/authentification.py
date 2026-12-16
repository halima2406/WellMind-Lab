"""Pages d'inscription, de connexion et de déconnexion."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.models import Utilisateur

bp = Blueprint("auth", __name__)


@bp.route("/inscription", methods=["GET", "POST"])
def inscription():
    if current_user.is_authenticated:
        return redirect(url_for("principal.accueil"))
    if request.method == "POST":
        try:
            utilisateur = Utilisateur.creer_compte(
                nom=request.form.get("nom"),
                prenom=request.form.get("prenom"),
                email=request.form.get("email"),
                mot_de_passe=request.form.get("mot_de_passe"),
            )
        except ValueError as erreur:
            flash(str(erreur), "erreur")
            return render_template("inscription.html", saisie=request.form), 400
        utilisateur.se_connecter(request.form.get("mot_de_passe"))
        flash("Votre compte est créé. Bienvenue !", "succes")
        return redirect(url_for("principal.accueil"))
    return render_template("inscription.html", saisie={})


@bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    if current_user.is_authenticated:
        return redirect(url_for("principal.accueil"))
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        utilisateur = Utilisateur.query.filter_by(email=email).first()
        # Même message dans tous les cas : on ne révèle pas si l'adresse existe.
        if utilisateur is None or not utilisateur.se_connecter(request.form.get("mot_de_passe")):
            flash("Adresse e-mail ou mot de passe incorrect, ou compte désactivé.", "erreur")
            return render_template("connexion.html", saisie=request.form), 401
        flash("Connexion réussie.", "succes")
        suivant = request.args.get("next")
        return redirect(suivant if suivant and suivant.startswith("/") else url_for("principal.accueil"))
    return render_template("connexion.html", saisie={})


@bp.route("/deconnexion", methods=["POST"])
@login_required
def deconnexion():
    current_user.se_deconnecter()
    flash("Vous êtes déconnecté.", "info")
    return redirect(url_for("principal.accueil"))
