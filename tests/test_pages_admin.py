"""Tests des pages d'administration : accès, filtres, actions."""
import pytest

from app.extensions import db
from app.models import Administrateur, Utilisateur


def creer_admin(client):
    admin = Administrateur.creer_compte(nom="Admin", prenom="Root", email="admin@example.org", mot_de_passe="administration")
    client.post("/connexion", data={"email": "admin@example.org", "mot_de_passe": "administration"})
    return admin


def creer_utilisateur(email="alice@example.org", nom="Dupont", prenom="Alice"):
    return Utilisateur.creer_compte(nom=nom, prenom=prenom, email=email, mot_de_passe="motdepasse123")


# ------------------------------------------------------------ accès
def test_anonyme_redirige_vers_connexion(client):
    reponse = client.get("/admin/comptes")
    assert reponse.status_code == 302
    assert "/connexion" in reponse.headers["Location"]


def test_utilisateur_simple_recoit_403(client):
    creer_utilisateur()
    client.post("/connexion", data={"email": "alice@example.org", "mot_de_passe": "motdepasse123"})
    reponse = client.get("/admin/comptes")
    assert reponse.status_code == 403


def test_administrateur_voit_la_page(client):
    creer_admin(client)
    reponse = client.get("/admin/comptes")
    assert reponse.status_code == 200
    assert "Gestion des comptes" in reponse.get_data(as_text=True)


# ------------------------------------------------------------ filtres
def test_filtre_tous(client):
    creer_admin(client)
    u = creer_utilisateur()
    u.actif = False
    db.session.commit()
    reponse = client.get("/admin/comptes?etat=tous")
    html = reponse.get_data(as_text=True)
    assert "admin@example.org" in html
    assert "alice@example.org" in html


def test_filtre_actifs(client):
    creer_admin(client)
    u = creer_utilisateur()
    u.actif = False
    db.session.commit()
    reponse = client.get("/admin/comptes?etat=actifs")
    html = reponse.get_data(as_text=True)
    assert "admin@example.org" in html
    assert "alice@example.org" not in html


def test_filtre_inactifs(client):
    creer_admin(client)
    u = creer_utilisateur()
    u.actif = False
    db.session.commit()
    reponse = client.get("/admin/comptes?etat=inactifs")
    html = reponse.get_data(as_text=True)
    assert "admin@example.org" not in html
    assert "alice@example.org" in html


# ------------------------------------------------------------ actions POST
def test_desactiver_un_compte_par_post(client):
    creer_admin(client)
    utilisateur = creer_utilisateur()
    reponse = client.post(f"/admin/comptes/{utilisateur.id}/desactiver", follow_redirects=True)
    html = reponse.get_data(as_text=True)
    assert "désactivé" in html
    assert db.session.get(Utilisateur, utilisateur.id).actif is False


def test_reactiver_un_compte_par_post(client):
    creer_admin(client)
    utilisateur = creer_utilisateur()
    utilisateur.actif = False
    db.session.commit()
    utilisateur.demander_reactivation()
    html = client.get("/admin/comptes?etat=inactifs").get_data(as_text=True)
    assert "Réactiver" in html and "Réactivation demandée" in html and "1 demande de réactivation" in html
    reponse = client.post(f"/admin/comptes/{utilisateur.id}/reactiver", follow_redirects=True)
    html = reponse.get_data(as_text=True)
    assert "réactivé" in html
    compte = db.session.get(Utilisateur, utilisateur.id)
    assert compte.actif is True and compte.demande_reactivation is None
    assert "Réactiver" not in html and "demande de réactivation" not in html


def test_supprimer_un_compte_par_post(client):
    creer_admin(client)
    utilisateur = creer_utilisateur()
    uid = utilisateur.id
    reponse = client.post(f"/admin/comptes/{uid}/supprimer", follow_redirects=True)
    html = reponse.get_data(as_text=True)
    assert "supprimé" in html
    assert db.session.get(Utilisateur, uid) is None


def test_desactiver_son_propre_compte_affiche_erreur(client):
    admin = creer_admin(client)
    reponse = client.post(f"/admin/comptes/{admin.id}/desactiver", follow_redirects=True)
    html = reponse.get_data(as_text=True)
    assert "propre compte" in html


def test_supprimer_son_propre_compte_affiche_erreur(client):
    admin = creer_admin(client)
    reponse = client.post(f"/admin/comptes/{admin.id}/supprimer", follow_redirects=True)
    html = reponse.get_data(as_text=True)
    assert "propre compte" in html


def test_desactiver_compte_inexistant_renvoie_404(client):
    creer_admin(client)
    reponse = client.post("/admin/comptes/999/desactiver")
    assert reponse.status_code == 404


def test_supprimer_compte_inexistant_renvoie_404(client):
    creer_admin(client)
    reponse = client.post("/admin/comptes/999/supprimer")
    assert reponse.status_code == 404


# ------------------------------------------------------------ pagination et recherche
def peupler(nombre):
    for i in range(nombre):
        creer_utilisateur(email=f"personne{i:02d}@example.org", nom=f"Nom{i:02d}", prenom="Test")


def test_la_liste_des_comptes_est_paginee_par_dix(client):
    creer_admin(client)
    peupler(25)  # 26 comptes avec l'administrateur : 10, 10, 6
    html = client.get("/admin/comptes").get_data(as_text=True)
    assert html.count('class="ligne-compte') == 10 and "26 comptes" in html and "1 à 10 affichés" in html
    html = client.get("/admin/comptes?etat=tous&page=3").get_data(as_text=True)
    assert html.count('class="ligne-compte') == 6 and 'aria-current="page">3<' in html
    assert "etat=tous&amp;page=3" in html or "page=3&amp;etat=tous" in html  # les actions gardent la page
    assert client.get("/admin/comptes?page=40").get_data(as_text=True).count('class="ligne-compte') == 6


def test_la_recherche_porte_sur_tous_les_comptes_et_toutes_les_pages(client):
    creer_admin(client)
    peupler(12)
    creer_utilisateur(email="zoe.zed@example.org", nom="Zed", prenom="Zoé")  # dernière par ordre alphabétique, page 2
    html = client.get("/admin/comptes?q=zoe").get_data(as_text=True)
    assert html.count('class="ligne-compte') == 1 and "zoe.zed@example.org" in html and "pour « zoe »" in html
    assert client.get("/admin/comptes?q=Zoé Zed").get_data(as_text=True).count('class="ligne-compte') == 1
    assert "Aucun compte ne correspond" in client.get("/admin/comptes?q=introuvable").get_data(as_text=True)
    html = client.get("/admin/comptes?q=NOM").get_data(as_text=True)  # les douze « Nom.. », sur deux pages
    assert html.count('class="ligne-compte') == 10 and "12 comptes" in html and "1 à 10 affichés" in html


def test_une_action_ramene_sur_le_meme_filtre_la_meme_recherche_et_la_meme_page(client):
    creer_admin(client)
    alice = creer_utilisateur()
    destination = client.post(f"/admin/comptes/{alice.id}/desactiver?etat=actifs&q=ali&page=2").headers["Location"]
    assert destination.startswith("/admin/comptes?") and all(p in destination for p in ("etat=actifs", "q=ali", "page=2"))
    assert client.post(f"/admin/comptes/{alice.id}/reactiver").headers["Location"] == "/admin/comptes"
