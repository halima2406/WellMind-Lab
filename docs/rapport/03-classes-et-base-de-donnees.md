# 3. Diagramme de classes et base de données

## 3.1 Le diagramme de classes

![Diagramme de classes](../uml/images/diagramme-de-classes.png)

Le diagramme compte huit classes. Il a été conçu pour être transposé **tel quel** en Python :
chaque classe du diagramme est une classe Python du même nom, chaque attribut et chaque
méthode portent le même nom dans le modèle et dans le code (style Python, en français). Le prof
peut ainsi vérifier la correspondance ligne à ligne.

| Classe | Rôle | Fichier Python |
|---|---|---|
| `Utilisateur` | compte, authentification, accès à ses propres évaluations | `app/models/utilisateur.py` |
| `Administrateur` | hérite d'`Utilisateur` ; gestion des comptes | `app/models/utilisateur.py` |
| `Questionnaire` | le WHO-5 officiel : consigne, cinq questions, validation des réponses | `app/models/questionnaire.py` |
| `Question` | une question du WHO-5 : numéro et libellé | `app/models/questionnaire.py` |
| `Evaluation` | une passation : date, cinq réponses, score, plan | `app/models/evaluation.py` |
| `Reponse` | une réponse (0 à 5) à une question | `app/models/evaluation.py` |
| `PlanBienEtre` | explication du score et plan sur sept jours | `app/models/plan.py` |
| `ServiceLLM` | dialogue avec le modèle de langage, secours, filtre médical | `app/services/service_llm.py` |

### Attributs et méthodes

**Utilisateur** : `id`, `nom`, `prenom`, `email`, `mot_de_passe_hash`, `actif`.
Méthodes : `creer_compte(nom, prenom, email, mot_de_passe)`, `definir_mot_de_passe(mot_de_passe)`,
`verifier_mot_de_passe(mot_de_passe)`, `se_connecter(mot_de_passe)`, `se_deconnecter()`,
`est_administrateur()`, `repondre_questionnaire(valeurs)`, `consulter_resultat(id_evaluation)`,
`consulter_historique()`.

**Administrateur** (hérite d'Utilisateur) : `est_administrateur()` redéfinie (vrai),
`lister_comptes(actif)`, `desactiver_compte(compte)`, `supprimer_compte(compte)`.

**Questionnaire** : `nom`, `consigne` ; `valider_reponses(valeurs)`.
**Question** : `numero`, `libelle`.

**Evaluation** : `id`, `date`, `score` ; `calculer_score()`, `generer_plan(service)`.
**Reponse** : `id`, `valeur` ; `est_valide()`.

**PlanBienEtre** : `id`, `explication`, `jours`, `genere_par_llm` ; `get_jour(numero)`.

**ServiceLLM** : `modele`, `url`, `delai_max` ; `generer_plan(score)`, `est_disponible()`,
`reponse_de_secours(score)`, `contient_recommandation_medicale(texte)`, `construire_prompt(score)`,
`appeler_modele(prompt)`.

### Extraits de code : une classe du diagramme, une classe Python

La classe `Evaluation` montre la transposition : les attributs du diagramme deviennent des
colonnes, les compositions deviennent des relations en cascade, et la formule du sujet est
portée par la méthode `calculer_score()` qui refuse toute évaluation incomplète.

```python
# app/models/evaluation.py
class Evaluation(db.Model):
    """Une passation du questionnaire par un utilisateur : date, cinq réponses, score sur 100."""

    __tablename__ = "evaluation"
    COEFFICIENT = 4  # Score = 4 × somme des cinq réponses (0 à 25) -> 0 à 100

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    score = db.Column(db.Integer, nullable=False, default=0)
    utilisateur_id = db.Column(db.Integer, db.ForeignKey("utilisateur.id"), nullable=False, index=True)

    utilisateur = db.relationship("Utilisateur", back_populates="evaluations")
    reponses = db.relationship("Reponse", back_populates="evaluation",
                               cascade="all, delete-orphan", order_by="Reponse.numero_question")
    plan = db.relationship("PlanBienEtre", back_populates="evaluation", uselist=False,
                           cascade="all, delete-orphan")

    def calculer_score(self):
        """Applique la formule officielle du WHO-5 et mémorise le résultat."""
        if len(self.reponses) != WHO5.NB_QUESTIONS or not all(r.est_valide() for r in self.reponses):
            raise ValueError("Une évaluation doit contenir cinq réponses valides (0 à 5).")
        self.score = self.COEFFICIENT * sum(r.valeur for r in self.reponses)
        return self.score

    def generer_plan(self, service):
        """Demande au service LLM l'explication du score et le plan 7 jours, puis les enregistre."""
        self.plan = service.generer_plan(self.score)
        db.session.commit()
        return self.plan
```

L'héritage `Administrateur` → `Utilisateur` est un héritage Python classique, que SQLAlchemy
range dans une seule table grâce à la colonne discriminante `type` :

```python
# app/models/utilisateur.py
class Utilisateur(UserMixin, db.Model):
    __tablename__ = "utilisateur"
    ...
    type = db.Column(db.String(20), nullable=False, default="utilisateur")
    __mapper_args__ = {"polymorphic_on": type, "polymorphic_identity": "utilisateur"}

    def est_administrateur(self):
        return False


class Administrateur(Utilisateur):
    __mapper_args__ = {"polymorphic_identity": "administrateur"}

    def est_administrateur(self):
        return True
```

Enfin, le questionnaire officiel est une instance unique construite en mémoire, dont les cinq
questions reprennent mot pour mot la version française du WHO-5 :

```python
# app/models/questionnaire.py
class Questionnaire:
    NB_QUESTIONS = 5
    VALEUR_MIN = 0
    VALEUR_MAX = 5

    def __init__(self):
        self.nom = "WHO-5"
        self.consigne = ("Veuillez indiquer, pour chacune des cinq affirmations, laquelle se rapproche "
                         "le plus de ce que vous avez ressenti au cours des deux dernières semaines.")
        self.questions = [
            Question(1, "Je me suis senti(e) bien et de bonne humeur"),
            Question(2, "Je me suis senti(e) calme et tranquille"),
            Question(3, "Je me suis senti(e) plein(e) d'énergie et vigoureux(se)"),
            Question(4, "Je me suis réveillé(e) en me sentant frais (fraîche) et reposé(e)"),
            Question(5, "Ma vie quotidienne a été remplie de choses intéressantes"),
        ]

    def valider_reponses(self, valeurs):
        """Vrai si on a exactement cinq réponses entières comprises entre 0 et 5."""
        if valeurs is None or len(valeurs) != self.NB_QUESTIONS:
            return False
        return all(isinstance(v, int) and not isinstance(v, bool)
                   and self.VALEUR_MIN <= v <= self.VALEUR_MAX for v in valeurs)


WHO5 = Questionnaire()
```

### Les relations

| Relation | Lecture | Traduction dans le code |
|---|---|---|
| `Administrateur` → `Utilisateur` (généralisation) | un administrateur **est un** utilisateur | héritage Python, une seule table avec une colonne discriminante `type` |
| `Utilisateur` ◆— `Evaluation` (composition, 1 — 0..\*) | un utilisateur possède ses évaluations ; elles disparaissent avec lui | relation SQLAlchemy avec `cascade="all, delete-orphan"` |
| `Evaluation` ◆— `Reponse` (composition, 1 — 5) | une évaluation est faite d'exactement cinq réponses | relation en cascade ; `calculer_score()` refuse autre chose que cinq réponses valides |
| `Evaluation` ◆— `PlanBienEtre` (composition, 1 — 0..1) | au plus un plan par évaluation, supprimé avec elle | relation `uselist=False` en cascade, clé étrangère unique |
| `Questionnaire` ◆— `Question` (composition, 1 — 5) | le WHO-5 est fait de ses cinq questions | liste construite dans `Questionnaire.__init__` |
| `Reponse` — `Question` (association, 0..\* — 1) | chaque réponse se rapporte à une question | `Reponse.numero_question` ; la question est retrouvée dans le questionnaire officiel |
| `Evaluation` ⇢ `ServiceLLM` (dépendance) | l'évaluation utilise le service pour produire son plan | `generer_plan(service)` reçoit le service en paramètre |
| `ServiceLLM` ⇢ `PlanBienEtre` (dépendance) | le service fabrique des plans | `generer_plan()` et `reponse_de_secours()` retournent un `PlanBienEtre` |

Les **compositions** (losange plein) ont été préférées aux agrégations parce que le sujet exige
la protection des données de chaque utilisateur : supprimer un compte doit effacer tout ce qui
lui appartient. La règle est portée par le modèle (cascade) et vérifiée par un test
(`test_supprimer_un_utilisateur_supprime_ses_evaluations`).

`Questionnaire` et `Question` ne sont **pas** persistées : le WHO-5 est un questionnaire
officiel, figé, identique pour tout le monde. Il vit en mémoire sous forme d'une instance
unique (`WHO5`). Seules les réponses et les scores, propres à chaque utilisateur, vont en base.
Le sujet demande d'enregistrer « utilisateurs, réponses et scores », pas le questionnaire.

`ServiceLLM` n'est pas non plus persisté : c'est un service, construit à partir de la
configuration de l'application (adresse d'Ollama, nom du modèle, délai maximal).

## 3.2 La base de données

La base est relationnelle (SQLite via Flask-SQLAlchemy), créée automatiquement au premier
lancement. Elle comporte quatre tables, dérivées directement des classes persistantes.

| Table | Colonnes | Clés |
|---|---|---|
| `utilisateur` | `id`, `nom`, `prenom`, `email`, `mot_de_passe_hash`, `actif`, `type` | `id` primaire ; `email` unique |
| `evaluation` | `id`, `date`, `score`, `utilisateur_id` | `utilisateur_id` → `utilisateur.id` |
| `reponse` | `id`, `valeur`, `numero_question`, `evaluation_id` | `evaluation_id` → `evaluation.id` |
| `plan_bien_etre` | `id`, `explication`, `jours`, `genere_par_llm`, `evaluation_id` | `evaluation_id` → `evaluation.id`, unique |

Choix de conception :

- **Une table pour `Utilisateur` et `Administrateur`** (héritage à table unique). La colonne
  `type` vaut `utilisateur` ou `administrateur` ; SQLAlchemy instancie automatiquement la bonne
  classe Python. L'administrateur n'a aucun attribut supplémentaire, une seconde table n'aurait
  rien apporté.
- **Le mot de passe n'est jamais stocké en clair** : la colonne `mot_de_passe_hash` contient un
  hachage PBKDF2-SHA256 salé produit par `definir_mot_de_passe()` (détail en partie 4).
- **La réponse garde le numéro de la question**, pas une clé étrangère vers une table de
  questions, puisque le questionnaire n'est pas persisté. La question est retrouvée dans le
  questionnaire officiel au moment de l'affichage.
- **Les sept jours du plan sont stockés dans une seule colonne texte** au format JSON,
  conformément à l'attribut `jours : str` du diagramme. Une table de sept lignes par plan
  n'aurait servi à rien : le plan est lu d'un bloc, jamais interrogé jour par jour.
- **Suppressions en cascade** : effacer une ligne d'`utilisateur` efface ses `evaluation`, leurs
  `reponse` et leur `plan_bien_etre`.

## 3.3 Vérification de la correspondance

Un script de vérification compare les classes, attributs et méthodes du fichier StarUML avec
le code Python. Au 12 décembre, tout ce qui figure dans le diagramme existe dans le code avec le
même nom. Le code contient en plus quelques méthodes techniques, délibérément absentes du
diagramme pour le garder lisible : `Utilisateur.is_active` (exigée par Flask-Login),
`Evaluation.ajouter_reponse()`, `Questionnaire.question(numero)`, `Reponse.question`,
`PlanBienEtre.liste_jours` et `ServiceLLM.depuis_config()`.
