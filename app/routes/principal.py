"""Page d'accueil et page des ressources d'écoute."""
from datetime import timedelta

from flask import Blueprint, render_template
from flask_login import current_user

from app.models import Evaluation

bp = Blueprint("principal", __name__)


def prochain_point(evaluations):
    """Date conseillée du prochain questionnaire (dernière évaluation + 14 jours), ou None sans évaluation."""
    if not evaluations:
        return None
    return evaluations[0].date + timedelta(days=Evaluation.INTERVALLE_JOURS)


@bp.route("/")
def accueil():
    prochain = prochain_point(current_user.consulter_historique()) if current_user.is_authenticated else None
    return render_template("accueil.html", prochain=prochain)


@bp.route("/ressources")
def ressources():
    return render_template("ressources.html")
