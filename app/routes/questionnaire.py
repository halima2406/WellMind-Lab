"""Pages du questionnaire WHO-5, des résultats et de l'historique."""
import threading
from datetime import datetime, timezone

from flask import Blueprint, Response, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.models import WHO5, Administrateur, Evaluation
from app.routes.principal import prochain_point
from app.services import ServiceLLM
from app.routes.pagination import numero_de_page, paginer

bp = Blueprint("questionnaire", __name__)

EVALUATIONS_PAR_PAGE = 6  # la courbe garde toutes les évaluations, la liste est découpée

# Évaluations dont le plan est en cours de génération (le modèle met une dizaine de secondes à répondre) :
# évite de lancer deux générations pour la même évaluation si la page est rechargée entre-temps.
_generations_en_cours = set()
_verrou = threading.Lock()


@bp.before_request
def refuser_aux_administrateurs():
    """Un administrateur gère les comptes et rien d'autre : ces pages lui sont fermées (403)."""
    if isinstance(current_user._get_current_object(), Administrateur):
        abort(403)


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
            return render_template("questionnaire.html", questionnaire=WHO5, saisie=request.form, longueur_max=Evaluation.LONGUEUR_MAX_COMMENTAIRE), 400
        try:
            evaluation = current_user.repondre_questionnaire(valeurs, request.form.get("commentaire"))
        except ValueError as erreur:
            flash(str(erreur), "erreur")
            return render_template("questionnaire.html", questionnaire=WHO5, saisie=request.form, longueur_max=Evaluation.LONGUEUR_MAX_COMMENTAIRE), 400
        # Le score s'affiche tout de suite ; le plan est demandé au modèle depuis la page des résultats.
        return redirect(url_for("questionnaire.resultats", id_evaluation=evaluation.id))
    return render_template("questionnaire.html", questionnaire=WHO5, saisie={}, longueur_max=Evaluation.LONGUEUR_MAX_COMMENTAIRE)


def _evaluation_ou_404(id_evaluation):
    try:
        return current_user.consulter_resultat(id_evaluation)
    except LookupError:
        abort(404)


@bp.route("/resultats/<int:id_evaluation>")
@login_required
def resultats(id_evaluation):
    evaluation = _evaluation_ou_404(id_evaluation)
    historique = current_user.consulter_historique()  # de la plus récente à la plus ancienne
    anterieures = [e for e in historique if e.date < evaluation.date]
    precedente = anterieures[0] if anterieures else None
    return render_template("resultats.html", evaluation=evaluation, questionnaire=WHO5, precedente=precedente)


@bp.route("/resultats/<int:id_evaluation>/plan", methods=["GET", "POST"])
@login_required
def plan(id_evaluation):
    """Fragment HTML du plan. POST : le génère s'il manque (appel au modèle) ; 202 tant qu'il n'est pas prêt."""
    evaluation = _evaluation_ou_404(id_evaluation)
    if evaluation.plan is None and request.method == "POST":
        with _verrou:
            deja = id_evaluation in _generations_en_cours
            _generations_en_cours.add(id_evaluation)
        if not deja:
            try:
                evaluation.generer_plan(ServiceLLM.depuis_config(current_app.config))
            finally:
                with _verrou:
                    _generations_en_cours.discard(id_evaluation)
    if evaluation.plan is None:
        return "", 202
    return render_template("_plan.html", evaluation=evaluation)


@bp.route("/resultats/<int:id_evaluation>/plan/jour/<int:numero>", methods=["POST"])
@login_required
def cocher_jour(id_evaluation, numero):
    """Coche ou décoche une journée du plan. Renvoie le compteur en JSON (appel fetch) ou revient à la page."""
    evaluation = _evaluation_ou_404(id_evaluation)
    if evaluation.plan is None:
        abort(404)
    realise = request.form.get("realise", "1") == "1"
    try:
        evaluation.plan.cocher_jour(numero, realise)
    except LookupError:
        abort(404)
    if request.headers.get("X-Requested-With") == "fetch":
        return {"numero": numero, "realise": realise, "nb_realises": evaluation.plan.nb_jours_realises(),
                "nb_jours": evaluation.plan.NB_JOURS}
    return redirect(url_for("questionnaire.resultats", id_evaluation=id_evaluation) + "#zone-plan")


@bp.route("/historique/rappel.ics")
@login_required
def rappel_calendrier():
    """Fichier calendrier (.ics) avec le prochain point conseillé, à ajouter à son agenda."""
    prochain = prochain_point(current_user.consulter_historique())
    if prochain is None:
        abort(404)
    horodatage = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lignes = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//WellMind-Lab//Rappel WHO-5//FR", "BEGIN:VEVENT",
        f"UID:wellmind-{current_user.id}-{prochain.strftime('%Y%m%d')}@wellmind-lab", f"DTSTAMP:{horodatage}",
        f"DTSTART;VALUE=DATE:{prochain.strftime('%Y%m%d')}",
        "SUMMARY:Point bien-être WHO-5 (WellMind-Lab)",
        "DESCRIPTION:Deux semaines se sont écoulées : répondez à nouveau aux cinq questions du WHO-5 pour suivre votre évolution.",
        "END:VEVENT", "END:VCALENDAR",
    ]
    return Response("\r\n".join(lignes) + "\r\n", mimetype="text/calendar",
                    headers={"Content-Disposition": "attachment; filename=rappel-wellmind-lab.ics"})


@bp.route("/historique")
@login_required
def historique():
    evaluations = current_user.consulter_historique()
    pagination = paginer(evaluations, numero_de_page(request.args.get("page")), EVALUATIONS_PAR_PAGE)
    return render_template("historique.html", evaluations=evaluations, pagination=pagination,
                           courbe=_courbe(evaluations), prochain=prochain_point(evaluations))


def _courbe(evaluations, largeur=360, hauteur=230):
    """Données de la courbe d'évolution des scores (SVG) et quelques repères chiffrés ; None s'il faut plus d'une évaluation."""
    if len(evaluations) < 2:
        return None
    gauche, droite, haut, bas = 36, 16, 20, 30
    serie = sorted(evaluations, key=lambda e: e.date)
    pas = (largeur - gauche - droite) / (len(serie) - 1)
    echelle = (hauteur - haut - bas) / 100

    def y(score):
        return round(hauteur - bas - score * echelle, 1)

    # Les dates ne sont écrites que si elles ne se chevauchent pas : toutes jusqu'à 5 points, sinon une sur n.
    saut = max(1, -(-len(serie) // 5))
    points = [
        {"x": round(gauche + i * pas, 1), "y": y(e.score), "score": e.score, "id": e.id,
         "date": e.date.strftime("%d/%m"), "afficher_date": i % saut == 0 or i == len(serie) - 1}
        for i, e in enumerate(serie)
    ]
    scores = [e.score for e in serie]
    ecart = serie[-1].score - serie[0].score
    return {
        "largeur": largeur, "hauteur": hauteur, "points": points, "x0": gauche, "x1": largeur - droite,
        "trace": " ".join(f"{p['x']},{p['y']}" for p in points),
        "graduations": [{"valeur": v, "y": y(v)} for v in (0, 25, 50, 75, 100)],
        "y_oms": y(Evaluation.SEUIL_OMS), "y_bas": y(0),
        "variation": serie[-1].score - serie[-2].score,
        "premiere": serie[0], "derniere": serie[-1], "ecart": ecart,
        "notable": abs(ecart) >= Evaluation.VARIATION_NOTABLE,
        "meilleur": max(scores), "moyenne": round(sum(scores) / len(scores)),
    }
