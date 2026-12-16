"""Classes Questionnaire et Question : le WHO-5 officiel de l'OMS (version française).

Source : WHO-5 Well-Being Index, OMS, référence WHO-UCN-MSD-MHE-2024.01.
"""


class Question:
    """Une des cinq questions du WHO-5."""

    def __init__(self, numero, libelle):
        self.numero = numero
        self.libelle = libelle

    def __repr__(self):
        return f"<Question {self.numero}>"


class Questionnaire:
    """Le questionnaire WHO-5 : cinq questions sur les deux dernières semaines, réponses de 0 à 5."""

    NB_QUESTIONS = 5
    VALEUR_MIN = 0
    VALEUR_MAX = 5

    # Échelle officielle : libellé -> valeur
    ECHELLE = [
        (5, "Tout le temps"),
        (4, "La plupart du temps"),
        (3, "Plus de la moitié du temps"),
        (2, "Moins de la moitié du temps"),
        (1, "De temps en temps"),
        (0, "Jamais"),
    ]

    def __init__(self):
        self.nom = "WHO-5"
        self.consigne = (
            "Veuillez indiquer, pour chacune des cinq affirmations, laquelle se rapproche le plus "
            "de ce que vous avez ressenti au cours des deux dernières semaines."
        )
        self.questions = [
            Question(1, "Je me suis senti(e) bien et de bonne humeur"),
            Question(2, "Je me suis senti(e) calme et tranquille"),
            Question(3, "Je me suis senti(e) plein(e) d'énergie et vigoureux(se)"),
            Question(4, "Je me suis réveillé(e) en me sentant frais (fraîche) et reposé(e)"),
            Question(5, "Ma vie quotidienne a été remplie de choses intéressantes"),
        ]

    def question(self, numero):
        """Retourne la question portant ce numéro (1 à 5)."""
        for question in self.questions:
            if question.numero == numero:
                return question
        raise LookupError(f"Pas de question numéro {numero}.")

    def valider_reponses(self, valeurs):
        """Vrai si on a exactement cinq réponses entières comprises entre 0 et 5."""
        if valeurs is None or len(valeurs) != self.NB_QUESTIONS:
            return False
        return all(
            isinstance(v, int) and not isinstance(v, bool) and self.VALEUR_MIN <= v <= self.VALEUR_MAX
            for v in valeurs
        )


# Une seule instance partagée : le questionnaire officiel ne change pas.
WHO5 = Questionnaire()
