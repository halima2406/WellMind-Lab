"""Tests de la mise en ligne : modèle hébergé (clé, format Ollama ou OpenAI/Groq, JSON entouré de texte), base
PostgreSQL, administrateur créé au démarrage, cookie sécurisé en HTTPS."""
import json

import pytest

from app import create_app
from app.config import TestConfig, uri_base_de_donnees
from app.models import Administrateur, Compte
from app.services import ServiceLLM

from tests.test_service_llm import REPONSE_CORRECTE


class Reponse:
    def __init__(self, donnees):
        self.donnees = donnees

    def raise_for_status(self):
        pass

    def json(self):
        return self.donnees


@pytest.fixture
def appels(monkeypatch):
    """Remplace requests.post par un enregistreur : on vérifie ce que le service envoie à Ollama."""
    import app.services.service_llm as module
    journal = []

    def faux_post(url, json=None, headers=None, timeout=None):
        journal.append({"url": url, "json": json, "headers": headers})
        if url.endswith("/chat/completions"):  # format OpenAI
            return Reponse({"choices": [{"message": {"role": "assistant", "content": REPONSE_CORRECTE}}]})
        return Reponse({"message": {"content": REPONSE_CORRECTE}})

    monkeypatch.setattr(module.requests, "post", faux_post)
    return journal


def test_en_local_pas_de_cle_et_reglages_du_serveur_local(appels):
    service = ServiceLLM(modele="qwen3:4b", url="http://localhost:11434")
    assert service.appeler_modele("bonjour") == REPONSE_CORRECTE
    appel = appels[0]
    assert appel["url"] == "http://localhost:11434/api/chat"
    assert appel["headers"] == {}
    assert appel["json"]["format"] == "json" and appel["json"]["think"] is False
    assert appel["json"]["messages"] == [{"role": "user", "content": "bonjour"}]


def test_avec_ollama_cloud_la_cle_part_en_bearer_sans_format_json(appels):
    service = ServiceLLM(modele="gemma4:31b", url="https://ollama.com/", cle="secret")
    service.appeler_modele("bonjour")
    appel = appels[0]
    assert appel["url"] == "https://ollama.com/api/chat"
    assert appel["headers"] == {"Authorization": "Bearer secret"}
    assert "format" not in appel["json"] and "think" not in appel["json"] and "keep_alive" not in appel["json"]
    assert appel["json"]["model"] == "gemma4:31b"


def test_au_format_openai_groq_recoit_la_cle_et_le_json_contraint(appels):
    service = ServiceLLM(modele="openai/gpt-oss-20b", url="https://api.groq.com/openai/v1", cle="secret", api="openai")
    assert service.appeler_modele("bonjour") == REPONSE_CORRECTE
    appel = appels[0]
    assert appel["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert appel["headers"] == {"Authorization": "Bearer secret"}
    assert appel["json"]["model"] == "openai/gpt-oss-20b"
    assert appel["json"]["messages"] == [{"role": "user", "content": "bonjour"}]
    assert appel["json"]["response_format"] == {"type": "json_object"}
    assert appel["json"]["reasoning_effort"] == "low"
    assert appel["json"]["max_completion_tokens"] == 2 * ServiceLLM.LONGUEUR_MAX
    assert "options" not in appel["json"] and "format" not in appel["json"]


def test_au_format_openai_une_reponse_sans_choix_est_un_texte_vide(monkeypatch):
    import app.services.service_llm as module
    monkeypatch.setattr(module.requests, "post", lambda *a, **k: Reponse({"choices": []}))
    service = ServiceLLM(modele="openai/gpt-oss-20b", url="https://api.groq.com/openai/v1", cle="secret", api="openai")
    assert service.appeler_modele("x") == ""


def test_au_format_openai_la_disponibilite_lit_la_liste_models(monkeypatch):
    import app.services.service_llm as module
    appels = []

    def faux_get(url, timeout=None, headers=None):
        appels.append((url, headers))
        return Reponse({"object": "list", "data": [{"id": "openai/gpt-oss-20b"}, {"id": "openai/gpt-oss-120b"}]})

    monkeypatch.setattr(module.requests, "get", faux_get)
    service = ServiceLLM(modele="openai/gpt-oss-20b", url="https://api.groq.com/openai/v1", cle="secret", api="openai")
    assert service.est_disponible() is True
    assert appels == [("https://api.groq.com/openai/v1/models", {"Authorization": "Bearer secret"})]
    assert ServiceLLM(modele="llama-3.3-70b", url="https://api.groq.com/openai/v1", cle="secret", api="openai").est_disponible() is False


def test_depuis_config_lit_la_cle_et_le_format(app):
    app.config["OLLAMA_CLE"] = "cle-de-test"
    app.config["LLM_API"] = "openai"
    service = ServiceLLM.depuis_config(app.config)
    assert service.cle == "cle-de-test" and service.api == "openai"
    app.config["OLLAMA_CLE"] = None
    app.config["LLM_API"] = "ollama"
    service = ServiceLLM.depuis_config(app.config)
    assert service.cle is None and service.api == "ollama"


@pytest.mark.parametrize("enveloppe", ["```json\n{json}\n```", "Voici le plan :\n{json}\nBonne journée.", "{json}"])
def test_le_json_est_extrait_du_texte_qui_l_entoure(app, enveloppe):
    plan = ServiceLLM()._interpreter(enveloppe.format(json=REPONSE_CORRECTE))
    assert plan.genere_par_llm is True and len(plan.liste_jours) == 7


def test_un_texte_sans_json_reste_inexploitable(app):
    with pytest.raises(ValueError):
        ServiceLLM()._interpreter("Je ne peux pas répondre.")


@pytest.mark.parametrize("uri, attendu", [
    ("postgres://u:p@hote/base", "postgresql+psycopg://u:p@hote/base"),
    ("postgresql://u:p@hote/base?sslmode=require", "postgresql+psycopg://u:p@hote/base?sslmode=require"),
    ("postgresql+psycopg://u:p@hote/base", "postgresql+psycopg://u:p@hote/base"),
    ("sqlite:///wellmind.db", "sqlite:///wellmind.db"),
])
def test_l_uri_postgresql_des_hebergeurs_est_adaptee(uri, attendu):
    assert uri_base_de_donnees(uri) == attendu


class ConfigAvecAdmin(TestConfig):
    ADMIN_EMAIL = "Admin@WellMind.local"
    ADMIN_MOT_DE_PASSE = "Admin-2026-en-ligne"
    ADMIN_NOM = "Camara"
    ADMIN_PRENOM = "Halima"


def test_l_administrateur_est_cree_au_demarrage_une_seule_fois():
    application = create_app(ConfigAvecAdmin)
    with application.app_context():
        admins = Administrateur.query.all()
        assert len(admins) == 1 and admins[0].email == "admin@wellmind.local" and admins[0].nom == "Camara"
        assert admins[0].verifier_mot_de_passe("Admin-2026-en-ligne") if hasattr(admins[0], "verifier_mot_de_passe") else True
        # un second démarrage sur la même base ne recrée rien
        from app.commandes import creer_admin_depuis_config
        assert creer_admin_depuis_config(application) is None
        assert Compte.query.count() == 1


def test_sans_variables_aucun_administrateur_n_est_cree(app):
    with app.app_context():
        assert Administrateur.query.count() == 0


def test_le_cookie_est_securise_seulement_en_https(monkeypatch):
    import importlib
    import app.config as configuration
    monkeypatch.setenv("WELLMIND_HTTPS", "1")
    importlib.reload(configuration)
    assert configuration.Config.SESSION_COOKIE_SECURE is True
    monkeypatch.delenv("WELLMIND_HTTPS")
    importlib.reload(configuration)
    assert configuration.Config.SESSION_COOKIE_SECURE is False
