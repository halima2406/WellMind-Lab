"""Pages du questionnaire WHO-5, des résultats et de l'historique."""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.models import WHO5
from app.services import ServiceLLM

bp = Blueprint("questionnaire", __name__)


@bp.route("/questionnaire", methods=["GET", "POST"])
@login_required
def questionnaire():
    if request.method == "POST":
        valeurs = []
        for question in WHO5.questions:
            brut = request.form.get(f"q{question.numero}")
            valeurs.append(int(brut) if brut is not None and brut.isdigit() else None)
        if not WHO5.valider_reponses(valeurs):
            flash("Veuillez répondre aux cinq questions.", "erreur")
            return render_template("questionnaire.html", questionnaire=WHO5, saisie=request.form), 400
        evaluation = current_user.repondre_questionnaire(valeurs)
        evaluation.generer_plan(ServiceLLM.depuis_config(current_app.config))
        return redirect(url_for("questionnaire.resultats", id_evaluation=evaluation.id))
    return render_template("questionnaire.html", questionnaire=WHO5, saisie={})


@bp.route("/resultats/<int:id_evaluation>")
@login_required
def resultats(id_evaluation):
    try:
        evaluation = current_user.consulter_resultat(id_evaluation)
    except LookupError:
        abort(404)
    return render_template("resultats.html", evaluation=evaluation, questionnaire=WHO5)


@bp.route("/historique")
@login_required
def historique():
    return render_template("historique.html", evaluations=current_user.consulter_historique())
