# 3. Diagramme de classes et base de données

## 3.1 Diagramme de classes

![Diagramme de classes](../conception/images/diagramme-de-classes.png)

Onze classes : neuf pour le sujet, deux en «ajout» (`CodeOTP`, `ServiceEmail`). Chaque classe, attribut et
méthode porte le même nom dans StarUML et en Python ; un test le vérifie (partie 3.3).

| Classe | Rôle | Fichier |
|---|---|---|
| `Compte` (abstraite) | identité, mot de passe haché, connexion, état actif, `email_verifie` | `app/models/compte.py` |
| `Utilisateur` | hérite de `Compte` ; questionnaire, résultats, historique, OTP, réactivation | `app/models/utilisateur.py` |
| `Administrateur` | hérite de `Compte` ; gestion des comptes, aucune donnée de bien-être | `app/models/utilisateur.py` |
| `Questionnaire`, `Question` | WHO-5 officiel en mémoire : consigne, cinq questions, validation | `app/models/questionnaire.py` |
| `Evaluation`, `Reponse` | une passation : date, cinq réponses, score, note, plan | `app/models/evaluation.py` |
| `PlanBienEtre` | explication, sept journées (JSON), journées réalisées, `genere_par_llm` | `app/models/plan.py` |
| `ServiceLLM` | prompt, appel du modèle (Ollama ou OpenAI/Groq), filtres, secours | `app/services/service_llm.py` |
| `CodeOTP` «ajout» | code haché, expiration, essais | `app/models/code_otp.py` |
| `ServiceEmail` «ajout» | envoi du code : API Brevo, repli SMTP ; journal sans configuration | `app/services/service_email.py` |

**Membres principaux** (les «ajout» sont marqués sur le diagramme) :

- `Compte` : `creer_compte()` (statique, validation des saisies), `definir_mot_de_passe()`, `verifier_mot_de_passe()`,
  `se_connecter()`, `se_deconnecter()`, `/is_active = actif and email_verifie`.
- `Utilisateur` : `repondre_questionnaire(valeurs, commentaire)`, `consulter_resultat(id)`, `consulter_historique()`,
  `demander_code_otp(service)`, `confirmer_email(code)`, `demander_reactivation()`.
- `Administrateur` : `lister_comptes(actif, recherche)`, `desactiver_compte()`, `reactiver_compte()`, `supprimer_compte()`.
- `Evaluation` : `COEFFICIENT = 4`, `SEUIL_OMS = 50`, `VARIATION_NOTABLE = 10`, `INTERVALLE_JOURS = 14` ;
  `calculer_score()`, `lecture_score()`, `generer_plan(service)`, `nettoyer_commentaire()`.
- `ServiceLLM` : `modele`, `url`, `delai_max`, `cle`, `api` ; `generer_plan(score, commentaire)`, `est_disponible()`,
  `construire_prompt()`, `appeler_modele()` → `_appeler_ollama()` / `_appeler_openai()`, `_interpreter()`,
  `contient_recommandation_medicale()`, `reponse_de_secours()`, `depuis_config()`.
- `CodeOTP` : `LONGUEUR = 6`, `VALIDITE_MINUTES = 10`, `NB_ESSAIS_MAX = 3` ; `generer(compte)`, `verifier(code)`, `est_expire()`.
- `ServiceEmail` : `hote`, `port = 587`, `expediteur`, `cle`, `utilisateur`, `SUJET`, `BREVO_API_URL` ; `envoyer_code(email, code)`,
  `est_configure()`, `depuis_config()`, `_corps()`, `_envoyer_api()`, `_envoyer_smtp()` (privées).

![Classe Evaluation : attributs, relations et calcul du score (app/models/evaluation.py, lignes 8 à 52)](../captures/code/evaluation-classe.png)

![Lecture OMS du score et génération du plan (app/models/evaluation.py, lignes 53 à 78)](../captures/code/evaluation-lecture-et-plan.png)

Les deux héritages vers `Compte` sont des héritages Python classiques, rangés par SQLAlchemy dans une seule
table `compte` grâce à la colonne discriminante `type` ; chaque sous-classe n'ajoute que ce qui lui est propre.

![Classe Compte, tronc commun des deux rôles (app/models/compte.py, lignes 15 à 62)](../captures/code/compte-classe.png)

![Classe Utilisateur (app/models/utilisateur.py, lignes 17 à 77)](../captures/code/utilisateur-classe.png)

![Classe Administrateur (app/models/utilisateur.py, lignes 78 à 117)](../captures/code/administrateur-classe.png)

![Classes Questionnaire et Question : les cinq questions officielles et la validation (app/models/questionnaire.py, lignes 18 à 62)](../captures/code/questionnaire-classe.png)

| Relation | Lecture | Code |
|---|---|---|
| `Utilisateur`, `Administrateur` → `Compte` | généralisations ; aucun n'hérite de l'autre | héritage à table unique, colonne `type` |
| `Utilisateur` ◆— `Evaluation` (1 — 0..\*) | composition | `cascade="all, delete-orphan"` |
| `Evaluation` ◆— `Reponse` (1 — 5) | exactement cinq réponses | `calculer_score()` refuse sinon |
| `Evaluation` ◆— `PlanBienEtre` (1 — 1) | chaque évaluation a son plan ; le secours le garantit | `uselist=False`, clé étrangère unique |
| `Questionnaire` ◆— `Question` (1 — 5) | WHO-5 en mémoire, instance unique `WHO5` | non persisté |
| `Reponse` — `Question` (0..\* — 1) | la réponse garde `numero_question` | pas de table question |
| `Compte` — `CodeOTP` (1 — 0..1) «ajout» | au plus un code en attente | `uselist=False`, cascade ; `generer()` remplace |
| `Evaluation` ⇢ `ServiceLLM`, `ServiceLLM` ⇢ `PlanBienEtre`, `Utilisateur` ⇢ `ServiceEmail` | dépendances vers les services | service passé en paramètre |

`Questionnaire` et `Question` ne sont pas persistées : le WHO-5 est officiel, figé, identique pour tous, il vit
en mémoire (instance `WHO5`). `ServiceLLM` et `ServiceEmail` sont des services construits depuis la configuration.
Les compositions (losange plein) traduisent l'exigence de protection des données : supprimer un compte efface
tout ce qui lui appartient (`test_supprimer_un_utilisateur_supprime_ses_evaluations`).

## 3.2 Base de données

SQLite via Flask-SQLAlchemy en local, PostgreSQL en ligne (partie 7), même code. Cinq tables créées par
`db.create_all()` ; `completer_schema()` ajoute `email_verifie` à une base antérieure (`ALTER TABLE`).

| Table | Colonnes | Clés |
|---|---|---|
| `compte` | `id`, `nom`, `prenom`, `email`, `mot_de_passe_hash`, `actif`, `email_verifie`, `type`, `demande_reactivation` | `email` unique |
| `code_otp` | `id`, `code_hache`, `expire_le`, `tentatives`, `compte_id` | `compte_id` → `compte.id`, unique |
| `evaluation` | `id`, `date`, `score`, `commentaire`, `utilisateur_id` | `utilisateur_id` → `compte.id` |
| `reponse` | `id`, `valeur`, `numero_question`, `evaluation_id` | `evaluation_id` → `evaluation.id` |
| `plan_bien_etre` | `id`, `explication`, `jours` (JSON), `genere_par_llm`, `jours_realises` (JSON), `evaluation_id` | `evaluation_id` unique |

Choix : héritage à table unique (l'administrateur n'a aucune colonne propre) ; `reponse` garde le numéro de la
question, pas une clé étrangère, puisque le questionnaire n'est pas en base ; les sept jours du plan et les journées
cochées sont des colonnes texte JSON, lues d'un bloc ; ni le mot de passe ni le code OTP ne sont en clair
(PBKDF2-SHA256 salé). Suppression d'un `compte` : cascade sur `evaluation`, `reponse`, `plan_bien_etre`, `code_otp`.
En ligne, la même déclaration SQLAlchemy crée les mêmes tables dans PostgreSQL.

![Les cinq tables et le schéma de compte (sqlite3)](../captures/terminal/08-base-de-donnees.png)

## 3.3 Conformité UML ↔ code

`tests/test_conformite_uml.py` (18 vérifications) lit le fichier `.mdj` et le compare aux classes Python :
mêmes onze classes, attributs, méthodes et paramètres, rôles d'association, deux héritages vers `Compte`
seulement, stéréotype «ajout» sur les membres ajoutés, aucun élément «prévu» restant. Il échoue dès qu'un côté
change sans l'autre : le diagramme a été mis à jour dans le même commit que chaque évolution du code.
