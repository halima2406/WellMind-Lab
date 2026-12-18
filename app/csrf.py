"""Protection CSRF légère, sans dépendance externe (pas de Flask-WTF)."""
import secrets

from flask import abort, current_app, request, session

CHAMP = "csrf_token"
EN_TETE = "X-CSRF-Token"


def generer_jeton():
    """Crée ou récupère le jeton CSRF de la session courante."""
    if CHAMP not in session:
        session[CHAMP] = secrets.token_hex(32)
    return session[CHAMP]


def verifier_jeton():
    """Refuse toute requête POST/PUT/PATCH/DELETE sans jeton CSRF valide.

    Désactivable via CSRF_ACTIVE = False dans la configuration (utile pour les tests
    qui ne passent pas par un formulaire HTML). Un test dédié vérifie la protection
    avec CSRF_ACTIVE = True.
    """
    if not current_app.config.get("CSRF_ACTIVE", True):
        return
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    jeton = request.form.get(CHAMP) or request.headers.get(EN_TETE)
    if not jeton or jeton != session.get(CHAMP):
        abort(403)
