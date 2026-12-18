"""Sessions : cookie protégé et limité dans le temps, pages connectées jamais en cache, déconnexion totale,
retour vers la page demandée seulement si c'est une page (jamais une action)."""
from datetime import timedelta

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
