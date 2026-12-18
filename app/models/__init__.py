"""Classes du modèle : une classe du diagramme UML = une classe Python, même nom."""
from app.models.code_otp import CodeOTP
from app.models.compte import Compte
from app.models.evaluation import Evaluation, Reponse
from app.models.plan import PlanBienEtre
from app.models.questionnaire import WHO5, Question, Questionnaire
from app.models.utilisateur import Administrateur, Utilisateur

__all__ = ["Compte", "Utilisateur", "Administrateur", "Questionnaire", "Question", "WHO5", "Evaluation", "Reponse", "PlanBienEtre", "CodeOTP"]
