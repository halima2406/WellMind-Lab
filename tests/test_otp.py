"""Vérification de l'adresse e-mail par code OTP à l'inscription («ajout») : génération et contrôle du code,
parcours d'inscription, connexion refusée tant que l'adresse n'est pas vérifiée, service e-mail."""
import re
from datetime import timedelta

from app.extensions import db
from app.models import Administrateur, CodeOTP, Utilisateur
from app.services import ServiceEmail
from app.services.service_email import smtplib


class ServiceMuet(ServiceEmail):
    """Service qui n'envoie rien et garde ce qu'on lui a demandé d'envoyer."""

    def __init__(self):
        super().__init__()
        self.envois = []

    def envoyer_code(self, email, code):
        self.envois.append((email, code))
        return True


def inscrire(client, email="lea@example.org"):
    return client.post("/inscription", data={"prenom": "Léa", "nom": "Martin", "email": email,
                                             "mot_de_passe": "MotDePasse!2026"})


# ------------------------------------------------------------------ CodeOTP
def test_le_code_a_six_chiffres_et_n_est_stocke_que_hache(app):
    utilisateur = Utilisateur.creer_compte(nom="M", prenom="L", email="l@example.org", mot_de_passe="MotDePasse!2026")
    code = CodeOTP.generer(utilisateur)
    assert len(code.code) == 6 and code.code.isdigit()
    assert code.code not in code.code_hache and code.code_hache.startswith("pbkdf2:")
    assert utilisateur.code_otp is code and code.tentatives == 0 and not code.est_expire()


def test_le_bon_code_est_accepte_le_mauvais_compte_un_essai(app):
    utilisateur = Utilisateur.creer_compte(nom="M", prenom="L", email="l@example.org", mot_de_passe="MotDePasse!2026")
    code = CodeOTP.generer(utilisateur)
    assert code.verifier("000000" if code.code != "000000" else "111111") is False
    assert code.tentatives == 1
    assert code.verifier(code.code) is True


def test_trois_essais_faux_ou_dix_minutes_invalident_le_code(app):
    utilisateur = Utilisateur.creer_compte(nom="M", prenom="L", email="l@example.org", mot_de_passe="MotDePasse!2026")
    code = CodeOTP.generer(utilisateur)
    for _ in range(CodeOTP.NB_ESSAIS_MAX):
        code.verifier("999999" if code.code != "999999" else "000000")
    assert code.est_expire() and code.verifier(code.code) is False  # même le bon code est refusé
    code = CodeOTP.generer(utilisateur)  # un nouveau code remplace l'ancien
    assert CodeOTP.query.count() == 1
    code.expire_le -= timedelta(minutes=CodeOTP.VALIDITE_MINUTES + 1)
    assert code.est_expire() and code.verifier(code.code) is False


# ------------------------------------------------------------------ Utilisateur
def test_demander_puis_confirmer_le_code_verifie_l_adresse(app):
    utilisateur = Utilisateur.creer_compte(nom="M", prenom="L", email="l@example.org", mot_de_passe="MotDePasse!2026")
    service = ServiceMuet()
    code = utilisateur.demander_code_otp(service)
    assert utilisateur.email_verifie is False and code.envoye is True
    assert service.envois == [("l@example.org", code.code)]
    assert utilisateur.confirmer_email("mauvais") is False and utilisateur.email_verifie is False
    assert utilisateur.confirmer_email(code.code) is True
    assert utilisateur.email_verifie is True and utilisateur.code_otp is None and CodeOTP.query.count() == 0


def test_un_compte_non_verifie_ne_peut_pas_ouvrir_de_session(app):
    utilisateur = Utilisateur.creer_compte(nom="M", prenom="L", email="l@example.org", mot_de_passe="MotDePasse!2026")
    utilisateur.demander_code_otp(ServiceMuet())
    with app.test_request_context():
        assert utilisateur.se_connecter("MotDePasse!2026") is False
    assert utilisateur.is_active is False
    utilisateur.email_verifie = True
    assert utilisateur.is_active is True


def test_les_comptes_crees_par_l_administration_sont_verifies_d_office(app):
    admin = Administrateur.creer_compte(nom="A", prenom="D", email="a@example.org", mot_de_passe="MotDePasse!2026")
    assert admin.email_verifie is True and admin.is_active is True


# ------------------------------------------------------------------ parcours web
def test_l_inscription_mene_a_la_saisie_du_code_puis_a_la_connexion(client, app):
    reponse = inscrire(client)
    assert reponse.status_code == 302 and reponse.headers["Location"].endswith("/inscription/verifier")
    utilisateur = Utilisateur.query.filter_by(email="lea@example.org").one()
    assert utilisateur.email_verifie is False and utilisateur.code_otp is not None
    page = client.get("/inscription/verifier")
    assert page.status_code == 200
    texte = page.get_data(as_text=True)
    assert "lea@example.org" in texte and "Mode local sans serveur e-mail" in texte  # pas de SMTP dans les tests
    # le code affiché en mode local est celui qu'il faut saisir : on le lit dans la page
    affiche = re.search(r'class="code-local">(\d{6})<', texte).group(1)
    reponse = client.post("/inscription/verifier", data={"code": "000000" if affiche != "000000" else "111111"})
    assert reponse.status_code == 400 and "Code incorrect" in reponse.get_data(as_text=True)
    reponse = client.post("/inscription/verifier", data={"code": affiche})
    assert reponse.status_code == 302 and reponse.headers["Location"].endswith("/connexion")
    db.session.refresh(utilisateur)
    assert utilisateur.email_verifie is True and utilisateur.code_otp is None
    reponse = client.post("/connexion", data={"email": "lea@example.org", "mot_de_passe": "MotDePasse!2026"})
    assert reponse.status_code == 302 and reponse.headers["Location"] == "/"


def test_sans_code_en_attente_la_page_de_verification_renvoie_a_l_inscription(client):
    assert client.get("/inscription/verifier").headers["Location"].endswith("/inscription")
    assert client.post("/inscription/renvoyer").headers["Location"].endswith("/inscription")


def test_renvoyer_remplace_le_code(client):
    inscrire(client)
    utilisateur = Utilisateur.query.filter_by(email="lea@example.org").one()
    premier = utilisateur.code_otp.code_hache
    reponse = client.post("/inscription/renvoyer")
    assert reponse.status_code == 302 and reponse.headers["Location"].endswith("/inscription/verifier")
    db.session.refresh(utilisateur)
    assert utilisateur.code_otp.code_hache != premier and CodeOTP.query.count() == 1


def test_un_code_epuise_demande_un_nouveau_code(client):
    inscrire(client)
    for _ in range(CodeOTP.NB_ESSAIS_MAX):
        client.post("/inscription/verifier", data={"code": "abcdef"})
    reponse = client.post("/inscription/verifier", data={"code": "abcdef"})
    assert reponse.status_code == 400 and "plus valable" in reponse.get_data(as_text=True)


def test_la_connexion_d_un_compte_non_verifie_renvoie_un_code(client):
    inscrire(client)
    utilisateur = Utilisateur.query.filter_by(email="lea@example.org").one()
    premier = utilisateur.code_otp.code_hache
    with client.session_transaction() as session:
        session.clear()  # comme sur un autre navigateur, plus tard
    reponse = client.post("/connexion", data={"email": "lea@example.org", "mot_de_passe": "MotDePasse!2026"})
    assert reponse.status_code == 302 and reponse.headers["Location"].endswith("/inscription/verifier")
    db.session.refresh(utilisateur)
    assert utilisateur.code_otp.code_hache != premier
    # mauvais mot de passe : refus ordinaire, sans révéler l'état du compte
    reponse = client.post("/connexion", data={"email": "lea@example.org", "mot_de_passe": "faux-mot-de-passe"})
    assert reponse.status_code == 401


# ------------------------------------------------------------------ ServiceEmail
def test_sans_serveur_le_code_est_journalise_et_non_envoye(app, caplog):
    service = ServiceEmail.depuis_config(app.config)
    assert service.est_configure() is False
    with caplog.at_level("WARNING"):
        assert service.envoyer_code("l@example.org", "123456") is False
    assert "123456" in caplog.text and "l@example.org" in caplog.text


def test_avec_un_serveur_un_e_mail_part_en_tls_authentifie(app, monkeypatch):
    journal = []

    class FauxSMTP:
        def __init__(self, hote, port, timeout=None):
            journal.append(("connexion", hote, port))

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            journal.append(("fermeture",))

        def starttls(self):
            journal.append(("starttls",))

        def login(self, utilisateur, cle):
            journal.append(("login", utilisateur, cle))

        def send_message(self, message):
            journal.append(("envoi", message["To"], message["From"], message["Subject"], message.get_content()))

    monkeypatch.setattr(smtplib, "SMTP", FauxSMTP)
    service = ServiceEmail(hote="smtp.exemple.org", port=587, expediteur="wellmind@exemple.org", cle="secret")
    assert service.est_configure() is True
    assert service.envoyer_code("l@example.org", "123456") is True
    assert journal[0] == ("connexion", "smtp.exemple.org", 587) and ("starttls",) in journal
    assert ("login", "wellmind@exemple.org", "secret") in journal
    envoi = next(e for e in journal if e[0] == "envoi")
    assert envoi[1] == "l@example.org" and envoi[2] == "wellmind@exemple.org" and "123456" in envoi[4]


def test_depuis_config_lit_les_variables_mail(app):
    app.config.update(MAIL_HOTE="smtp.exemple.org", MAIL_PORT=2525, MAIL_EXPEDITEUR="w@exemple.org", MAIL_CLE="k")
    service = ServiceEmail.depuis_config(app.config)
    assert (service.hote, service.port, service.expediteur, service.cle) == ("smtp.exemple.org", 2525, "w@exemple.org", "k")
    app.config.update(MAIL_HOTE=None)
