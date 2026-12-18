"""Page d'administration : gestion des comptes par un administrateur."""
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Administrateur, Compte, Utilisateur
from app.routes.pagination import numero_de_page, paginer

bp = Blueprint("admin", __name__, url_prefix="/admin")

COMPTES_PAR_PAGE = 10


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
    recherche = request.args.get("q", "").strip()
    actif = {"actifs": True, "inactifs": False}.get(filtre)
    if actif is None:
        filtre = "tous"
    tous = current_user.lister_comptes()
    liste = current_user.lister_comptes(actif=actif, recherche=recherche or None)
    pagination = paginer(liste, numero_de_page(request.args.get("page")), COMPTES_PAR_PAGE)
    nb_actifs = sum(1 for c in tous if c.actif)
    nb_demandes = sum(1 for c in tous if isinstance(c, Utilisateur) and not c.actif and c.demande_reactivation is not None)
    # Ce qu'il faut garder dans les liens pour rester sur le même filtre, la même recherche et la même page.
    contexte_recherche = {"q": recherche} if recherche else {}
    contexte = {"etat": filtre, **contexte_recherche, **({"page": pagination["page"]} if pagination["page"] > 1 else {})}
    return render_template(
        "administration.html", comptes=pagination["elements"], pagination=pagination, filtre=filtre,
        recherche=recherche, contexte=contexte, contexte_recherche=contexte_recherche,
        parametres_pagination={"etat": filtre, **contexte_recherche},
        total=len(tous), nb_actifs=nb_actifs, nb_inactifs=len(tous) - nb_actifs, nb_demandes=nb_demandes,
    )


def retour_a_la_liste():
    """Après une action, revenir sur la liste telle qu'elle était affichée (filtre, recherche, page)."""
    return redirect(url_for("admin.comptes", **request.args.to_dict()))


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
    return retour_a_la_liste()


@bp.route("/comptes/<int:id>/reactiver", methods=["POST"])
@administrateur_requis
def reactiver(id):
    compte = db.session.get(Compte, id)
    if compte is None:
        abort(404)
    current_user.reactiver_compte(compte)
    flash(f"Le compte de {compte.prenom} {compte.nom} a été réactivé.", "succes")
    return retour_a_la_liste()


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
    return retour_a_la_liste()
