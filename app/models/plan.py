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
    jours_realises = db.Column(db.Text, nullable=False, default="[]")  # numéros des jours cochés, en JSON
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
        self._verifier_numero(numero)
        return self.liste_jours[numero - 1]

    # ------------------------------------------------------------ suivi du plan
    @property
    def liste_jours_realises(self):
        """Les numéros des journées cochées comme réalisées, dans l'ordre."""
        return json.loads(self.jours_realises or "[]")

    def cocher_jour(self, numero, realise=True):
        """Marque la journée (1 à 7) comme réalisée, ou non ; enregistre le changement."""
        self._verifier_numero(numero)
        realises = set(self.liste_jours_realises)
        realises.add(numero) if realise else realises.discard(numero)
        self.jours_realises = json.dumps(sorted(realises))
        db.session.commit()
        return realise

    def nb_jours_realises(self):
        """Nombre de journées réalisées (0 à 7)."""
        return len(self.liste_jours_realises)

    def _verifier_numero(self, numero):
        if not isinstance(numero, int) or not 1 <= numero <= self.NB_JOURS:
            raise LookupError(f"Pas de jour numéro {numero} : le plan va du jour 1 au jour {self.NB_JOURS}.")

    def __repr__(self):
        return f"<PlanBienEtre {self.id} llm={self.genere_par_llm}>"
