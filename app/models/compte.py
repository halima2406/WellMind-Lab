"""Classe Compte : ce que partagent un utilisateur et un administrateur (identité, mot de passe, session, état)."""
import re
from datetime import datetime, timezone

from flask import session
from flask_login import UserMixin, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager

EMAIL_VALIDE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LONGUEUR_MIN_MOT_DE_PASSE = 8
METHODE_HACHAGE = "pbkdf2:sha256"  # disponible sur tous les Python, contrairement à scrypt


class Compte(UserMixin, db.Model):
    """Compte de connexion à WellMind-Lab. Jamais instancié tel quel : c'est un Utilisateur ou un Administrateur.

    Le mot de passe n'est jamais stocké en clair. Les deux sous-classes partagent cette table (héritage à
    table unique) ; la colonne `type` dit laquelle instancier.
    """

    __tablename__ = "compte"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(80), nullable=False)
    prenom = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    mot_de_passe_hash = db.Column(db.String(255), nullable=False)
    actif = db.Column(db.Boolean, nullable=False, default=True)
    demande_reactivation = db.Column(db.DateTime, nullable=True)  # date de la demande de réactivation, si le compte est désactivé
    type = db.Column(db.String(20), nullable=False)  # discriminant de l'héritage (utilisateur / administrateur)

    __mapper_args__ = {"polymorphic_on": type}

    # ----------------------------------------------------------------- création
    @classmethod
    def creer_compte(cls, nom, prenom, email, mot_de_passe):
        """Valide les saisies, hache le mot de passe et enregistre le compte (de la classe appelante).

        Lève ValueError avec un message en français si une saisie est invalide.
        """
        nom, prenom, email = (nom or "").strip(), (prenom or "").strip(), (email or "").strip().lower()
        if not nom or not prenom:
            raise ValueError("Le nom et le prénom sont obligatoires.")
        if not EMAIL_VALIDE.match(email):
            raise ValueError("L'adresse e-mail n'est pas valide.")
        if len(mot_de_passe or "") < LONGUEUR_MIN_MOT_DE_PASSE:
            raise ValueError(f"Le mot de passe doit contenir au moins {LONGUEUR_MIN_MOT_DE_PASSE} caractères.")
        if Compte.query.filter_by(email=email).first() is not None:
            raise ValueError("Un compte existe déjà avec cette adresse e-mail.")

        compte = cls(nom=nom, prenom=prenom, email=email)
        compte.definir_mot_de_passe(mot_de_passe)
        db.session.add(compte)
        db.session.commit()
        return compte

    # ------------------------------------------------------------ mot de passe
    def definir_mot_de_passe(self, mot_de_passe):
        """Enregistre uniquement le haché du mot de passe : PBKDF2-SHA256 avec sel aléatoire."""
        self.mot_de_passe_hash = generate_password_hash(mot_de_passe, method=METHODE_HACHAGE)

    def verifier_mot_de_passe(self, mot_de_passe):
        return check_password_hash(self.mot_de_passe_hash, mot_de_passe or "")

    # ----------------------------------------------------------------- session
    def se_connecter(self, mot_de_passe):
        """Ouvre la session si le mot de passe est bon et le compte actif."""
        if not self.actif or not self.verifier_mot_de_passe(mot_de_passe):
            return False
        session.clear()  # nouvelle session à chaque connexion : rien de l'ancienne ne survit (fixation de session)
        session.permanent = True  # la durée de vie configurée (30 minutes) s'applique
        login_user(self)
        return True

    def se_deconnecter(self):
        logout_user()
        session.clear()  # la session est vidée côté serveur : un cookie ancien ne vaut plus rien

    @property
    def is_active(self):
        """Flask-Login refuse les sessions des comptes désactivés."""
        return self.actif

    def demander_reactivation(self):
        """Le titulaire d'un compte désactivé demande sa réactivation : la demande est datée et visible par l'administrateur."""
        if self.actif:
            raise ValueError("Ce compte est actif : il n'y a rien à réactiver.")
        self.demande_reactivation = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()
        return self.demande_reactivation

    # ------------------------------------------------------------------- rôle
    def est_administrateur(self):
        return False

    def __repr__(self):
        return f"<{type(self).__name__} {self.email}>"


@login_manager.user_loader
def charger_compte(identifiant):
    """Recharge le compte de la session à chaque requête (un compte désactivé entre-temps est refusé via is_active)."""
    return db.session.get(Compte, int(identifiant))
