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
    for membre in ("repondre_questionnaire", "consulter_resultat", "consulter_historique", "evaluations",
                   "demander_reactivation", "demande_reactivation"):
        assert not hasattr(admin, membre), membre
    assert admin.verifier_mot_de_passe(ADMIN["mot_de_passe"])  # mais il a tout ce qu'a un Compte


def test_un_administrateur_desactive_ne_peut_pas_demander_sa_reactivation(client, app):
    """La demande de réactivation est un cas d'utilisation de l'Utilisateur ; un administrateur désactivé est prévenu
    mais renvoyé vers un autre administrateur."""
    Administrateur.creer_compte(nom="Root", prenom="Admin", email=ADMIN["email"], mot_de_passe=ADMIN["mot_de_passe"])
    chef = Administrateur.creer_compte(nom="Chef", prenom="Super", email="chef@example.org", mot_de_passe="administration")
    chef.desactiver_compte(Administrateur.query.filter_by(email=ADMIN["email"]).one())
    reponse = client.post("/connexion", data=ADMIN)
    html = reponse.get_data(as_text=True)
    assert reponse.status_code == 403 and "désactivé par un administrateur" in html
    assert "Demander la réactivation" not in html and "un autre administrateur" in html
    assert client.post("/connexion/demander-reactivation").status_code == 302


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


def test_le_pied_de_page_n_oriente_pas_l_administrateur_vers_les_lignes_d_ecoute(client, app):
    """Les lignes d'écoute s'adressent aux personnes qui suivent leur bien-être ; l'administrateur gère des comptes.
    Le rappel « à des fins éducatives » reste pour tout le monde."""
    assert "Besoin d'en parler" in client.get("/").get_data(as_text=True)  # visiteur
    connecter_admin(client)
    html = client.get("/admin/comptes").get_data(as_text=True)
    assert "Besoin d'en parler" not in html and "parlez-en à un professionnel" not in html
    assert "à des fins éducatives" in html
