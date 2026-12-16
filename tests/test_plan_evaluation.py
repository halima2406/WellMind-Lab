"""Tests de Evaluation.generer_plan() et de l'affichage du plan sur la page résultats."""
from app.extensions import db
from app.models import Evaluation, PlanBienEtre, Utilisateur
from app.services import ServiceLLM

COMPTE = dict(nom="Camara", prenom="Halima", email="halima@example.org", mot_de_passe="motdepasse123")


def test_generer_plan_enregistre_le_plan_avec_l_evaluation(app):
    utilisateur = Utilisateur.creer_compte(**COMPTE)
    evaluation = utilisateur.repondre_questionnaire([2, 2, 2, 2, 2])
    plan = evaluation.generer_plan(ServiceLLM.depuis_config(app.config))
    assert plan.id is not None
    assert plan.evaluation is evaluation
    assert db.session.get(Evaluation, evaluation.id).plan.get_jour(1).startswith("Jour 1")
    db.session.delete(evaluation)
    db.session.commit()
    assert PlanBienEtre.query.count() == 0  # composition : le plan part avec l'évaluation


def test_regenerer_le_plan_remplace_l_ancien(app):
    from app.models import PlanBienEtre, Utilisateur
    from app.services import ServiceLLM
    utilisateur = Utilisateur.creer_compte("Dupont", "Marie", "marie@example.org", "Exemple2026!")
    evaluation = utilisateur.repondre_questionnaire([3, 3, 3, 3, 3])
    service = ServiceLLM.depuis_config(app.config)
    premier = evaluation.generer_plan(service)
    second = evaluation.generer_plan(service)
    assert second is not premier
    assert PlanBienEtre.query.count() == 1


def test_la_page_resultats_affiche_le_plan(client, app):
    Utilisateur.creer_compte(**COMPTE)
    client.post("/connexion", data={"email": COMPTE["email"], "mot_de_passe": COMPTE["mot_de_passe"]})
    html = client.post("/questionnaire", data={"q1": "1", "q2": "1", "q3": "1", "q4": "1", "q5": "1"},
                       follow_redirects=True).get_data(as_text=True)
    assert "plan de bien-être sur 7 jours" in html
    assert html.count("<li>Jour ") == 7
    assert "pas disponible" in html  # sans Ollama pendant les tests : secours annoncé clairement
    assert "ni un diagnostic ni un traitement" in html
