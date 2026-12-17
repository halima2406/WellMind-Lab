# 3. Diagramme de classes et base de données

## 3.1 Le diagramme de classes

![Diagramme de classes](../conception/images/diagramme-de-classes.png)

Le diagramme compte neuf classes. Il a été conçu pour être transposé **tel quel** en Python :
chaque classe du diagramme est une classe Python du même nom, chaque attribut et chaque
méthode portent le même nom dans le modèle et dans le code (style Python, en français). Le prof
peut ainsi vérifier la correspondance ligne à ligne.

| Classe | Rôle | Fichier Python |
|---|---|---|
| `Compte` (abstraite) | ce que partagent les deux rôles : identité, mot de passe haché, connexion, état actif | `app/models/compte.py` |
| `Utilisateur` | hérite de `Compte` ; répond au questionnaire, consulte ses résultats et son historique | `app/models/utilisateur.py` |
| `Administrateur` | hérite de `Compte` ; gestion des comptes, aucune donnée de bien-être | `app/models/utilisateur.py` |
| `Questionnaire` | le WHO-5 officiel : consigne, cinq questions, validation des réponses | `app/models/questionnaire.py` |
| `Question` | une question du WHO-5 : numéro et libellé | `app/models/questionnaire.py` |
| `Evaluation` | une passation : date, cinq réponses, score, plan | `app/models/evaluation.py` |
| `Reponse` | une réponse (0 à 5) à une question | `app/models/evaluation.py` |
| `PlanBienEtre` | explication du score et plan sur sept jours | `app/models/plan.py` |
| `ServiceLLM` | dialogue avec le modèle de langage, secours, filtre médical | `app/services/service_llm.py` |

### Attributs et méthodes

Sur le diagramme, le stéréotype **«ajout»** marque les attributs et méthodes ajoutés par
l'équipe au-delà du sujet (annexe A) ; les autres membres réalisent le cahier des charges.

**Compte** (abstraite, en italique sur le diagramme) : uniquement ce que les deux rôles partagent.
Attributs `id`, `nom`, `prenom`, `email`, `mot_de_passe_hash`, `actif`, `type` (discriminant de l'héritage),
`/is_active` (dérivé, exigé par Flask-Login). Méthodes : `creer_compte(nom, prenom, email, mot_de_passe)`
(statique, crée un compte de la classe appelante), `definir_mot_de_passe(mot_de_passe)`,
`verifier_mot_de_passe(mot_de_passe)`, `se_connecter(mot_de_passe)`, `se_deconnecter()`.

**Utilisateur** (hérite de Compte) : `demande_reactivation` («ajout», date de la demande de réactivation, vide
sinon) ; `demander_reactivation()` («ajout»), `repondre_questionnaire(valeurs, commentaire)`,
`consulter_resultat(id_evaluation)`, `consulter_historique()`, et la composition `evaluations`.

**Administrateur** (hérite de Compte) : `lister_comptes(actif)`, `desactiver_compte(compte)`,
`reactiver_compte(compte)` («ajout»), `supprimer_compte(compte)`. Il n'hérite d'aucune méthode de bien-être
et ne demande pas de réactivation : un administrateur n'est pas un utilisateur. Le rôle d'un compte se lit
par sa classe (`isinstance(compte, Administrateur)`), il n'y a pas de méthode « est administrateur » dans le parent.

**Questionnaire** : `nom`, `consigne`, constantes `NB_QUESTIONS = 5`, `VALEUR_MIN = 0`, `VALEUR_MAX = 5`,
`ECHELLE` (les six libellés officiels) ; `valider_reponses(valeurs)`, `question(numero)`.
**Question** : `numero`, `libelle`.

**Evaluation** : `id`, `date`, `score`, `commentaire` (note personnelle facultative, 300 caractères),
constantes `COEFFICIENT = 4` (formule du sujet) et, en «ajout», `SEUIL_OMS = 50`, `VARIATION_NOTABLE = 10`,
`INTERVALLE_JOURS = 14`, `LONGUEUR_MAX_COMMENTAIRE = 300` ;
`calculer_score()`, `generer_plan(service)`, `ajouter_reponse(question, valeur)`, `lecture_score()`
(lecture officielle de l'OMS), `nettoyer_commentaire(texte)` (statique).
**Reponse** : `id`, `valeur`, `numero_question`, `/question` ; `est_valide()`.

**PlanBienEtre** : `id`, `explication`, `jours`, `genere_par_llm`, `jours_realises`, `/liste_jours`,
`/liste_jours_realises`, constante `NB_JOURS = 7` ; `get_jour(numero)`, `cocher_jour(numero, realise)`,
`nb_jours_realises()`, `_verifier_numero(numero)` (privée).

**ServiceLLM** : `modele`, `url`, `delai_max`, constantes `AVERTISSEMENT`, `TERMES_MEDICAUX` (filtre médical du
sujet) et, en «ajout», `ECRITURES_ETRANGERES`, `TUTOIEMENT`, `NB_ESSAIS = 2`, puis `TEMPERATURE = 0.6`,
`LONGUEUR_MAX = 600` ; `generer_plan(score, commentaire)`, `est_disponible()`, `reponse_de_secours(score)`,
`contient_recommandation_medicale(texte)`, `construire_prompt(score, commentaire)`, `appeler_modele(prompt)`,
`_interpreter(texte)` (privée), `depuis_config(config)` (statique).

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
    commentaire = db.Column(db.String(LONGUEUR_MAX_COMMENTAIRE))  # note personnelle facultative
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
        if self.plan is not None:  # régénération : l'ancien plan est remplacé (un seul plan par évaluation)
            db.session.delete(self.plan)
            db.session.flush()
        self.plan = service.generer_plan(self.score, self.commentaire)
        db.session.commit()
        return self.plan
```

Les deux héritages `Utilisateur` → `Compte` et `Administrateur` → `Compte` sont des héritages
Python classiques, que SQLAlchemy range dans une seule table `compte` grâce à la colonne
discriminante `type`. Chaque sous-classe n'ajoute que ce qui lui est propre :

```python
# app/models/compte.py
class Compte(UserMixin, db.Model):
    __tablename__ = "compte"
    ...
    type = db.Column(db.String(20), nullable=False)  # utilisateur / administrateur
    __mapper_args__ = {"polymorphic_on": type}

    def se_connecter(self, mot_de_passe): ...
    def se_deconnecter(self): ...


# app/models/utilisateur.py
class Utilisateur(Compte):
    __mapper_args__ = {"polymorphic_identity": "utilisateur"}
    demande_reactivation = db.Column(db.DateTime, nullable=True)
    evaluations = db.relationship("Evaluation", back_populates="utilisateur", cascade="all, delete-orphan", ...)

    def demander_reactivation(self): ...
    def repondre_questionnaire(self, valeurs, commentaire=None): ...
    def consulter_resultat(self, id_evaluation): ...
    def consulter_historique(self): ...


class Administrateur(Compte):
    __mapper_args__ = {"polymorphic_identity": "administrateur"}

    def lister_comptes(self, actif=None): ...
    def desactiver_compte(self, compte): ...
```

Une première version faisait hériter `Administrateur` d'`Utilisateur`. C'était faux : l'administrateur
héritait alors du questionnaire, des résultats et de l'historique, qu'il fallait interdire après coup.
Remonter le tronc commun dans `Compte` supprime la contradiction.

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
| `Utilisateur` → `Compte`, `Administrateur` → `Compte` (généralisations) | un utilisateur et un administrateur **sont des** comptes ; aucun n'est l'autre | héritage Python, une seule table `compte` avec une colonne discriminante `type` |
| `Utilisateur` ◆— `Evaluation` (composition, 1 — 0..\*) | un utilisateur possède ses évaluations ; elles disparaissent avec lui | relation SQLAlchemy avec `cascade="all, delete-orphan"` |
| `Evaluation` ◆— `Reponse` (composition, 1 — 5) | une évaluation est faite d'exactement cinq réponses | relation en cascade ; `calculer_score()` refuse autre chose que cinq réponses valides |
| `Evaluation` ◆— `PlanBienEtre` (composition, 1 — 1) | chaque évaluation a son plan, et un seul, supprimé avec elle ; la réponse de secours garantit qu'il existe toujours, même sans modèle | relation `uselist=False` en cascade, clé étrangère unique ; le plan est produit quelques secondes après le score (partie 6.1) |
| `Questionnaire` ◆— `Question` (composition, 1 — 5) | le WHO-5 est fait de ses cinq questions | liste construite dans `Questionnaire.__init__` |
| `Reponse` — `Question` (association, 0..\* — 1) | chaque réponse se rapporte à une question | `Reponse.numero_question` ; la question est retrouvée dans le questionnaire officiel |
| `Evaluation` ⇢ `ServiceLLM` (dépendance) | l'évaluation utilise le service pour produire son plan | `generer_plan(service)` reçoit le service en paramètre |
| `ServiceLLM` ⇢ `PlanBienEtre` (dépendance) | le service fabrique des plans | `generer_plan()` et `reponse_de_secours()` retournent un `PlanBienEtre` |

Seules ces deux dépendances sont dessinées, parce qu'elles expliquent le lien avec le LLM. La règle UML
ne demande pas de tracer toutes les dépendances : `Utilisateur`, `Evaluation` et `Reponse` consultent aussi le
questionnaire officiel `WHO5` (validation des cinq valeurs, bornes, numéro de question) sans le posséder, et
ces usages ne sont pas représentés pour garder le diagramme lisible.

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
| `compte` | `id`, `nom`, `prenom`, `email`, `mot_de_passe_hash`, `actif`, `type`, `demande_reactivation` (renseignée pour les utilisateurs seulement) | `id` primaire ; `email` unique |
| `evaluation` | `id`, `date`, `score`, `commentaire`, `utilisateur_id` | `utilisateur_id` → `compte.id` |
| `reponse` | `id`, `valeur`, `numero_question`, `evaluation_id` | `evaluation_id` → `evaluation.id` |
| `plan_bien_etre` | `id`, `explication`, `jours`, `genere_par_llm`, `jours_realises`, `evaluation_id` | `evaluation_id` → `evaluation.id`, unique |

Choix de conception :

- **Une table `compte` pour `Utilisateur` et `Administrateur`** (héritage à table unique). La colonne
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
  n'aurait servi à rien : le plan est lu d'un bloc, jamais interrogé jour par jour. Les journées
  cochées par la personne suivent la même logique (`jours_realises`, liste JSON de numéros).
- **La note personnelle** est une colonne texte facultative de 300 caractères (`commentaire`),
  nettoyée avant enregistrement (`nettoyer_commentaire()` : espaces réduits, vide → NULL, trop
  long → refusé).
- **Suppressions en cascade** : effacer une ligne de `compte` efface ses `evaluation`, leurs
  `reponse` et leur `plan_bien_etre`.

## 3.3 Vérification de la correspondance

Le test `tests/test_conformite_uml.py` (quinze vérifications) lit le fichier StarUML et le compare
aux classes Python : mêmes neuf classes, mêmes attributs (colonnes, constantes, propriétés), mêmes
méthodes avec les mêmes paramètres, rôles d'association présents dans le code, héritages
`Utilisateur` → `Compte` et `Administrateur` → `Compte` (et aucun autre), stéréotype «ajout» sur les membres ajoutés. Il échoue dès qu'un
côté change sans l'autre. Au 17 décembre, le diagramme et le code sont **identiques**. Les attributs dérivés
(`/is_active`, `/question`, `/liste_jours`, `/liste_jours_realises`) sont des propriétés Python
calculées, les méthodes soulignées (`creer_compte`, `nettoyer_commentaire`, `depuis_config`) sont
des méthodes de classe ou statiques. À chaque ajout de fonctionnalité, le diagramme a été mis à
jour dans le même commit que le code, et le membre ajouté y porte le stéréotype «ajout».
