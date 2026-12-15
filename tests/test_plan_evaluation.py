"""Tests de Evaluation.generer_plan() et de l'affichage du plan sur la page résultats."""
from app.extensions import db
from app.models import Evaluation, PlanBienEtre, Utilisateur
from app.services import ServiceLLM

COMPTE = dict(nom="Camara", prenom="Halima", email="halima@example.org", mot_de_passe="motdepasse123")


def test_generer_plan_enregistre_le_plan_avec_l_evaluation(app):
    utilisateur = Utilisateur.creer_compte(**COMPTE)
    evaluation = utilisateur.repondre_questionnaire([2, 2, 2, 2, 2])
    plan = evaluation.generer_plan(ServiceLLM.depuis_config(app.config))
    assert plan.id is not None
    assert plan.evaluation is evaluation
    assert db.session.get(Evaluation, evaluation.id).plan.get_jour(1).startswith("Jour 1")
    db.session.delete(evaluation)
    db.session.commit()
    assert PlanBienEtre.query.count() == 0  # composition : le plan part avec l'évaluation


def test_regenerer_le_plan_remplace_l_ancien(app):
    from app.models import PlanBienEtre, Utilisateur
    from app.services import ServiceLLM
    utilisateur = Utilisateur.creer_compte("Dupont", "Marie", "marie@example.org", "Exemple2026!")
    evaluation = utilisateur.repondre_questionnaire([3, 3, 3, 3, 3])
    service = ServiceLLM.depuis_config(app.config)
    premier = evaluation.generer_plan(service)
    second = evaluation.generer_plan(service)
    assert second is not premier
    assert PlanBienEtre.query.count() == 1


def connecter_et_repondre(client, reponses):
    """Crée le compte, se connecte, répond au questionnaire ; renvoie l'URL de la page des résultats."""
    if Utilisateur.query.filter_by(email=COMPTE["email"]).first() is None:
        Utilisateur.creer_compte(**COMPTE)
    client.post("/connexion", data={"email": COMPTE["email"], "mot_de_passe": COMPTE["mot_de_passe"]})
    reponse = client.post("/questionnaire", data={f"q{i + 1}": str(v) for i, v in enumerate(reponses)})
    assert reponse.status_code == 302
    return reponse.headers["Location"]


def test_le_score_s_affiche_avant_le_plan(client, app):
    url = connecter_et_repondre(client, [1, 1, 1, 1, 1])
    html = client.get(url).get_data(as_text=True)
    assert ">20<" in html
    assert "Génération en cours" in html and 'data-url="' + url + '/plan"' in html
    assert "<li>Jour " not in html  # le plan n'est pas encore généré
    assert client.get(url + "/plan").status_code == 202  # pas encore prêt


def test_le_plan_est_genere_a_la_demande_puis_affiche(client, app):
    url = connecter_et_repondre(client, [1, 1, 1, 1, 1])
    fragment = client.post(url + "/plan")
    assert fragment.status_code == 200
    html = fragment.get_data(as_text=True)
    assert "plan de bien-être sur 7 jours" in html
    assert html.count("<li>Jour ") == 7
    assert "pas disponible" in html  # sans Ollama pendant les tests : secours annoncé clairement
    assert "ni un diagnostic ni un traitement" in html
    assert PlanBienEtre.query.count() == 1
    client.post(url + "/plan")  # un second appel ne régénère pas
    assert PlanBienEtre.query.count() == 1
    assert client.get(url + "/plan").status_code == 200
    page = client.get(url).get_data(as_text=True)
    assert page.count("<li>Jour ") == 7 and "Génération en cours" not in page


def test_le_plan_d_un_autre_utilisateur_est_introuvable(client, app):
    autre = Utilisateur.creer_compte(nom="Autre", prenom="Personne", email="autre@example.org", mot_de_passe="motdepasse123")
    evaluation = autre.repondre_questionnaire([5, 5, 5, 5, 5])
    connecter_et_repondre(client, [1, 1, 1, 1, 1])
    assert client.post(f"/resultats/{evaluation.id}/plan").status_code == 404


def test_le_panneau_de_transparence_montre_le_modele_et_le_prompt(client, app):
    url = connecter_et_repondre(client, [2, 2, 2, 2, 2])
    html = client.post(url + "/plan").get_data(as_text=True)
    assert "Comment ce plan a été produit" in html
    assert app.config["OLLAMA_MODELE"] in html and "Filtre médical" in html
    assert "score de 40 sur 100" in html  # le prompt réellement envoyé au modèle est affiché
    assert "Plan de secours utilisé" in html


def test_la_variation_par_rapport_a_l_evaluation_precedente(client, app):
    premiere = connecter_et_repondre(client, [2, 2, 2, 2, 2])
    assert "Première évaluation" in client.get(premiere).get_data(as_text=True)
    seconde = connecter_et_repondre(client, [4, 4, 4, 4, 4])
    html = client.get(seconde).get_data(as_text=True)
    assert "+40 points" in html and "(40)" in html
    troisieme = connecter_et_repondre(client, [3, 3, 3, 3, 3])
    assert "-20 points" in client.get(troisieme).get_data(as_text=True)
