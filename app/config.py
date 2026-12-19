"""Configuration de l'application WellMind-Lab."""
import os
import re
from datetime import timedelta


def uri_base_de_donnees(uri):
    """Adapte l'URI de la base : les hébergeurs (Neon, Render) donnent « postgres:// » ou « postgresql:// »,
    SQLAlchemy a besoin de « postgresql+psycopg:// » pour utiliser le pilote psycopg 3."""
    return re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", uri)


class Config:
    """Configuration par défaut (développement)."""

    SECRET_KEY = os.environ.get("WELLMIND_SECRET_KEY", "cle-de-developpement-a-changer")
    SQLALCHEMY_DATABASE_URI = uri_base_de_donnees(os.environ.get("WELLMIND_DATABASE_URI", "sqlite:///wellmind.db"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Sessions : cookie signé, inaccessible au JavaScript, non envoyé depuis un autre site,
    # expiré après 30 minutes sans activité (chaque page visitée le prolonge).
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_COOKIE_SECURE = os.environ.get("WELLMIND_HTTPS", "0") == "1"  # en ligne (HTTPS) : cookie jamais envoyé en clair

    # Premier compte administrateur, créé au démarrage s'il n'existe pas encore (utile en ligne, sans terminal).
    ADMIN_EMAIL = os.environ.get("WELLMIND_ADMIN_EMAIL")
    ADMIN_MOT_DE_PASSE = os.environ.get("WELLMIND_ADMIN_MOT_DE_PASSE")
    ADMIN_NOM = os.environ.get("WELLMIND_ADMIN_NOM", "Administrateur")
    ADMIN_PRENOM = os.environ.get("WELLMIND_ADMIN_PRENOM", "WellMind")

    # Compte utilisateur de démonstration, créé au démarrage s'il n'existe pas encore.
    DEMO_EMAIL = os.environ.get("WELLMIND_DEMO_EMAIL")
    DEMO_MOT_DE_PASSE = os.environ.get("WELLMIND_DEMO_MOT_DE_PASSE")
    DEMO_NOM = os.environ.get("WELLMIND_DEMO_NOM", "Utilisateur")
    DEMO_PRENOM = os.environ.get("WELLMIND_DEMO_PRENOM", "Demo")

    # Modèle de langage : Ollama en local (par défaut) ou, en ligne, un hébergeur de modèles open source
    # (Groq au format OpenAI : LLM_API=openai, OLLAMA_URL=https://api.groq.com/openai/v1 ; ou Ollama Cloud) avec une clé.
    OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
    OLLAMA_MODELE = os.environ.get("OLLAMA_MODELE", "qwen3:4b")
    OLLAMA_CLE = os.environ.get("OLLAMA_CLE")  # clé API de l'hébergeur ; absente en local
    LLM_API = os.environ.get("LLM_API", "ollama")  # format de l'API : « ollama » ou « openai »

    # Serveur e-mail (SMTP) pour le code de vérification à l'inscription («ajout»). Sans MAIL_HOTE, le code est
    # journalisé et affiché à l'écran : l'inscription reste possible en local sans boîte mail.
    MAIL_HOTE = os.environ.get("MAIL_HOTE")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_EXPEDITEUR = os.environ.get("MAIL_EXPEDITEUR")  # adresse « De : » de l'e-mail
    MAIL_UTILISATEUR = os.environ.get("MAIL_UTILISATEUR")  # login SMTP (si différent de l'expéditeur, ex. Brevo)
    MAIL_CLE = os.environ.get("MAIL_CLE")  # mot de passe ou clé SMTP
    OLLAMA_DELAI_MAX = int(os.environ.get("OLLAMA_DELAI_MAX", "120"))  # secondes


class TestConfig(Config):
    """Configuration des tests Pytest : base en mémoire, LLM jamais appelé."""

    TESTING = True
    SECRET_KEY = "cle-de-test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    CSRF_ACTIVE = False  # désactivé dans les tests (un test dédié le vérifie avec True)
    OLLAMA_URL = "http://localhost:1"  # port fermé : le service de secours prend le relais
    OLLAMA_CLE = None
    LLM_API = "ollama"
    OLLAMA_DELAI_MAX = 1
    MAIL_HOTE = None  # pas d'envoi dans les tests : le code est journalisé
    ADMIN_EMAIL = None
