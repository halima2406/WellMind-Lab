"""Pages d'inscription, de connexion et de déconnexion."""
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from app.extensions import db, login_manager
from app.models import CodeOTP, Compte, Utilisateur
from app.services import ServiceEmail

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
        return _envoyer_code_et_rediriger(utilisateur, "Votre compte est créé. Il reste à vérifier votre adresse e-mail.")
    return render_template("inscription.html", saisie={})


# ------------------------------------------------------------ vérification de l'adresse e-mail par code OTP («ajout»)
def _envoyer_code_et_rediriger(utilisateur, message):
    """Génère et envoie un code, mémorise le compte en attente dans la session signée, va à la page de saisie."""
    code = utilisateur.demander_code_otp(ServiceEmail.depuis_config(current_app.config))
    session["verification_pour"] = utilisateur.id
    session["code_local"] = None if code.envoye else code.code  # affiché seulement sans serveur e-mail
    flash(message, "succes")
    return redirect(url_for("auth.verifier_email"))


def _utilisateur_en_attente():
    utilisateur = db.session.get(Utilisateur, session.get("verification_pour", 0))
    if utilisateur is None or utilisateur.email_verifie:
        session.pop("verification_pour", None)
        session.pop("code_local", None)
        return None
    return utilisateur


def _page_verification(utilisateur, statut=200):
    code = utilisateur.code_otp
    essais = max(0, CodeOTP.NB_ESSAIS_MAX - code.tentatives) if code is not None and not code.est_expire() else 0
    return render_template("verifier_email.html", email=utilisateur.email, longueur=CodeOTP.LONGUEUR,
                           validite=CodeOTP.VALIDITE_MINUTES, essais=essais,
                           code_affiche=session.get("code_local")), statut


@bp.route("/inscription/verifier", methods=["GET", "POST"])
def verifier_email():
    """Saisie du code reçu. Bon code : l'adresse est vérifiée et la personne peut se connecter."""
    utilisateur = _utilisateur_en_attente()
    if utilisateur is None:
        return redirect(url_for("auth.inscription"))
    if request.method == "POST":
        if utilisateur.confirmer_email(request.form.get("code")):
            session.pop("verification_pour", None)
            session.pop("code_local", None)
            flash("Adresse e-mail vérifiée. Vous pouvez vous connecter.", "succes")
            return redirect(url_for("auth.connexion"))
        if utilisateur.code_otp is None or utilisateur.code_otp.est_expire():
            flash("Ce code n'est plus valable : demandez-en un nouveau.", "erreur")
        else:
            flash("Code incorrect.", "erreur")
        return _page_verification(utilisateur, 400)
    return _page_verification(utilisateur)


@bp.route("/inscription/renvoyer", methods=["POST"])
def renvoyer_code():
    utilisateur = _utilisateur_en_attente()
    if utilisateur is None:
        return redirect(url_for("auth.inscription"))
    return _envoyer_code_et_rediriger(utilisateur, "Un nouveau code vient d'être envoyé.")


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
        if isinstance(compte, Utilisateur) and compte.actif and not compte.email_verifie \
                and compte.verifier_mot_de_passe(mot_de_passe):
            # Titulaire authentifié mais adresse jamais confirmée : on relance la vérification.
            return _envoyer_code_et_rediriger(compte, "Votre adresse e-mail n'est pas encore vérifiée : un nouveau code "
                                                      "vient d'être envoyé.")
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
