"""Classe PlanBienEtre : l'explication du score et le plan de bien-être sur 7 jours."""
import json

from app.extensions import db


class PlanBienEtre(db.Model):
    """Plan associé à une évaluation : explication du score, sept journées, origine (LLM ou secours)."""

    __tablename__ = "plan_bien_etre"
    NB_JOURS = 7

    id = db.Column(db.Integer, primary_key=True)
    explication = db.Column(db.Text, nullable=False)
    jours = db.Column(db.Text, nullable=False)  # les 7 journées, enregistrées en JSON (liste de textes)
    genere_par_llm = db.Column(db.Boolean, nullable=False, default=False)
    evaluation_id = db.Column(db.Integer, db.ForeignKey("evaluation.id"), nullable=False, unique=True)

    evaluation = db.relationship("Evaluation", back_populates="plan")

    def __init__(self, explication, jours, genere_par_llm=False, **kwargs):
        if len(jours) != self.NB_JOURS or not all(isinstance(j, str) and j.strip() for j in jours):
            raise ValueError("Un plan de bien-être comporte exactement sept journées non vides.")
        super().__init__(
            explication=explication.strip(), jours=json.dumps(list(jours), ensure_ascii=False),
            genere_par_llm=genere_par_llm, **kwargs
        )

    @property
    def liste_jours(self):
        """Les sept journées, dans l'ordre (jour 1 à jour 7)."""
        return json.loads(self.jours)

    def get_jour(self, numero):
        """Le contenu de la journée demandée (1 à 7)."""
        if not 1 <= numero <= self.NB_JOURS:
            raise LookupError(f"Pas de jour numéro {numero} : le plan va du jour 1 au jour {self.NB_JOURS}.")
        return self.liste_jours[numero - 1]

    def __repr__(self):
        return f"<PlanBienEtre {self.id} llm={self.genere_par_llm}>"
