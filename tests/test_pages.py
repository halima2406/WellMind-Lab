"""Tests des pages questionnaire, résultats et historique (accès protégés)."""
import pytest

from app.models import Utilisateur

COMPTE = dict(nom="Camara", prenom="Halima", email="halima@example.org", mot_de_passe="motdepasse123")
AUTRE = dict(nom="Autre", prenom="Personne", email="autre@example.org", mot_de_passe="motdepasse123")


def connecter(client, compte):
    return client.post("/connexion", data={"email": compte["email"], "mot_de_passe": compte["mot_de_passe"]})


@pytest.fixture
def utilisateur(app):
    return Utilisateur.creer_compte(**COMPTE)


@pytest.mark.parametrize("url", ["/questionnaire", "/historique", "/resultats/1"])
def test_pages_reservees_aux_connectes(client, url):
    reponse = client.get(url)
    assert reponse.status_code == 302
    assert "/connexion" in reponse.headers["Location"]


def test_questionnaire_affiche_les_cinq_questions(client, utilisateur):
    connecter(client, COMPTE)
    html = client.get("/questionnaire").get_data(as_text=True)
    assert html.count('type="radio"') == 30  # 5 questions × 6 réponses possibles
    assert "deux dernières semaines" in html


def test_repondre_puis_voir_les_resultats(client, utilisateur):
    connecter(client, COMPTE)
    reponse = client.post("/questionnaire", data={"q1": "3", "q2": "1", "q3": "4", "q4": "0", "q5": "2"}, follow_redirects=True)
    html = reponse.get_data(as_text=True)
    assert reponse.status_code == 200
    assert ">40<" in html
    assert "bonne humeur" in html


def test_questionnaire_incomplet_refuse(client, utilisateur):
    connecter(client, COMPTE)
    reponse = client.post("/questionnaire", data={"q1": "3", "q2": "1"})
    assert reponse.status_code == 400
    assert "cinq questions" in reponse.get_data(as_text=True)


def test_resultats_d_un_autre_utilisateur_introuvables(client, utilisateur, app):
    autre = Utilisateur.creer_compte(**AUTRE)
    evaluation = autre.repondre_questionnaire([5, 5, 5, 5, 5])
    connecter(client, COMPTE)
    assert client.get(f"/resultats/{evaluation.id}").status_code == 404


def test_historique_liste_les_evaluations(client, utilisateur):
    connecter(client, COMPTE)
    assert "pas encore répondu" in client.get("/historique").get_data(as_text=True)
    client.post("/questionnaire", data={"q1": "5", "q2": "5", "q3": "5", "q4": "5", "q5": "5"})
    client.post("/questionnaire", data={"q1": "0", "q2": "0", "q3": "0", "q4": "0", "q5": "0"})
    html = client.get("/historique").get_data(as_text=True)
    assert "<strong>100</strong>" in html and "<strong>0</strong>" in html
    assert html.count("Voir le détail") == 2


def test_historique_trace_la_courbe_d_evolution(client, utilisateur):
    connecter(client, COMPTE)
    client.post("/questionnaire", data={"q1": "2", "q2": "2", "q3": "2", "q4": "2", "q5": "2"})
    html = client.get("/historique").get_data(as_text=True)
    assert "courbe de votre évolution apparaîtra" in html and "<svg class=\"courbe\"" not in html
    client.post("/questionnaire", data={"q1": "4", "q2": "4", "q3": "4", "q4": "4", "q5": "4"})
    html = client.get("/historique").get_data(as_text=True)
    assert "<svg class=\"courbe\"" in html and "seuil OMS" in html
    assert "▲ +40" in html
