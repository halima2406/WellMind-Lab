"""Page d'accueil et page des ressources d'écoute."""
from datetime import datetime, timedelta, timezone

from flask import Blueprint, render_template
from flask_login import current_user

from app.models import WHO5, Evaluation

bp = Blueprint("principal", __name__)


def prochain_point(evaluations):
    """Date conseillée du prochain questionnaire (dernière évaluation + 14 jours), ou None sans évaluation."""
    if not evaluations:
        return None
    return evaluations[0].date + timedelta(days=Evaluation.INTERVALLE_JOURS)


def plan_termine(evaluations):
    """La dernière évaluation si son plan de 7 jours est arrivé à son terme, sinon None."""
    if not evaluations or evaluations[0].plan is None:
        return None
    maintenant = datetime.now(timezone.utc).replace(tzinfo=None)
    derniere = evaluations[0]
    return derniere if derniere.date + timedelta(days=derniere.plan.NB_JOURS) <= maintenant else None


@bp.route("/")
def accueil():
    evaluations = current_user.consulter_historique() if current_user.is_authenticated else []
    return render_template(
        "accueil.html",
        derniere=evaluations[0] if evaluations else None,
        prochain=prochain_point(evaluations),
        bilan=plan_termine(evaluations),
        questions=WHO5.questions,
    )


@bp.route("/ressources")
def ressources():
    return render_template("ressources.html")
