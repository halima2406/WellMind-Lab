"""Configuration de l'application WellMind-Lab."""
import os


class Config:
    """Configuration par défaut (développement)."""

    SECRET_KEY = os.environ.get("WELLMIND_SECRET_KEY", "cle-de-developpement-a-changer")
    SQLALCHEMY_DATABASE_URI = os.environ.get("WELLMIND_DATABASE_URI", "sqlite:///wellmind.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Modèle de langage exécuté localement avec Ollama
    OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
    OLLAMA_MODELE = os.environ.get("OLLAMA_MODELE", "qwen3:4b")
    OLLAMA_DELAI_MAX = int(os.environ.get("OLLAMA_DELAI_MAX", "120"))  # secondes


class TestConfig(Config):
    """Configuration des tests Pytest : base en mémoire, LLM jamais appelé."""

    TESTING = True
    SECRET_KEY = "cle-de-test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    OLLAMA_URL = "http://localhost:1"  # port fermé : le service de secours prend le relais
    OLLAMA_DELAI_MAX = 1
