"""Tests des classes Evaluation et Reponse : formule du score et enregistrement."""
import pytest

from app.extensions import db
from app.models import Evaluation, Reponse, Utilisateur


@pytest.fixture
def utilisateur(app):
    return Utilisateur.creer_compte(nom="Camara", prenom="Halima", email="halima@example.org", mot_de_passe="motdepasse123")


@pytest.mark.parametrize("valeurs, attendu", [([0, 0, 0, 0, 0], 0), ([5, 5, 5, 5, 5], 100), ([3, 1, 4, 0, 2], 40), ([2, 2, 2, 2, 2], 40)])
def test_score_egal_4_fois_la_somme(utilisateur, valeurs, attendu):
    evaluation = utilisateur.repondre_questionnaire(valeurs)
    assert evaluation.score == attendu
    assert evaluation.calculer_score() == attendu


def test_evaluation_enregistree_avec_cinq_reponses(utilisateur):
    evaluation = utilisateur.repondre_questionnaire([1, 2, 3, 4, 5])
    assert evaluation.id is not None
    assert Evaluation.query.count() == 1
    assert Reponse.query.count() == 5
    assert [r.numero_question for r in evaluation.reponses] == [1, 2, 3, 4, 5]
    assert [r.valeur for r in evaluation.reponses] == [1, 2, 3, 4, 5]
    assert evaluation.reponses[2].question.libelle.startswith("Je me suis senti(e) plein(e)")


def test_reponse_invalide_refusee(utilisateur):
    with pytest.raises(ValueError):
        utilisateur.repondre_questionnaire([1, 2, 3, 4, 9])
    assert Evaluation.query.count() == 0


def test_calculer_score_exige_cinq_reponses_valides(app):
    evaluation = Evaluation()
    with pytest.raises(ValueError):
        evaluation.calculer_score()


def test_historique_du_plus_recent_au_plus_ancien(utilisateur):
    premiere = utilisateur.repondre_questionnaire([1, 1, 1, 1, 1])
    seconde = utilisateur.repondre_questionnaire([4, 4, 4, 4, 4])
    seconde.date = premiere.date.replace(year=premiere.date.year + 1)
    db.session.commit()
    db.session.expire(utilisateur)
    assert [e.score for e in utilisateur.consulter_historique()] == [80, 20]


def test_consulter_resultat_protege_les_donnees_de_chacun(utilisateur):
    autre = Utilisateur.creer_compte(nom="Autre", prenom="Personne", email="autre@example.org", mot_de_passe="motdepasse123")
    evaluation = autre.repondre_questionnaire([5, 5, 5, 5, 5])
    assert autre.consulter_resultat(evaluation.id) is evaluation
    with pytest.raises(LookupError):
        utilisateur.consulter_resultat(evaluation.id)
    with pytest.raises(LookupError):
        utilisateur.consulter_resultat(9999)


def test_supprimer_un_utilisateur_supprime_ses_evaluations(utilisateur):
    utilisateur.repondre_questionnaire([1, 2, 3, 4, 5])
    db.session.delete(utilisateur)
    db.session.commit()
    assert Evaluation.query.count() == 0
    assert Reponse.query.count() == 0
