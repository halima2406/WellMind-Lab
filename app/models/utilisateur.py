"""Classes Utilisateur et Administrateur : deux sortes de Compte, aux responsabilités disjointes.

L'Utilisateur porte les données de bien-être (questionnaire, résultats, historique). L'Administrateur gère les
comptes et n'hérite d'aucune méthode de bien-être : il ne répond pas au questionnaire, il n'a pas d'historique.
"""
from datetime import datetime, timezone

from sqlalchemy import func

from app.extensions import db
from app.models.code_otp import CodeOTP
from app.models.compte import Compte
from app.models.evaluation import Evaluation
from app.models.questionnaire import WHO5


class Utilisateur(Compte):
    """Personne inscrite qui répond au questionnaire WHO-5 et suit son bien-être."""

    __mapper_args__ = {"polymorphic_identity": "utilisateur"}

    demande_reactivation = db.Column(db.DateTime, nullable=True)  # date de la demande de réactivation, si le compte est désactivé

    # Composition : supprimer le compte supprime ses évaluations (et leurs réponses).
    evaluations = db.relationship(
        "Evaluation", back_populates="utilisateur", cascade="all, delete-orphan", order_by="Evaluation.date.desc()"
    )

    def demander_code_otp(self, service):
        """«ajout» : met le compte en attente de vérification, génère un code et le fait envoyer par le service
        e-mail. Renvoie le CodeOTP (son attribut `code` porte le code en clair, pour l'affichage en mode local)."""
        self.email_verifie = False
        code = CodeOTP.generer(self)
        code.envoye = service.envoyer_code(self.email, code.code)
        return code

    def confirmer_email(self, code):
        """«ajout» : compare le code saisi au code en attente ; si bon, l'adresse est vérifiée et le code détruit."""
        if self.code_otp is None or not self.code_otp.verifier(code):
            return False
        self.email_verifie = True
        db.session.delete(self.code_otp)
        db.session.commit()
        return True

    def demander_reactivation(self):
        """Le titulaire d'un compte désactivé demande sa réactivation : la demande est datée et visible par l'administrateur."""
        if self.actif:
            raise ValueError("Ce compte est actif : il n'y a rien à réactiver.")
        self.demande_reactivation = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()
        return self.demande_reactivation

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


class Administrateur(Compte):
    """Compte chargé de la gestion des comptes. Il ne porte aucune donnée de bien-être."""

    __mapper_args__ = {"polymorphic_identity": "administrateur"}

    def lister_comptes(self, actif=None, recherche=None):
        """Liste des comptes (utilisateurs et administrateurs) triée par nom.

        Filtres optionnels : le statut actif, et un texte cherché dans « prénom nom e-mail » («ajout»).
        """
        requete = Compte.query.order_by(Compte.nom, Compte.prenom)
        if actif is not None:
            requete = requete.filter_by(actif=actif)
        if recherche and recherche.strip():
            identite = func.lower(Compte.prenom + " " + Compte.nom + " " + Compte.email)
            requete = requete.filter(identite.like(f"%{recherche.strip().lower()}%"))
        return requete.all()

    def desactiver_compte(self, compte):
        """Passe le compte en inactif. Un administrateur ne peut pas se désactiver lui-même."""
        if compte.id == self.id:
            raise ValueError("Un administrateur ne peut pas désactiver son propre compte.")
        compte.actif = False
        if isinstance(compte, Utilisateur):
            compte.demande_reactivation = None
        db.session.commit()

    def reactiver_compte(self, compte):
        """Repasse un compte désactivé en actif : la personne peut de nouveau se connecter, ses données sont intactes."""
        compte.actif = True
        if isinstance(compte, Utilisateur):
            compte.demande_reactivation = None  # la demande est satisfaite
        db.session.commit()

    def supprimer_compte(self, compte):
        """Supprime le compte et, par composition, ses évaluations et réponses."""
        if compte.id == self.id:
            raise ValueError("Un administrateur ne peut pas supprimer son propre compte.")
        db.session.delete(compte)
        db.session.commit()
