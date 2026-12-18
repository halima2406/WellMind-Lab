"""Sessions : cookie protégé et limité dans le temps, pages connectées jamais en cache, déconnexion totale,
retour vers la page demandée seulement si c'est une page (jamais une action), protection CSRF."""
import re
from datetime import timedelta

import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Utilisateur

DONNEES = dict(nom="Camara", prenom="Halima", email="halima@example.org", mot_de_passe="motdepasse123")


def creer():
    return Utilisateur.creer_compte(**DONNEES)


def connecter(client, url="/connexion"):
    return client.post(url, data={"email": DONNEES["email"], "mot_de_passe": DONNEES["mot_de_passe"]})


def test_le_cookie_de_session_est_protege_et_limite_dans_le_temps(client, app):
    creer()
    cookie = connecter(client).headers.get("Set-Cookie", "")
    assert "session=" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert "Expires=" in cookie  # session à durée limitée, pas un cookie éternel
    assert app.config["PERMANENT_SESSION_LIFETIME"] == timedelta(minutes=30)


def test_les_pages_vues_connecte_ne_sont_pas_mises_en_cache(client):
    assert "Cache-Control" not in client.get("/").headers  # page publique : rien de particulier
    creer()
    connecter(client)
    for url in ("/", "/questionnaire", "/historique"):
        assert client.get(url).headers["Cache-Control"] == "no-store", url


def test_apres_deconnexion_le_bouton_retour_ne_montre_plus_rien(client):
    creer()
    connecter(client)
    assert client.get("/historique").status_code == 200
    client.post("/deconnexion")
    for url in ("/historique", "/questionnaire"):
        retour = client.get(url)
        assert retour.status_code == 302 and "/connexion" in retour.headers["Location"], url


def test_une_nouvelle_connexion_repart_d_une_session_vierge(client):
    creer()
    with client.session_transaction() as s:
        s["reactivation_pour"] = 42
        s["residu"] = "ancienne session"
    connecter(client)
    with client.session_transaction() as s:
        assert "residu" not in s and "reactivation_pour" not in s
        assert s["_user_id"] is not None


def test_retour_vers_la_page_demandee_mais_jamais_vers_une_action(client):
    creer()
    # Une page : l'adresse est reprise, et la connexion y ramène.
    reponse = client.get("/historique")
    assert reponse.status_code == 302 and reponse.headers["Location"] == "/connexion?next=/historique"
    assert connecter(client, "/connexion?next=/historique").headers["Location"] == "/historique"
    client.post("/deconnexion")
    # Une action (POST) faite une fois la session expirée n'est pas rejouée : on revient simplement à la connexion.
    reponse = client.post("/admin/comptes/1/desactiver")
    assert reponse.status_code == 302 and reponse.headers["Location"] == "/connexion"


def test_next_ne_renvoie_jamais_vers_un_autre_site(client):
    creer()
    assert connecter(client, "/connexion?next=//exemple.org/piege").headers["Location"] == "/"
    assert connecter(client, "/connexion?next=https://exemple.org").headers["Location"] == "/"


# --- Protection CSRF (testée avec CSRF_ACTIVE = True) ---


class CsrfConfig(TestConfig):
    CSRF_ACTIVE = True


@pytest.fixture
def app_csrf():
    application = create_app(CsrfConfig)
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client_csrf(app_csrf):
    return app_csrf.test_client()


def _jeton(client, url="/connexion"):
    """Extrait le jeton CSRF d'une page contenant un formulaire."""
    html = client.get(url).get_data(as_text=True)
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    return match.group(1) if match else ""


def test_post_sans_jeton_csrf_refuse(client_csrf, app_csrf):
    with app_csrf.app_context():
        Utilisateur.creer_compte(**DONNEES)
    reponse = client_csrf.post("/connexion", data={"email": DONNEES["email"], "mot_de_passe": DONNEES["mot_de_passe"]})
    assert reponse.status_code == 403


def test_post_avec_jeton_csrf_accepte(client_csrf, app_csrf):
    with app_csrf.app_context():
        Utilisateur.creer_compte(**DONNEES)
    jeton = _jeton(client_csrf)
    reponse = client_csrf.post("/connexion", data={"email": DONNEES["email"], "mot_de_passe": DONNEES["mot_de_passe"], "csrf_token": jeton})
    assert reponse.status_code in (200, 302)


def test_jeton_csrf_en_en_tete_accepte(client_csrf, app_csrf):
    with app_csrf.app_context():
        Utilisateur.creer_compte(**DONNEES)
    jeton = _jeton(client_csrf)
    reponse = client_csrf.post("/connexion", data={"email": DONNEES["email"], "mot_de_passe": DONNEES["mot_de_passe"]},
                               headers={"X-CSRF-Token": jeton})
    assert reponse.status_code in (200, 302)


def test_jeton_csrf_invalide_refuse(client_csrf, app_csrf):
    with app_csrf.app_context():
        Utilisateur.creer_compte(**DONNEES)
    _jeton(client_csrf)  # crée la session
    reponse = client_csrf.post("/connexion", data={"email": DONNEES["email"], "mot_de_passe": DONNEES["mot_de_passe"], "csrf_token": "mauvais-jeton"})
    assert reponse.status_code == 403
