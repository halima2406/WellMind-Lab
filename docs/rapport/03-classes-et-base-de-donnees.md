# 3. Diagramme de classes et base de données

## 3.1 Le diagramme de classes

![Diagramme de classes](../conception/images/diagramme-de-classes.png)

Le diagramme compte onze classes : neuf pour le cahier des charges, deux en «ajout» (`CodeOTP` et
`ServiceEmail`, vérification de l'adresse e-mail à l'inscription). Il a été conçu pour être transposé **tel quel** en Python :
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
| `CodeOTP` «ajout» | code de vérification à usage unique : haché, expiration, essais | `app/models/code_otp.py` |
| `ServiceEmail` «ajout» | envoi du code par SMTP ; journal et affichage à l'écran sans serveur | `app/services/service_email.py` |

### Attributs et méthodes

Sur le diagramme, le stéréotype **«ajout»** marque les attributs et méthodes ajoutés par
l'équipe au-delà du sujet (annexe A) ; les autres membres réalisent le cahier des charges.

**Compte** (abstraite, en italique sur le diagramme) : uniquement ce que les deux rôles partagent.
Attributs `id`, `nom`, `prenom`, `email`, `mot_de_passe_hash`, `actif`, `email_verifie` («ajout» : vrai par défaut,
faux entre l'inscription et la confirmation du code), `type` (discriminant de l'héritage), `/is_active` (dérivé,
exigé par Flask-Login : `actif and email_verifie`). Méthodes : `creer_compte(nom, prenom, email, mot_de_passe)`
(statique, crée un compte de la classe appelante), `definir_mot_de_passe(mot_de_passe)`,
`verifier_mot_de_passe(mot_de_passe)`, `se_connecter(mot_de_passe)`, `se_deconnecter()`.

**Utilisateur** (hérite de Compte) : `demande_reactivation` («ajout», date de la demande de réactivation, vide
sinon) ; `demander_code_otp(service)` et `confirmer_email(code)` («ajout», vérification de l'adresse),
`demander_reactivation()` («ajout»), `repondre_questionnaire(valeurs, commentaire)`,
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

**ServiceLLM** : `modele`, `url`, `delai_max`, `cle` et `api` (clé et format de l'API d'un hébergeur de modèles, «ajout», sans effet en local), constantes `AVERTISSEMENT`, `TERMES_MEDICAUX` (filtre médical du
sujet) et, en «ajout», `ECRITURES_ETRANGERES`, `TUTOIEMENT`, `NB_ESSAIS = 2`, puis `TEMPERATURE = 0.6`,
`LONGUEUR_MAX = 600` ; `generer_plan(score, commentaire)`, `est_disponible()`, `reponse_de_secours(score)`,
`contient_recommandation_medicale(texte)`, `construire_prompt(score, commentaire)`, `appeler_modele(prompt)`,
`_interpreter(texte)`, `_en_tetes()`, `_appeler_ollama(prompt)`, `_appeler_openai(prompt)` (privées, les trois
dernières en «ajout»), `depuis_config(config)` (statique).

**CodeOTP** («ajout») : `id`, `code_hache` (jamais le code en clair), `expire_le`, `tentatives`, constantes
`LONGUEUR = 6`, `VALIDITE_MINUTES = 10`, `NB_ESSAIS_MAX = 3` ; `generer(compte)` (statique : remplace le code
précédent, haché PBKDF2, expiration à dix minutes), `verifier(code)` (compte chaque essai), `est_expire()`
(délai dépassé ou essais épuisés).

**ServiceEmail** («ajout») : `hote`, `port = 587`, `expediteur`, `cle`, constante `SUJET` ; `envoyer_code(email,
code)` (SMTP, STARTTLS, authentification par l'adresse expéditrice ; sans serveur : code journalisé, renvoie
faux), `est_configure()`, `depuis_config(config)` (statique, variables `MAIL_*`).

### Extraits de code : une classe du diagramme, une classe Python

La classe `Evaluation` montre la transposition : les attributs du diagramme deviennent des
colonnes, les compositions deviennent des relations en cascade, et la formule du sujet est
portée par la méthode `calculer_score()` qui refuse toute évaluation incomplète.

![Classe Evaluation : attributs, relations et calcul du score (app/models/evaluation.py, lignes 8 à 52)](../captures/code/evaluation-classe.png)

![Lecture OMS du score et génération du plan (app/models/evaluation.py, lignes 53 à 78)](../captures/code/evaluation-lecture-et-plan.png)

Les deux héritages `Utilisateur` → `Compte` et `Administrateur` → `Compte` sont des héritages
Python classiques, que SQLAlchemy range dans une seule table `compte` grâce à la colonne
discriminante `type`. Chaque sous-classe n'ajoute que ce qui lui est propre :

![Classe Compte, tronc commun des deux rôles (app/models/compte.py, lignes 15 à 62)](../captures/code/compte-classe.png)

![Classe Utilisateur (app/models/utilisateur.py, lignes 17 à 77)](../captures/code/utilisateur-classe.png)

![Classe Administrateur (app/models/utilisateur.py, lignes 78 à 117)](../captures/code/administrateur-classe.png)

Une première version faisait hériter `Administrateur` d'`Utilisateur`. C'était faux : l'administrateur
héritait alors du questionnaire, des résultats et de l'historique, qu'il fallait interdire après coup.
Remonter le tronc commun dans `Compte` supprime la contradiction.

Enfin, le questionnaire officiel est une instance unique construite en mémoire, dont les cinq
questions reprennent mot pour mot la version française du WHO-5 :

![Classes Questionnaire et Question : les cinq questions officielles et la validation (app/models/questionnaire.py, lignes 18 à 62)](../captures/code/questionnaire-classe.png)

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
| `Compte` — `CodeOTP` (association, 1 — 0..1, rôle `code_otp`, «ajout») | un compte a au plus un code de vérification en attente | relation `uselist=False` en cascade, clé étrangère unique ; `CodeOTP.generer()` remplace le code précédent |
| `Utilisateur` ⇢ `ServiceEmail` (dépendance, «ajout») | l'utilisateur fait envoyer son code par le service | `demander_code_otp(service)` reçoit le service en paramètre, comme `generer_plan(service)` |

Seules ces trois dépendances sont dessinées, parce qu'elles expliquent les liens avec les deux services externes. La règle UML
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

`ServiceLLM` et `ServiceEmail` ne sont pas non plus persistés : ce sont des services, construits à partir
de la configuration de l'application (adresse et nom du modèle, délai maximal ; serveur SMTP et expéditeur).

## 3.2 La base de données

La base est relationnelle (SQLite via Flask-SQLAlchemy), créée automatiquement au premier
lancement. Elle comporte cinq tables, dérivées directement des classes persistantes.

| Table | Colonnes | Clés |
|---|---|---|
| `compte` | `id`, `nom`, `prenom`, `email`, `mot_de_passe_hash`, `actif`, `email_verifie`, `type`, `demande_reactivation` (renseignée pour les utilisateurs seulement) | `id` primaire ; `email` unique |
| `code_otp` | `id`, `code_hache`, `expire_le`, `tentatives`, `compte_id` | `compte_id` → `compte.id`, unique ; supprimé avec le compte |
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
- **Le code de vérification n'est jamais stocké en clair** : `code_otp.code_hache` est un hachage PBKDF2-SHA256
  salé, comme le mot de passe ; la ligne est supprimée dès la confirmation ou remplacée à chaque nouvel envoi.
- **Base existante** : `completer_schema()` ajoute au démarrage la colonne `email_verifie` à une base créée avant
  cet ajout (`ALTER TABLE`, valeur vraie pour les comptes existants), `db.create_all()` ne modifiant pas une
  table déjà présente.
- **Suppressions en cascade** : effacer une ligne de `compte` efface ses `evaluation`, leurs
  `reponse`, leur `plan_bien_etre` et son `code_otp`.

## 3.3 Vérification de la correspondance

Le test `tests/test_conformite_uml.py` (dix-huit vérifications) lit le fichier StarUML et le compare
aux classes Python : mêmes onze classes, mêmes attributs (colonnes, constantes, propriétés), mêmes
méthodes avec les mêmes paramètres, rôles d'association présents dans le code, héritages
`Utilisateur` → `Compte` et `Administrateur` → `Compte` (et aucun autre), stéréotype «ajout» sur les membres ajoutés. Il échoue dès qu'un
côté change sans l'autre, et vérifie qu'aucun élément «prévu» (conçu mais pas encore codé) ne subsiste. Au
20 décembre, le diagramme et le code sont **identiques**. Les attributs dérivés
(`/is_active`, `/question`, `/liste_jours`, `/liste_jours_realises`) sont des propriétés Python
calculées, les méthodes soulignées (`creer_compte`, `nettoyer_commentaire`, `depuis_config`) sont
des méthodes de classe ou statiques. À chaque ajout de fonctionnalité, le diagramme a été mis à
jour dans le même commit que le code, et le membre ajouté y porte le stéréotype «ajout».
