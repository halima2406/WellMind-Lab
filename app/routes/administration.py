"""Page d'administration : gestion des comptes par un administrateur."""
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Administrateur, Compte, Utilisateur

bp = Blueprint("admin", __name__, url_prefix="/admin")


def administrateur_requis(vue):
    """Décorateur : connecté ET administrateur, sinon 403."""
    @wraps(vue)
    @login_required
    def verifier(*args, **kwargs):
        if not isinstance(current_user._get_current_object(), Administrateur):
            abort(403)
        return vue(*args, **kwargs)
    return verifier


@bp.route("/comptes")
@administrateur_requis
def comptes():
    filtre = request.args.get("etat", "tous")
    tous = current_user.lister_comptes()
    if filtre == "actifs":
        liste = current_user.lister_comptes(actif=True)
    elif filtre == "inactifs":
        liste = current_user.lister_comptes(actif=False)
    else:
        filtre = "tous"
        liste = tous
    nb_actifs = sum(1 for c in tous if c.actif)
    nb_demandes = sum(1 for c in tous if isinstance(c, Utilisateur) and not c.actif and c.demande_reactivation is not None)
    return render_template(
        "administration.html", comptes=liste, filtre=filtre,
        total=len(tous), nb_actifs=nb_actifs, nb_inactifs=len(tous) - nb_actifs, nb_demandes=nb_demandes,
    )


@bp.route("/comptes/<int:id>/desactiver", methods=["POST"])
@administrateur_requis
def desactiver(id):
    compte = db.session.get(Compte, id)
    if compte is None:
        abort(404)
    try:
        current_user.desactiver_compte(compte)
        flash(f"Le compte de {compte.prenom} {compte.nom} a été désactivé.", "succes")
    except ValueError as erreur:
        flash(str(erreur), "erreur")
    return redirect(url_for("admin.comptes"))


@bp.route("/comptes/<int:id>/reactiver", methods=["POST"])
@administrateur_requis
def reactiver(id):
    compte = db.session.get(Compte, id)
    if compte is None:
        abort(404)
    current_user.reactiver_compte(compte)
    flash(f"Le compte de {compte.prenom} {compte.nom} a été réactivé.", "succes")
    return redirect(url_for("admin.comptes"))


@bp.route("/comptes/<int:id>/supprimer", methods=["POST"])
@administrateur_requis
def supprimer(id):
    compte = db.session.get(Compte, id)
    if compte is None:
        abort(404)
    try:
        current_user.supprimer_compte(compte)
        flash(f"Le compte a été supprimé.", "succes")
    except ValueError as erreur:
        flash(str(erreur), "erreur")
    return redirect(url_for("admin.comptes"))
