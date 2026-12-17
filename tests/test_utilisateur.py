"""Tests de la classe Utilisateur et de l'authentification (sécurité du sujet)."""
import pytest

from app.extensions import db
from app.models import Administrateur, Compte, Utilisateur

DONNEES = dict(nom="Camara", prenom="Halima", email="halima@example.org", mot_de_passe="motdepasse123")


def creer(**modifs):
    return Utilisateur.creer_compte(**{**DONNEES, **modifs})


# ------------------------------------------------------------- création et hachage
def test_creer_compte_enregistre_un_utilisateur(app):
    utilisateur = creer()
    assert utilisateur.id is not None
    assert Utilisateur.query.count() == 1
    assert utilisateur.actif is True


def test_le_mot_de_passe_est_hache_et_jamais_stocke_en_clair(app):
    utilisateur = creer()
    assert utilisateur.mot_de_passe_hash != DONNEES["mot_de_passe"]
    assert DONNEES["mot_de_passe"] not in utilisateur.mot_de_passe_hash
    assert utilisateur.verifier_mot_de_passe("motdepasse123") is True
    assert utilisateur.verifier_mot_de_passe("mauvais") is False


def test_email_normalise_en_minuscules(app):
    utilisateur = creer(email="  Halima@Example.org ")
    assert utilisateur.email == "halima@example.org"


# ------------------------------------------------------------ validation des saisies
@pytest.mark.parametrize(
    "modifs, message",
    [
        (dict(nom=""), "nom et le prénom"),
        (dict(prenom="   "), "nom et le prénom"),
        (dict(email="pas-un-email"), "e-mail"),
        (dict(mot_de_passe="court"), "8 caractères"),
    ],
)
def test_saisies_invalides_refusees(app, modifs, message):
    with pytest.raises(ValueError, match=message):
        creer(**modifs)
    assert Utilisateur.query.count() == 0


def test_email_deja_utilise_refuse(app):
    creer()
    with pytest.raises(ValueError, match="existe déjà"):
        creer(nom="Autre")


# ---------------------------------------------------------------------- rôles
def test_utilisateur_n_est_pas_administrateur(app):
    assert not isinstance(creer(), Administrateur)


def test_utilisateur_et_administrateur_sont_deux_comptes(app):
    """Les deux classes héritent de Compte (même table, colonne type) ; un administrateur n'est pas un utilisateur."""
    admin = Administrateur.creer_compte(nom="Admin", prenom="Root", email="admin@example.org", mot_de_passe="administration")
    utilisateur = creer()
    assert isinstance(admin, Compte) and isinstance(utilisateur, Compte)
    assert not isinstance(admin, Utilisateur)
    assert isinstance(admin, Administrateur) and not isinstance(utilisateur, Administrateur)
    assert db.session.get(Compte, admin.id).type == "administrateur"
    assert db.session.get(Compte, utilisateur.id).type == "utilisateur"


# -------------------------------------------------------------------- session
def test_se_connecter_refuse_un_compte_desactive(app):
    utilisateur = creer()
    utilisateur.actif = False
    db.session.commit()
    with app.test_request_context():
        assert utilisateur.se_connecter("motdepasse123") is False


def test_se_connecter_refuse_un_mauvais_mot_de_passe(app):
    utilisateur = creer()
    with app.test_request_context():
        assert utilisateur.se_connecter("faux") is False


# ---------------------------------------------------------------------- pages
def test_inscription_cree_le_compte_et_connecte(client):
    reponse = client.post("/inscription", data=DONNEES, follow_redirects=True)
    assert reponse.status_code == 200
    assert "Votre compte est créé" in reponse.get_data(as_text=True)
    assert Utilisateur.query.filter_by(email=DONNEES["email"]).first() is not None


def test_inscription_invalide_affiche_l_erreur(client):
    reponse = client.post("/inscription", data={**DONNEES, "mot_de_passe": "123"})
    assert reponse.status_code == 400
    assert "8 caractères" in reponse.get_data(as_text=True)
    assert Utilisateur.query.count() == 0


def test_connexion_et_deconnexion(client, app):
    creer()
    reponse = client.post("/connexion", data={"email": DONNEES["email"], "mot_de_passe": DONNEES["mot_de_passe"]}, follow_redirects=True)
    html = reponse.get_data(as_text=True)
    assert "Connexion réussie" in html
    assert "Se déconnecter" in html
    reponse = client.post("/deconnexion", follow_redirects=True)
    html = reponse.get_data(as_text=True)
    assert "Vous êtes déconnecté" in html
    assert "Se déconnecter" not in html


def test_connexion_refusee_sans_reveler_si_l_adresse_existe(client, app):
    creer()
    inconnu = client.post("/connexion", data={"email": "inconnu@example.org", "mot_de_passe": "motdepasse123"})
    mauvais = client.post("/connexion", data={"email": DONNEES["email"], "mot_de_passe": "faux"})
    assert inconnu.status_code == mauvais.status_code == 401
    assert "incorrect" in inconnu.get_data(as_text=True)
    assert inconnu.get_data(as_text=True).count("incorrect") == mauvais.get_data(as_text=True).count("incorrect")


def test_connexion_signale_un_compte_desactive_au_titulaire(client, app):
    utilisateur = creer()
    utilisateur.actif = False
    from app.extensions import db
    db.session.commit()
    bon = client.post("/connexion", data={"email": DONNEES["email"], "mot_de_passe": DONNEES["mot_de_passe"]})
    html = bon.get_data(as_text=True)
    assert bon.status_code == 403 and "désactivé par un administrateur" in html and "Demander la réactivation" in html
    # Avec un mauvais mot de passe, rien n'est révélé : message générique.
    faux = client.post("/connexion", data={"email": DONNEES["email"], "mot_de_passe": "faux"})
    assert faux.status_code == 401 and "désactivé" not in faux.get_data(as_text=True)


def test_demander_reactivation_date_la_demande_et_refuse_un_compte_actif(app):
    utilisateur = creer()
    with pytest.raises(ValueError, match="actif"):
        utilisateur.demander_reactivation()
    utilisateur.actif = False
    assert utilisateur.demander_reactivation() is not None
    assert utilisateur.demande_reactivation is not None


def test_demande_de_reactivation_depuis_la_page_de_connexion(client, app):
    from app.extensions import db
    utilisateur = creer()
    utilisateur.actif = False
    db.session.commit()
    # Sans avoir prouvé son identité juste avant, la demande est ignorée.
    assert client.post("/connexion/demander-reactivation").status_code == 302
    assert utilisateur.demande_reactivation is None
    client.post("/connexion", data={"email": DONNEES["email"], "mot_de_passe": DONNEES["mot_de_passe"]})
    reponse = client.post("/connexion/demander-reactivation")
    html = reponse.get_data(as_text=True)
    assert reponse.status_code == 403 and "Demande de réactivation envoyée" in html
    assert db.session.get(Utilisateur, utilisateur.id).demande_reactivation is not None


def test_deconnexion_exige_d_etre_connecte(client):
    reponse = client.post("/deconnexion")
    assert reponse.status_code == 302
    assert "/connexion" in reponse.headers["Location"]
