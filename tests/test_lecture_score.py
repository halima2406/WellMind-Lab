"""Tests de la lecture officielle OMS du score (ajout au-delà du sujet, sans diagnostic)."""
import pytest

from app.models import Evaluation, Utilisateur
from app.services import ServiceLLM

COMPTE = dict(nom="Camara", prenom="Halima", email="halima@example.org", mot_de_passe="motdepasse123")


@pytest.mark.parametrize("score, niveau", [(0, "faible"), (48, "faible"), (49, "faible"), (50, "satisfaisant"), (100, "satisfaisant")])
def test_seuil_officiel_a_50(app, score, niveau):
    lecture = Evaluation(score=score).lecture_score()
    assert lecture["niveau"] == niveau
    assert "OMS" in lecture["message"]


def test_la_lecture_ne_pose_aucun_diagnostic(app):
    filtre = ServiceLLM()
    for score in (0, 40, 60):
        lecture = Evaluation(score=score).lecture_score()
        assert not filtre.contient_recommandation_medicale(lecture["libelle"] + " " + lecture["message"])


def test_lecture_affichee_sur_resultats_et_historique(client, app):
    Utilisateur.creer_compte(**COMPTE)
    client.post("/connexion", data={"email": COMPTE["email"], "mot_de_passe": COMPTE["mot_de_passe"]})
    html = client.post("/questionnaire", data={"q1": "1", "q2": "1", "q3": "1", "q4": "1", "q5": "1"},
                       follow_redirects=True).get_data(as_text=True)
    assert "Bien-être faible" in html and "professionnel de santé" in html
    client.post("/questionnaire", data={"q1": "4", "q2": "4", "q3": "4", "q4": "4", "q5": "4"})
    html = client.get("/historique").get_data(as_text=True)
    assert "Bien-être faible" in html and "Bien-être satisfaisant" in html
