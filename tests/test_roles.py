"""Séparation des rôles : un administrateur gère les comptes et n'a pas accès aux pages de bien-être."""
import pytest

from app.models import Administrateur, Utilisateur

ADMIN = {"email": "admin@example.org", "mot_de_passe": "administration"}


def connecter_admin(client):
    Administrateur.creer_compte(nom="Root", prenom="Admin", email=ADMIN["email"], mot_de_passe=ADMIN["mot_de_passe"])
    client.post("/connexion", data=ADMIN)


def test_un_administrateur_n_a_aucune_methode_de_bien_etre(app):
    """Administrateur et Utilisateur héritent de Compte, pas l'un de l'autre : l'administrateur n'a ni questionnaire,
    ni résultats, ni historique, et il n'est pas un Utilisateur."""
    admin = Administrateur.creer_compte(nom="Root", prenom="Admin", email=ADMIN["email"], mot_de_passe=ADMIN["mot_de_passe"])
    assert not isinstance(admin, Utilisateur)
    for methode in ("repondre_questionnaire", "consulter_resultat", "consulter_historique", "evaluations"):
        assert not hasattr(admin, methode), methode
    assert admin.est_administrateur() and admin.verifier_mot_de_passe(ADMIN["mot_de_passe"])  # mais il a tout ce qu'a un Compte


@pytest.mark.parametrize("url", ["/questionnaire", "/historique", "/resultats/1", "/historique/rappel.ics"])
def test_les_pages_de_bien_etre_sont_fermees_a_l_administrateur(client, app, url):
    connecter_admin(client)
    assert client.get(url).status_code == 403
    assert client.post("/questionnaire", data={"q1": "3", "q2": "3", "q3": "3", "q4": "3", "q5": "3"}).status_code == 403


def test_le_menu_et_l_accueil_de_l_administrateur(client, app):
    connecter_admin(client)
    html = client.get("/").get_data(as_text=True)
    assert "Espace administrateur" in html and "Gérer les comptes" in html
    assert 'href="/questionnaire"' not in html and 'href="/historique"' not in html


def test_le_menu_de_l_utilisateur_ne_montre_pas_l_administration(client, app):
    Utilisateur.creer_compte(nom="Dupont", prenom="Marie", email="marie@example.org", mot_de_passe="Exemple2026!")
    client.post("/connexion", data={"email": "marie@example.org", "mot_de_passe": "Exemple2026!"})
    html = client.get("/").get_data(as_text=True)
    assert 'href="/questionnaire"' in html and "Administration" not in html
