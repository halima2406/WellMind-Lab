"""Classes Evaluation et Reponse : une passation du WHO-5 et ses cinq réponses."""
from datetime import datetime, timezone

from app.extensions import db
from app.models.questionnaire import WHO5


class Evaluation(db.Model):
    """Une passation du questionnaire par un utilisateur : date, cinq réponses, score sur 100."""

    __tablename__ = "evaluation"
    COEFFICIENT = 4  # Score = 4 × somme des cinq réponses (0 à 25) -> 0 à 100
    SEUIL_OMS = 50  # l'OMS considère un score inférieur à 50 comme le signe d'un bien-être faible
    VARIATION_NOTABLE = 10  # d'après les auteurs du WHO-5, un écart d'au moins 10 points est une évolution notable
    INTERVALLE_JOURS = 14  # le questionnaire porte sur deux semaines : on conseille de le repasser tous les 14 jours
    LONGUEUR_MAX_COMMENTAIRE = 300  # note personnelle facultative, courte

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    score = db.Column(db.Integer, nullable=False, default=0)
    commentaire = db.Column(db.String(LONGUEUR_MAX_COMMENTAIRE))  # « ce qui a marqué ces deux semaines », facultatif
    utilisateur_id = db.Column(db.Integer, db.ForeignKey("utilisateur.id"), nullable=False, index=True)

    utilisateur = db.relationship("Utilisateur", back_populates="evaluations")
    reponses = db.relationship(
        "Reponse", back_populates="evaluation", cascade="all, delete-orphan", order_by="Reponse.numero_question"
    )
    # Composition : au plus un plan par évaluation, supprimé avec elle.
    plan = db.relationship("PlanBienEtre", back_populates="evaluation", uselist=False, cascade="all, delete-orphan")

    @staticmethod
    def nettoyer_commentaire(texte):
        """Nettoie la note personnelle : espaces, caractères de contrôle ; None si vide ; ValueError si trop longue."""
        texte = " ".join((texte or "").split())
        if not texte:
            return None
        if len(texte) > Evaluation.LONGUEUR_MAX_COMMENTAIRE:
            raise ValueError(f"La note personnelle ne doit pas dépasser {Evaluation.LONGUEUR_MAX_COMMENTAIRE} caractères.")
        return texte

    def ajouter_reponse(self, question, valeur):
        reponse = Reponse(numero_question=question.numero, valeur=valeur)
        self.reponses.append(reponse)
        return reponse

    def calculer_score(self):
        """Applique la formule officielle du WHO-5 et mémorise le résultat."""
        if len(self.reponses) != WHO5.NB_QUESTIONS or not all(r.est_valide() for r in self.reponses):
            raise ValueError("Une évaluation doit contenir cinq réponses valides (0 à 5).")
        self.score = self.COEFFICIENT * sum(r.valeur for r in self.reponses)
        return self.score

    def lecture_score(self):
        """Lecture officielle du score selon l'OMS : sous 50, bien-être faible. Jamais un diagnostic."""
        if self.score < self.SEUIL_OMS:
            return {
                "niveau": "faible",
                "libelle": "Bien-être faible",
                "message": (
                    f"Selon l'OMS, un score inférieur à {self.SEUIL_OMS} signale un bien-être faible. Ce n'est pas un "
                    "avis médical : c'est une invitation à en parler à un professionnel de santé ou à une personne de confiance."
                ),
            }
        return {
            "niveau": "satisfaisant",
            "libelle": "Bien-être satisfaisant",
            "message": f"Selon l'OMS, un score de {self.SEUIL_OMS} ou plus ne signale pas de bien-être faible.",
        }

    def generer_plan(self, service):
        """Demande au service LLM l'explication du score et le plan 7 jours, puis les enregistre avec l'évaluation."""
        if self.plan is not None:  # régénération : l'ancien plan est remplacé (un seul plan par évaluation)
            db.session.delete(self.plan)
            db.session.flush()
        self.plan = service.generer_plan(self.score, self.commentaire)
        db.session.commit()
        return self.plan

    def __repr__(self):
        return f"<Evaluation {self.id} score={self.score}>"


class Reponse(db.Model):
    """La réponse (0 à 5) à une question du WHO-5, dans une évaluation donnée."""

    __tablename__ = "reponse"

    id = db.Column(db.Integer, primary_key=True)
    valeur = db.Column(db.Integer, nullable=False)
    numero_question = db.Column(db.Integer, nullable=False)
    evaluation_id = db.Column(db.Integer, db.ForeignKey("evaluation.id"), nullable=False, index=True)

    evaluation = db.relationship("Evaluation", back_populates="reponses")

    @property
    def question(self):
        """La question à laquelle cette réponse se rapporte (association Reponse -> Question)."""
        return WHO5.question(self.numero_question)

    def est_valide(self):
        return isinstance(self.valeur, int) and WHO5.VALEUR_MIN <= self.valeur <= WHO5.VALEUR_MAX

    def __repr__(self):
        return f"<Reponse q{self.numero_question}={self.valeur}>"
