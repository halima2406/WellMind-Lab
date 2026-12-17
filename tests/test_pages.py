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
    assert "<svg class=\"courbe\"" in html and "seuil de l'OMS" in html
    assert "▲ +40" in html


def test_le_rythme_conseille_est_affiche(client, utilisateur):
    connecter(client, COMPTE)
    html = client.get("/").get_data(as_text=True)
    assert "première évaluation" in html and "Ma dernière évaluation" not in html
    client.post("/questionnaire", data={"q1": "3", "q2": "3", "q3": "3", "q4": "3", "q5": "3"})
    html = client.get("/").get_data(as_text=True)
    assert "Prochain point : <strong>" in html
    assert "Ma dernière évaluation" in html and "première évaluation" not in html
    assert "dans mon agenda" in client.get("/historique").get_data(as_text=True)


def test_les_lignes_d_ecoute_sont_proposees_si_le_score_est_faible(client, utilisateur):
    connecter(client, COMPTE)
    url = client.post("/questionnaire", data={"q1": "1", "q2": "1", "q3": "1", "q4": "1", "q5": "1"}).headers["Location"]
    html = client.get(url).get_data(as_text=True)
    assert "Besoin d'en parler" in html and "3114" in html and "Service de santé étudiante" in html
    url = client.post("/questionnaire", data={"q1": "4", "q2": "4", "q3": "4", "q4": "4", "q5": "4"}).headers["Location"]
    assert "3114" not in client.get(url).get_data(as_text=True)


def test_la_page_ressources_est_publique(client):
    html = client.get("/ressources").get_data(as_text=True)
    assert "3114" in html and "0 800 235 236" in html and "pas un diagnostic" in html


def test_le_bilan_du_plan_termine_sur_l_accueil(client, utilisateur, app):
    from datetime import datetime, timedelta
    from app.extensions import db
    from app.models import Evaluation
    from app.services import ServiceLLM
    connecter(client, COMPTE)
    assert "Plan terminé" not in client.get("/").get_data(as_text=True)
    evaluation = utilisateur.repondre_questionnaire([3, 3, 3, 3, 3])
    evaluation.generer_plan(ServiceLLM.depuis_config(app.config))
    evaluation.plan.cocher_jour(1); evaluation.plan.cocher_jour(2)
    evaluation.date = datetime.utcnow() - timedelta(days=8)
    db.session.commit()
    html = client.get("/").get_data(as_text=True)
    assert "Plan terminé" in html and "2 / 7" in html


def test_historique_pagine_les_evaluations_par_six(client, utilisateur):
    """La courbe garde toutes les évaluations ; la liste est découpée en pages de six, une page hors limites
    est ramenée à la dernière, une page invalide à la première."""
    connecter(client, COMPTE)
    for _ in range(8):
        client.post("/questionnaire", data={"q1": "3", "q2": "3", "q3": "3", "q4": "3", "q5": "3"})
    html = client.get("/historique").get_data(as_text=True)
    assert html.count("Voir le détail") == 6 and html.count('class="point"') == 8
    assert "8 évaluations" in html and "1 à 6 affichées" in html and 'aria-current="page">1<' in html
    assert 'rel="next"' in html and 'rel="prev"' not in html
    html = client.get("/historique?page=2").get_data(as_text=True)
    assert html.count("Voir le détail") == 2 and 'rel="prev"' in html and 'rel="next"' not in html
    assert client.get("/historique?page=99").get_data(as_text=True).count("Voir le détail") == 2
    assert client.get("/historique?page=zéro").get_data(as_text=True).count("Voir le détail") == 6


@pytest.mark.parametrize("url", ["/inscription", "/connexion"])
def test_le_mot_de_passe_peut_etre_affiche_pendant_la_saisie(client, url):
    """Un bouton œil accompagne chaque champ mot de passe ; le champ reste masqué par défaut."""
    html = client.get(url).get_data(as_text=True)
    assert 'id="mot_de_passe" name="mot_de_passe" type="password"' in html
    assert 'class="oeil" aria-label="Afficher le mot de passe"' in html and 'data-pour="mot_de_passe"' in html
