"""Classes Utilisateur et Administrateur (diagramme de classes : Administrateur hérite de Utilisateur)."""
import hashlib
import re
from datetime import datetime, timezone

from flask import request, session
from flask_login import UserMixin, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager
from app.models.evaluation import Evaluation
from app.models.questionnaire import WHO5

EMAIL_VALIDE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LONGUEUR_MIN_MOT_DE_PASSE = 8
METHODE_HACHAGE = "pbkdf2:sha256"  # disponible sur tous les Python, contrairement à scrypt


class Utilisateur(UserMixin, db.Model):
    """Personne inscrite sur WellMind-Lab. Le mot de passe n'est jamais stocké en clair."""

    __tablename__ = "utilisateur"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(80), nullable=False)
    prenom = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    mot_de_passe_hash = db.Column(db.String(255), nullable=False)
    actif = db.Column(db.Boolean, nullable=False, default=True)
    demande_reactivation = db.Column(db.DateTime, nullable=True)  # date de la demande de réactivation, si le compte est désactivé
    type = db.Column(db.String(20), nullable=False)  # discriminant de l'héritage (utilisateur / administrateur)

    __mapper_args__ = {"polymorphic_on": type, "polymorphic_identity": "utilisateur"}

    # Composition : supprimer le compte supprime ses évaluations (et leurs réponses).
    evaluations = db.relationship(
        "Evaluation", back_populates="utilisateur", cascade="all, delete-orphan", order_by="Evaluation.date.desc()"
    )

    # ----------------------------------------------------------------- création
    @classmethod
    def creer_compte(cls, nom, prenom, email, mot_de_passe):
        """Valide les saisies, hache le mot de passe et enregistre le compte.

        Lève ValueError avec un message en français si une saisie est invalide.
        """
        nom, prenom, email = (nom or "").strip(), (prenom or "").strip(), (email or "").strip().lower()
        if not nom or not prenom:
            raise ValueError("Le nom et le prénom sont obligatoires.")
        if not EMAIL_VALIDE.match(email):
            raise ValueError("L'adresse e-mail n'est pas valide.")
        if len(mot_de_passe or "") < LONGUEUR_MIN_MOT_DE_PASSE:
            raise ValueError(f"Le mot de passe doit contenir au moins {LONGUEUR_MIN_MOT_DE_PASSE} caractères.")
        if cls.query.filter_by(email=email).first() is not None:
            raise ValueError("Un compte existe déjà avec cette adresse e-mail.")

        utilisateur = cls(nom=nom, prenom=prenom, email=email)
        utilisateur.definir_mot_de_passe(mot_de_passe)
        db.session.add(utilisateur)
        db.session.commit()
        return utilisateur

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
        session["navigateur"] = empreinte_navigateur()  # la session n'est valable que depuis ce navigateur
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

    # ---------------------------------------------------------- questionnaire
    def repondre_questionnaire(self, valeurs, commentaire=None):
        """Crée une évaluation à partir des cinq réponses (et d'une note facultative), calcule le score et l'enregistre."""
        if not WHO5.valider_reponses(valeurs):
            raise ValueError("Veuillez répondre aux cinq questions avec une valeur de 0 à 5.")
        evaluation = Evaluation(utilisateur=self, commentaire=Evaluation.nettoyer_commentaire(commentaire))
        for question, valeur in zip(WHO5.questions, valeurs):
            evaluation.ajouter_reponse(question, valeur)
        evaluation.calculer_score()
        db.session.add(evaluation)
        db.session.commit()
        return evaluation

    def consulter_resultat(self, id_evaluation):
        """Retourne une de SES évaluations ; LookupError sinon (protection des données de chacun)."""
        evaluation = db.session.get(Evaluation, id_evaluation)
        if evaluation is None or evaluation.utilisateur_id != self.id:
            raise LookupError("Cette évaluation n'existe pas ou ne vous appartient pas.")
        return evaluation

    def consulter_historique(self):
        """Toutes ses évaluations, de la plus récente à la plus ancienne."""
        return list(self.evaluations)

    def __repr__(self):
        return f"<Utilisateur {self.email}>"


class Administrateur(Utilisateur):
    """Compte chargé de la gestion des comptes. Hérite de tout le comportement de Utilisateur."""

    __mapper_args__ = {"polymorphic_identity": "administrateur"}

    def est_administrateur(self):
        return True

    def repondre_questionnaire(self, valeurs, commentaire=None):
        """Un administrateur gère les comptes, il ne porte aucune donnée de bien-être : il ne répond pas au questionnaire."""
        raise PermissionError("Un administrateur ne répond pas au questionnaire : créez un compte utilisateur.")

    def lister_comptes(self, actif=None):
        """Liste des utilisateurs triée par nom. Filtre optionnel sur le statut actif."""
        requete = Utilisateur.query.order_by(Utilisateur.nom, Utilisateur.prenom)
        if actif is not None:
            requete = requete.filter_by(actif=actif)
        return requete.all()

    def desactiver_compte(self, compte):
        """Passe le compte en inactif. Un administrateur ne peut pas se désactiver lui-même."""
        if compte.id == self.id:
            raise ValueError("Un administrateur ne peut pas désactiver son propre compte.")
        compte.actif = False
        compte.demande_reactivation = None
        db.session.commit()

    def reactiver_compte(self, compte):
        """Repasse un compte désactivé en actif : la personne peut de nouveau se connecter, ses données sont intactes."""
        compte.actif = True
        compte.demande_reactivation = None
        db.session.commit()

    def supprimer_compte(self, compte):
        """Supprime le compte et, par composition, ses évaluations et réponses."""
        if compte.id == self.id:
            raise ValueError("Un administrateur ne peut pas supprimer son propre compte.")
        db.session.delete(compte)
        db.session.commit()

    def __repr__(self):
        return f"<Administrateur {self.email}>"


def empreinte_navigateur():
    """Empreinte (hachée) de l'adresse et du navigateur qui ont ouvert la session ; jamais le mot de passe."""
    return hashlib.sha256(f"{request.remote_addr}|{request.user_agent.string}".encode()).hexdigest()


@login_manager.user_loader
def charger_utilisateur(identifiant):
    """Recharge l'utilisateur de la session à chaque requête, à condition que la session vienne bien du
    navigateur qui l'a ouverte : un cookie copié ailleurs est refusé et la session est fermée."""
    if session.get("navigateur") != empreinte_navigateur():
        session.clear()
        return None
    return db.session.get(Utilisateur, int(identifiant))
