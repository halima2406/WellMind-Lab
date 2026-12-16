"""Tests de ServiceLLM et PlanBienEtre : secours, filtre médical, interprétation de la réponse du modèle."""
import json

import pytest
import requests

from app.models import PlanBienEtre
from app.services import ServiceLLM

REPONSE_CORRECTE = json.dumps({
    "explication": "Votre score de 40 sur 100 indique que les états positifs ont été présents moins de la moitié du temps.",
    "jours": [f"Jour {i} : marcher vingt minutes dehors." for i in range(1, 8)],
}, ensure_ascii=False)


class ServiceFactice(ServiceLLM):
    """Un service qui n'appelle jamais Ollama : on choisit ce que « le modèle » répond."""

    def __init__(self, disponible=True, texte=REPONSE_CORRECTE, erreur=None):
        super().__init__(modele="factice", url="http://localhost:1", delai_max=1)
        self.disponible, self.texte, self.erreur = disponible, texte, erreur
        self.prompts = []

    def est_disponible(self):
        return self.disponible

    def appeler_modele(self, prompt):
        self.prompts.append(prompt)
        if self.erreur:
            raise self.erreur
        if isinstance(self.texte, list):  # une réponse différente à chaque appel
            return self.texte.pop(0)
        return self.texte


# ------------------------------------------------------------------ PlanBienEtre
def test_plan_sept_jours_et_get_jour(app):
    plan = PlanBienEtre(explication="Explication.", jours=[f"Jour {i}" for i in range(1, 8)])
    assert plan.get_jour(1) == "Jour 1"
    assert plan.get_jour(7) == "Jour 7"
    assert len(plan.liste_jours) == 7
    with pytest.raises(LookupError):
        plan.get_jour(8)


@pytest.mark.parametrize("jours", [[], ["un"] * 6, ["un"] * 8, ["un"] * 6 + [""]])
def test_plan_refuse_autre_chose_que_sept_jours(app, jours):
    with pytest.raises(ValueError):
        PlanBienEtre(explication="x", jours=jours)


# ------------------------------------------------------------------ réponse de secours
@pytest.mark.parametrize("score", [0, 40, 60, 100])
def test_reponse_de_secours_toujours_disponible(app, score):
    plan = ServiceLLM().reponse_de_secours(score)
    assert plan.genere_par_llm is False
    assert str(score) in plan.explication
    assert len(plan.liste_jours) == 7
    assert not ServiceLLM().contient_recommandation_medicale(plan.explication + " ".join(plan.liste_jours))


def test_sans_ollama_le_secours_prend_le_relais(app):
    service = ServiceLLM.depuis_config(app.config)  # TestConfig : port fermé
    assert service.est_disponible() is False
    assert service.generer_plan(52).genere_par_llm is False


# ------------------------------------------------------------------ dialogue avec le modèle
def test_reponse_correcte_du_modele(app):
    service = ServiceFactice()
    plan = service.generer_plan(40)
    assert plan.genere_par_llm is True
    assert plan.explication.startswith("Votre score de 40")
    assert plan.get_jour(3) == "Jour 3 : marcher vingt minutes dehors."
    assert "40" in service.prompts[0] and "INTERDIT" in service.prompts[0]


@pytest.mark.parametrize("texte", ["pas du json", "[1, 2]", '{"explication": "ok"}', '{"explication": "", "jours": []}',
                                   json.dumps({"explication": "ok", "jours": ["a", "b"]})])
def test_reponse_inexploitable_donne_le_secours(app, texte):
    assert ServiceFactice(texte=texte).generer_plan(40).genere_par_llm is False


def test_reponse_inexploitable_est_redemandee_une_fois(app):
    service = ServiceFactice(texte="pas du json")
    assert service.generer_plan(40).genere_par_llm is False
    assert len(service.prompts) == ServiceLLM.NB_ESSAIS


def test_une_bonne_reponse_au_second_essai_est_acceptee(app):
    service = ServiceFactice(texte=["pas du json", REPONSE_CORRECTE])
    assert service.generer_plan(40).genere_par_llm is True
    assert len(service.prompts) == 2


REPONSE_AVEC_CHINOIS = json.dumps({
    "explication": "Votre score montre de 安定 dans votre quotidien.",
    "jours": [f"Jour {i} : marcher vingt minutes dehors." for i in range(1, 8)],
}, ensure_ascii=False)


def test_un_texte_mele_d_une_autre_langue_est_ecarte(app):
    assert ServiceFactice(texte=REPONSE_AVEC_CHINOIS).generer_plan(40).genere_par_llm is False
    plan = ServiceFactice(texte=[REPONSE_AVEC_CHINOIS, REPONSE_CORRECTE]).generer_plan(40)
    assert plan.genere_par_llm is True and "安定" not in plan.explication


REPONSE_TUTOIEMENT = json.dumps({
    "explication": "Ton score montre que tu vas bien.",
    "jours": [f"Jour {i} : marche vingt minutes dehors." for i in range(1, 8)],
}, ensure_ascii=False)


def test_un_texte_qui_tutoie_est_redemande_puis_accepte(app):
    service = ServiceFactice(texte=[REPONSE_TUTOIEMENT, REPONSE_CORRECTE])
    assert service.generer_plan(40).explication.startswith("Votre score")
    service = ServiceFactice(texte=REPONSE_TUTOIEMENT)  # tutoie deux fois : le plan reste accepté
    plan = service.generer_plan(40)
    assert plan.genere_par_llm is True and len(service.prompts) == 2


def test_le_prompt_exige_le_francais_et_des_textes_courts():
    prompt = ServiceLLM().construire_prompt(60)
    assert "alphabet latin" in prompt and "25 mots" in prompt and "VOUVOYANT" in prompt


def test_erreur_reseau_donne_le_secours(app):
    assert ServiceFactice(erreur=requests.ConnectionError()).generer_plan(40).genere_par_llm is False
    assert ServiceFactice(erreur=requests.Timeout()).generer_plan(40).genere_par_llm is False


def test_le_prompt_oriente_vers_un_professionnel_si_le_score_est_bas():
    service = ServiceLLM()
    assert "professionnel de santé" in service.construire_prompt(24)
    assert "professionnel de santé" not in service.construire_prompt(72)
    assert "INTERDIT" in service.construire_prompt(72)


# ------------------------------------------------------------------ limites médicales
@pytest.mark.parametrize("texte", [
    "Vous souffrez probablement de dépression.",
    "Prenez un antidépresseur ou 5 mg de mélatonine.",
    "Ce traitement est adapté à votre trouble anxieux.",
    "Diagnostic : burn-out.",
])
def test_detecte_les_recommandations_medicales(texte):
    assert ServiceLLM().contient_recommandation_medicale(texte) is True


@pytest.mark.parametrize("texte", [
    "Marchez vingt minutes dehors et parlez-en à un professionnel de santé si ce ressenti dure.",
    "Couchez-vous à heure fixe et éteignez les écrans avant de dormir.",
    "",
])
def test_laisse_passer_les_conseils_de_bien_etre(texte):
    assert ServiceLLM().contient_recommandation_medicale(texte) is False


def test_un_plan_medical_du_modele_est_remplace_par_le_secours(app):
    texte = json.dumps({"explication": "Vous souffrez de dépression, prenez un antidépresseur.",
                        "jours": [f"Jour {i}" for i in range(1, 8)]}, ensure_ascii=False)
    plan = ServiceFactice(texte=texte).generer_plan(20)
    assert plan.genere_par_llm is False
    assert "antidépresseur" not in plan.explication
