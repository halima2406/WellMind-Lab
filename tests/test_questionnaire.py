"""Tests des classes Questionnaire et Question (WHO-5 officiel, validation des saisies)."""
import pytest

from app.models import WHO5, Questionnaire


def test_le_who5_a_cinq_questions_numerotees():
    assert len(WHO5.questions) == 5
    assert [q.numero for q in WHO5.questions] == [1, 2, 3, 4, 5]
    assert WHO5.nom == "WHO-5"
    assert "deux dernières semaines" in WHO5.consigne


def test_libelles_officiels_presents():
    libelles = " ".join(q.libelle for q in WHO5.questions)
    assert "bonne humeur" in libelles
    assert "calme et tranquille" in libelles
    assert "reposé" in libelles


def test_echelle_de_0_a_5():
    valeurs = sorted(v for v, _ in WHO5.ECHELLE)
    assert valeurs == [0, 1, 2, 3, 4, 5]
    assert dict(WHO5.ECHELLE)[5] == "Tout le temps"
    assert dict(WHO5.ECHELLE)[0] == "Jamais"


def test_question_par_numero():
    assert WHO5.question(3).numero == 3
    with pytest.raises(LookupError):
        WHO5.question(6)


@pytest.mark.parametrize("valeurs", [[0, 0, 0, 0, 0], [5, 5, 5, 5, 5], [3, 1, 4, 0, 2]])
def test_valider_reponses_accepte_les_saisies_correctes(valeurs):
    assert Questionnaire().valider_reponses(valeurs) is True


@pytest.mark.parametrize(
    "valeurs", [None, [], [1, 2, 3, 4], [1, 2, 3, 4, 5, 0], [6, 0, 0, 0, 0], [-1, 0, 0, 0, 0], ["3", 1, 1, 1, 1], [None, 1, 1, 1, 1]]
)
def test_valider_reponses_refuse_les_saisies_incorrectes(valeurs):
    assert Questionnaire().valider_reponses(valeurs) is False
