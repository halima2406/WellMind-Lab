"""Classe ServiceEmail («ajout») : envoi du code de vérification par e-mail.

Deux modes : API HTTP Brevo (prioritaire, fonctionne partout y compris Render Free)
ou SMTP classique (fallback local). Sans rien de configuré, le code est écrit dans
le journal de l'application et la page l'affiche.
"""
import smtplib
from email.message import EmailMessage

import requests
from flask import current_app


class ServiceEmail:
    """Envoie l'e-mail de vérification via l'API HTTP Brevo ou en SMTP."""

    SUJET = "WellMind-Lab : votre code de vérification"
    BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"

    def __init__(self, hote=None, port=587, expediteur=None, cle=None, utilisateur=None):
        self.hote = hote
        self.port = port
        self.expediteur = expediteur
        self.cle = cle
        self.utilisateur = utilisateur or expediteur

    @classmethod
    def depuis_config(cls, config):
        """Construit le service à partir de la configuration Flask."""
        return cls(hote=config.get("MAIL_HOTE"), port=config.get("MAIL_PORT", 587),
                   expediteur=config.get("MAIL_EXPEDITEUR"), cle=config.get("MAIL_CLE"),
                   utilisateur=config.get("MAIL_UTILISATEUR"))

    def est_configure(self):
        """Vrai si au minimum une clé et une adresse expéditrice sont renseignées."""
        return bool(self.cle and self.expediteur)

    def _corps(self, code):
        return (
            f"Bonjour,\n\nVotre code de vérification WellMind-Lab est : {code}\n\n"
            "Il est valable dix minutes. Si vous n'êtes pas à l'origine de cette inscription, ignorez ce message.\n"
        )

    def _envoyer_api(self, email, code):
        """Envoie via l'API HTTP Brevo (POST HTTPS, non bloqué par les hébergeurs)."""
        reponse = requests.post(
            self.BREVO_API_URL,
            headers={"api-key": self.cle, "Content-Type": "application/json", "Accept": "application/json"},
            json={
                "sender": {"email": self.expediteur},
                "to": [{"email": email}],
                "subject": self.SUJET,
                "textContent": self._corps(code),
            },
            timeout=10,
        )
        reponse.raise_for_status()

    def _envoyer_smtp(self, email, code):
        """Envoie en SMTP (fonctionne en local, peut être bloqué sur certains hébergeurs)."""
        message = EmailMessage()
        message["Subject"] = self.SUJET
        message["From"] = self.expediteur
        message["To"] = email
        message.set_content(self._corps(code))
        if self.port == 465:
            smtp = smtplib.SMTP_SSL(self.hote, self.port, timeout=10)
        else:
            smtp = smtplib.SMTP(self.hote, self.port, timeout=10)
            smtp.starttls()
        with smtp:
            if self.cle:
                smtp.login(self.utilisateur, self.cle)
            smtp.send_message(message)

    def envoyer_code(self, email, code):
        """Envoie le code à l'adresse. Renvoie vrai si un e-mail est parti, faux si le code n'a été que journalisé."""
        if not self.est_configure():
            current_app.logger.warning("Aucun serveur e-mail configuré : code de vérification pour %s = %s", email, code)
            return False
        try:
            self._envoyer_api(email, code)
            return True
        except Exception as e:
            current_app.logger.warning("API Brevo échouée (%s), tentative SMTP…", e)
        if self.hote:
            try:
                self._envoyer_smtp(email, code)
                return True
            except Exception as e:
                current_app.logger.error("Échec SMTP pour %s : %s", email, e)
        return False
