"""Tests de la classe Administrateur : lister, désactiver et supprimer des comptes."""
import pytest

from app.extensions import db
from app.models import Administrateur, Utilisateur
from app.models.evaluation import Evaluation


def creer_admin():
    return Administrateur.creer_compte(nom="Admin", prenom="Root", email="admin@example.org", mot_de_passe="administration")


def creer_utilisateur(email="alice@example.org", nom="Dupont", prenom="Alice"):
    return Utilisateur.creer_compte(nom=nom, prenom=prenom, email=email, mot_de_passe="motdepasse123")


# -------------------------------------------------------- lister_comptes
def test_lister_tous_les_comptes(app):
    admin = creer_admin()
    u1 = creer_utilisateur()
    u2 = creer_utilisateur(email="bob@example.org", nom="Martin", prenom="Bob")
    comptes = admin.lister_comptes()
    assert len(comptes) == 3
    noms = [c.nom for c in comptes]
    assert noms == sorted(noms)


def test_lister_comptes_actifs_seulement(app):
    admin = creer_admin()
    u1 = creer_utilisateur()
    u2 = creer_utilisateur(email="bob@example.org", nom="Martin", prenom="Bob")
    u2.actif = False
    db.session.commit()
    comptes = admin.lister_comptes(actif=True)
    assert all(c.actif for c in comptes)
    assert u2 not in comptes


def test_lister_comptes_inactifs_seulement(app):
    admin = creer_admin()
    u1 = creer_utilisateur()
    u1.actif = False
    db.session.commit()
    comptes = admin.lister_comptes(actif=False)
    assert len(comptes) == 1
    assert comptes[0].email == "alice@example.org"


# -------------------------------------------------------- desactiver_compte
def test_desactiver_un_compte(app):
    admin = creer_admin()
    utilisateur = creer_utilisateur()
    admin.desactiver_compte(utilisateur)
    assert utilisateur.actif is False


def test_desactiver_son_propre_compte_refuse(app):
    admin = creer_admin()
    with pytest.raises(ValueError, match="propre compte"):
        admin.desactiver_compte(admin)


# -------------------------------------------------------- reactiver_compte
def test_reactiver_un_compte_desactive(app):
    admin = creer_admin()
    utilisateur = creer_utilisateur()
    admin.desactiver_compte(utilisateur)
    admin.reactiver_compte(utilisateur)
    assert utilisateur.actif is True
    assert utilisateur.verifier_mot_de_passe("motdepasse123")  # ses données et son mot de passe sont intacts


# -------------------------------------------------------- supprimer_compte
def test_supprimer_un_compte(app):
    admin = creer_admin()
    utilisateur = creer_utilisateur()
    admin.supprimer_compte(utilisateur)
    assert Utilisateur.query.filter_by(email="alice@example.org").first() is None


def test_supprimer_un_compte_supprime_ses_evaluations(app):
    admin = creer_admin()
    utilisateur = creer_utilisateur()
    utilisateur.repondre_questionnaire([3, 4, 2, 5, 1])
    assert Evaluation.query.count() == 1
    admin.supprimer_compte(utilisateur)
    assert Evaluation.query.count() == 0


def test_supprimer_son_propre_compte_refuse(app):
    admin = creer_admin()
    with pytest.raises(ValueError, match="propre compte"):
        admin.supprimer_compte(admin)


def test_lister_comptes_avec_une_recherche(app):
    """La recherche porte sur « prénom nom e-mail », sans tenir compte de la casse, et se combine au filtre actif."""
    admin = Administrateur.creer_compte(nom="Admin", prenom="Root", email="admin@example.org", mot_de_passe="administration")
    Utilisateur.creer_compte(nom="Dupont", prenom="Alice", email="alice@example.org", mot_de_passe="motdepasse123")
    bob = Utilisateur.creer_compte(nom="Martin", prenom="Bob", email="bob.martin@example.org", mot_de_passe="motdepasse123")
    assert [c.prenom for c in admin.lister_comptes(recherche="DUP")] == ["Alice"]
    assert [c.prenom for c in admin.lister_comptes(recherche="bob.martin")] == ["Bob"]
    assert [c.prenom for c in admin.lister_comptes(recherche="Alice Dupont")] == ["Alice"]
    assert admin.lister_comptes(recherche="introuvable") == []
    assert [c.prenom for c in admin.lister_comptes(recherche="  ")] == ["Root", "Alice", "Bob"]
    admin.desactiver_compte(bob)
    assert [c.prenom for c in admin.lister_comptes(actif=True, recherche="example.org")] == ["Root", "Alice"]
