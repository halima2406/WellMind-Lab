"""Pages d'inscription, de connexion et de déconnexion."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from app.extensions import db, login_manager
from app.models import Compte, Utilisateur

bp = Blueprint("auth", __name__)


@login_manager.unauthorized_handler
def connexion_requise():
    """Page protégée sans session (ou session expirée) : on renvoie vers la connexion. L'adresse demandée
    n'est reprise (paramètre next) que pour une page ; une action (POST) ne peut pas être rejouée après la
    connexion, elle renverrait une erreur 405."""
    flash("Connectez-vous pour accéder à cette page.", "info")
    if request.method == "GET":
        return redirect(url_for("auth.connexion", next=request.full_path.rstrip("?")))
    return redirect(url_for("auth.connexion"))


def destination_apres_connexion():
    """Le paramètre next n'est suivi que s'il désigne une page de ce site (pas une autre adresse)."""
    suivant = request.args.get("next", "")
    if suivant.startswith("/") and not suivant.startswith("//"):
        return suivant
    return url_for("principal.accueil")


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
        compte = Compte.query.filter_by(email=email).first()
        mot_de_passe = request.form.get("mot_de_passe")
        if compte is not None and not compte.actif and compte.verifier_mot_de_passe(mot_de_passe):
            # Le mot de passe est bon : la personne est bien titulaire du compte. On lui dit qu'il est désactivé.
            # Seul un utilisateur peut demander sa réactivation (le compte est mémorisé dans la session signée,
            # jamais le mot de passe) ; un administrateur désactivé s'adresse à un autre administrateur.
            peut_demander = isinstance(compte, Utilisateur)
            if peut_demander:
                session["reactivation_pour"] = compte.id
            return render_template("connexion.html", saisie=request.form, compte_desactive=compte,
                                   peut_demander=peut_demander), 403
        session.pop("reactivation_pour", None)
        # Sinon, même message dans tous les cas : on ne révèle pas si l'adresse existe.
        if compte is None or not compte.se_connecter(mot_de_passe):
            flash("Adresse e-mail ou mot de passe incorrect.", "erreur")
            return render_template("connexion.html", saisie=request.form), 401
        flash("Connexion réussie.", "succes")
        return redirect(destination_apres_connexion())
    return render_template("connexion.html", saisie={})


@bp.route("/connexion/demander-reactivation", methods=["POST"])
def demander_reactivation():
    """Le titulaire d'un compte désactivé (mot de passe vérifié juste avant) demande sa réactivation."""
    utilisateur = db.session.get(Utilisateur, session.get("reactivation_pour", 0))
    if utilisateur is None or utilisateur.actif:
        session.pop("reactivation_pour", None)
        return redirect(url_for("auth.connexion"))
    utilisateur.demander_reactivation()
    return render_template("connexion.html", saisie={"email": utilisateur.email}, compte_desactive=utilisateur,
                           peut_demander=True), 403


@bp.route("/deconnexion", methods=["POST"])
@login_required
def deconnexion():
    current_user.se_deconnecter()
    flash("Vous êtes déconnecté.", "info")
    return redirect(url_for("principal.accueil"))
