"""Sessions : cookie protégé, session liée au navigateur, pages jamais mises en cache, déconnexion totale."""
from datetime import timedelta

from app.models import Utilisateur

DONNEES = dict(nom="Camara", prenom="Halima", email="halima@example.org", mot_de_passe="motdepasse123")
NAVIGATEUR_A = {"HTTP_USER_AGENT": "Navigateur A"}
NAVIGATEUR_B = {"HTTP_USER_AGENT": "Navigateur B"}


def creer():
    return Utilisateur.creer_compte(**DONNEES)


def requete(app, client, url, environ, methode="get", **options):
    """Une requête dans un contexte neuf, comme chaque requête d'un vrai navigateur (sans cela, le client de
    test réutilise le contexte de la fixture et Flask-Login y garde l'utilisateur chargé en cache)."""
    with app.app_context():
        return getattr(client, methode)(url, environ_base=environ, **options)


def connecter(client, app, environ=NAVIGATEUR_A):
    return requete(app, client, "/connexion", environ, "post",
                   data={"email": DONNEES["email"], "mot_de_passe": DONNEES["mot_de_passe"]})


def test_le_cookie_de_session_est_protege(client, app):
    creer()
    reponse = connecter(client, app)
    cookie = reponse.headers.get("Set-Cookie", "")
    assert "session=" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert "Expires=" in cookie  # session à durée limitée, pas un cookie éternel
    assert app.config["PERMANENT_SESSION_LIFETIME"] == timedelta(minutes=30)
    assert app.config["SESSION_COOKIE_SECURE"] is False  # en local, sans HTTPS ; WELLMIND_HTTPS=1 l'active


def test_aucune_page_n_est_mise_en_cache_par_le_navigateur(client, app):
    creer()
    connecter(client, app)
    for url in ("/", "/questionnaire", "/historique", "/connexion"):
        reponse = requete(app, client, url, NAVIGATEUR_A)
        assert "no-store" in reponse.headers["Cache-Control"], url
        assert reponse.headers["Pragma"] == "no-cache"


def test_la_session_est_liee_au_navigateur_qui_l_a_ouverte(client, app):
    creer()
    connecter(client, app)
    assert requete(app, client, "/historique", NAVIGATEUR_A).status_code == 200
    # Le même cookie présenté par un autre navigateur (autre User-Agent) est refusé : la session est fermée.
    ailleurs = requete(app, client, "/historique", NAVIGATEUR_B)
    assert ailleurs.status_code == 302 and "/connexion" in ailleurs.headers["Location"]
    # La session renvoyée à cet autre navigateur ne contient plus d'utilisateur : il reste déconnecté.
    assert requete(app, client, "/historique", NAVIGATEUR_B).status_code == 302


def test_apres_deconnexion_le_bouton_retour_ne_montre_plus_rien(client, app):
    creer()
    connecter(client, app)
    assert requete(app, client, "/historique", NAVIGATEUR_A).status_code == 200
    requete(app, client, "/deconnexion", NAVIGATEUR_A, "post")
    retour = requete(app, client, "/historique", NAVIGATEUR_A)
    assert retour.status_code == 302 and "/connexion" in retour.headers["Location"]
    retour = requete(app, client, "/questionnaire", NAVIGATEUR_A)
    assert retour.status_code == 302 and "/connexion" in retour.headers["Location"]


def test_une_nouvelle_connexion_repart_d_une_session_vierge(client, app):
    creer()
    with client.session_transaction() as s:
        s["reactivation_pour"] = 42
        s["residu"] = "ancienne session"
    connecter(client, app)
    with client.session_transaction() as s:
        assert "residu" not in s and "reactivation_pour" not in s
        assert s["_user_id"] is not None
