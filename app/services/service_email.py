"""Classe ServiceEmail («ajout») : envoi du code de vérification par e-mail (SMTP).

Sans serveur configuré (installation locale, tests), rien n'est envoyé : le code est écrit dans le journal de
l'application et la page l'affiche, pour que l'inscription reste possible sans boîte mail.
"""
import smtplib
from email.message import EmailMessage

from flask import current_app


class ServiceEmail:
    """Parle au serveur d'envoi d'e-mails. L'identifiant SMTP est l'adresse expéditrice, la clé son mot de passe."""

    SUJET = "WellMind-Lab : votre code de vérification"

    def __init__(self, hote=None, port=587, expediteur=None, cle=None, utilisateur=None):
        self.hote = hote
        self.port = port
        self.expediteur = expediteur
        self.cle = cle
        self.utilisateur = utilisateur or expediteur

    @classmethod
    def depuis_config(cls, config):
        """Construit le service à partir de la configuration Flask (MAIL_HOTE, MAIL_PORT, MAIL_EXPEDITEUR, MAIL_CLE,
        MAIL_UTILISATEUR). MAIL_UTILISATEUR est le login SMTP (si différent de l'expéditeur, ex. Brevo)."""
        return cls(hote=config.get("MAIL_HOTE"), port=config.get("MAIL_PORT", 587),
                   expediteur=config.get("MAIL_EXPEDITEUR"), cle=config.get("MAIL_CLE"),
                   utilisateur=config.get("MAIL_UTILISATEUR"))

    def est_configure(self):
        """Vrai si un serveur et une adresse expéditrice sont renseignés."""
        return bool(self.hote and self.expediteur)

    def envoyer_code(self, email, code):
        """Envoie le code à l'adresse. Renvoie vrai si un e-mail est parti, faux si le code n'a été que journalisé."""
        if not self.est_configure():
            current_app.logger.warning("Aucun serveur e-mail configuré : code de vérification pour %s = %s", email, code)
            return False
        message = EmailMessage()
        message["Subject"] = self.SUJET
        message["From"] = self.expediteur
        message["To"] = email
        message.set_content(
            f"Bonjour,\n\nVotre code de vérification WellMind-Lab est : {code}\n\n"
            "Il est valable dix minutes. Si vous n'êtes pas à l'origine de cette inscription, ignorez ce message.\n"
        )
        try:
            if self.port == 465:
                smtp = smtplib.SMTP_SSL(self.hote, self.port, timeout=10)
            else:
                smtp = smtplib.SMTP(self.hote, self.port, timeout=10)
                smtp.starttls()
            with smtp:
                if self.cle:
                    smtp.login(self.utilisateur, self.cle)
                smtp.send_message(message)
            return True
        except Exception as e:
            current_app.logger.error("Échec d'envoi du code à %s : %s", email, e)
            return False
