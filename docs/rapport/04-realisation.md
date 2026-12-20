# 4. Réalisation : environnement, installation et mise en œuvre

Cette partie explique comment l'application a été construite et comment la lancer, de
l'environnement Python au modèle de langage. Toutes les commandes ont été exécutées sur macOS ;
elles sont identiques sous Linux et données pour Windows quand elles diffèrent.

## 4.1 Choix techniques

| Besoin du sujet | Choix | Pourquoi |
|---|---|---|
| Application web en Python, orientée objet | **Flask 3** avec une fabrique d'application (`create_app()`) | léger, laisse les classes métier au premier plan, facile à tester |
| Base de données relationnelle | **SQLite** via **Flask-SQLAlchemy** | aucune installation, un seul fichier, les classes Python deviennent les tables |
| Sessions, protection des pages | **Flask-Login** | gestion éprouvée de la session utilisateur et du décorateur `@login_required` |
| Mots de passe hachés | **Werkzeug** (`generate_password_hash`, PBKDF2-SHA256 salé) | fourni avec Flask, pas de dépendance supplémentaire |
| LLM open source local | **Ollama** servant **Qwen3-4B** (`qwen3:4b`) | demandé par le sujet ; tout tourne sur la machine, aucune donnée ne sort |
| Appels HTTP vers Ollama | **requests** | simple, délai maximal configurable |
| Tests | **Pytest** | demandé par le sujet |
| Intégration continue | **GitHub Actions** | les tests tournent à chaque push et à chaque pull request |
| Captures d'écran | **Playwright** (Chromium) | captures reproductibles de chaque page sur une base de démonstration |

Dépendances exactes (`requirements.txt`) : Flask ≥ 3.0, Flask-SQLAlchemy ≥ 3.1,
Flask-Login ≥ 0.6, requests ≥ 2.31, pytest ≥ 8.0. Python 3.9 ou plus récent.

## 4.2 Structure de l'application

```
app/
  __init__.py        create_app() : crée l'application, la base, enregistre les pages
  config.py          Config (développement) et TestConfig (tests : base en mémoire, LLM coupé)
  extensions.py      db (SQLAlchemy) et login_manager (Flask-Login)
  models/            Compte, Utilisateur, Administrateur, Questionnaire, Question, Evaluation, Reponse, PlanBienEtre, CodeOTP
  services/          ServiceLLM (modèle de langage), ServiceEmail (code de vérification)
  routes/            un blueprint par partie : principal, authentification, questionnaire, administration
  templates/         pages HTML (héritent toutes de base.html)
  static/style.css   feuille de style
tests/               un fichier de tests par classe, un par groupe de pages
run.py               python run.py → http://127.0.0.1:5000
```

Le cœur est la fabrique d'application. Elle reçoit une classe de configuration, ce qui permet
aux tests de lancer exactement la même application sur une base en mémoire :

![La fabrique d'application (app/__init__.py)](../captures/code/create-app.png)

La configuration lit les paramètres du LLM dans l'environnement, avec des valeurs par défaut
qui correspondent à une installation standard d'Ollama :

![Configuration : base, clé secrète, paramètres du LLM lus dans l'environnement (app/config.py)](../captures/code/config.png)

Chaque page suit le même schéma : la route lit le formulaire, appelle une méthode d'une classe
du modèle, puis affiche un gabarit. La logique n'est jamais dans la route :

![La route du questionnaire : lecture du formulaire, appel du modèle, affichage (app/routes/questionnaire.py, lignes 30 à 50)](../captures/code/route-questionnaire.png)

## 4.3 Installation de l'environnement Python, étape par étape

Toutes les captures de cette partie et de la suivante ont été prises dans le Terminal de la
machine de développement (macOS, 17 et 20 décembre 2026) : ce sont les commandes réellement exécutées
et leurs sorties réelles. Les mêmes commandes fonctionnent sous Linux ; sous Windows,
l'activation de l'environnement s'écrit `.venv\Scripts\activate`.

1. **Récupérer le code** : `git clone https://github.com/halima2406/WellMind-Lab.git`, puis se
   placer dans le dossier.
2. **Créer un environnement virtuel** avec `python3 -m venv .venv` et l'activer avec
   `source .venv/bin/activate` (le nom `(.venv)` apparaît alors devant l'invite). Python 3.9 ou
   plus récent suffit.
3. **Installer les dépendances** avec `pip install -r requirements.txt` (Flask ≥ 3.0,
   Flask-SQLAlchemy ≥ 3.1, Flask-Login ≥ 0.6, requests ≥ 2.31, pytest ≥ 8.0), puis vérifier les
   versions installées.

![Étapes 2 et 3 : activation de l'environnement, installation et versions des bibliothèques](../captures/terminal/01-environnement-python.png)

L'environnement virtuel `.venv/` et la base `wellmind.db` sont exclus du dépôt par le
`.gitignore` : chaque machine crée les siens.

## 4.4 Installation du modèle de langage (Ollama et Qwen3-4B), étape par étape

Le sujet impose un LLM open source exécuté localement. Nous avons retenu **Ollama**, un
logiciel libre qui télécharge, sert et exécute les modèles derrière une API HTTP locale
(port 11434), et le modèle **Qwen3-4B** (`qwen3:4b`) : un modèle ouvert de 4 milliards de
paramètres, sous licence Apache 2.0, assez léger pour un ordinateur portable.

1. **Installer Ollama.** Sur macOS nous l'avons installé avec Homebrew (`brew install ollama`) ;
   le programme d'installation de ollama.com existe pour macOS et Windows, et sous Linux
   `curl -fsSL https://ollama.com/install.sh | sh`. `ollama --version` confirme la version
   installée (0.40.1).
2. **Démarrer le serveur** avec `ollama serve` (l'application de bureau le fait automatiquement)
   et vérifier qu'il répond sur le port 11434 : `curl http://localhost:11434/api/version`.
3. **Télécharger le modèle** avec `ollama pull qwen3:4b` (environ 2,5 Go, une seule fois), puis
   vérifier avec `ollama list` qu'il est installé.

![Étapes 1 à 3 : version d'Ollama, serveur en route, téléchargement du modèle, liste des modèles installés](../captures/terminal/02-ollama-installation.png)

4. **Lire la fiche du modèle** avec `ollama show qwen3:4b`. Elle confirme les caractéristiques
   utiles au projet : 4 milliards de paramètres quantifiés en 4 bits (Q4_K_M, 2,5 Go en mémoire),
   une fenêtre de contexte très large (notre prompt tient en quelques centaines de jetons), et
   la capacité « thinking », que nous **désactivons** à chaque appel (`think: false`) pour
   diviser le temps de réponse par deux ou trois sans changer la qualité du plan.

![Étape 4 : la fiche du modèle qwen3:4b](../captures/terminal/03-ollama-fiche-du-modele.png)

5. **Vérifier depuis l'API, comme le fait l'application.** `ServiceLLM.est_disponible()`
   interroge `/api/tags` avant chaque génération et cherche `qwen3:4b` dans la liste des modèles.

![Étape 5 : la réponse de l'API /api/tags, celle que lit est_disponible()](../captures/terminal/10-ollama-api-tags.png)

![La méthode qui vérifie la disponibilité du modèle (app/services/service_llm.py, lignes 92 à 107)](../captures/code/service-est-disponible.png)

6. **Premier appel de génération.** L'application envoie `POST /api/chat` avec le nom du
   modèle, le prompt (partie 6.3), `format: json` (Ollama contraint la réponse à un JSON valide),
   `think: false`, et la consigne de garder le modèle en mémoire trente minutes entre deux
   questionnaires (`_appeler_ollama()` ; en ligne, `_appeler_openai()` parle le format OpenAI de
   l'hébergeur, partie 4.8). La capture montre un appel fait à la main, avec la réponse
   réelle du modèle ; le plan complet produit pour un score de 72 est visible sur la capture 07 de
   la section 4.6.

![Étape 6 : un appel de génération à la main et la réponse du modèle](../captures/terminal/04-ollama-generation.png)

![L'appel HTTP au modèle : format Ollama en local, format OpenAI (Groq) en ligne (app/services/service_llm.py, lignes 144 à 177)](../captures/code/service-appeler-modele.png)

Mesures sur un MacBook : environ 30 jetons par seconde, soit 10 à 15 secondes par plan, plus
3 secondes de chargement la première fois. C'est pourquoi le score s'affiche immédiatement et le
plan est généré en arrière-plan (partie 6.1). **Si Ollama n'est pas lancé ou si le modèle n'est
pas téléchargé**, l'application fonctionne quand même : `est_disponible()` renvoie faux et la
réponse de secours est affichée et annoncée comme telle (partie 6.6). C'est le cas pendant toute
la suite de tests, où Ollama est pointé vers un port fermé.

Les paramètres sont modifiables sans toucher au code, par variables d'environnement :
`OLLAMA_URL` (défaut `http://localhost:11434`), `OLLAMA_MODELE` (défaut `qwen3:4b`),
`OLLAMA_DELAI_MAX` (défaut 120 secondes) et, pour un modèle hébergé en ligne seulement, `OLLAMA_CLE`
(clé API) et `LLM_API` (format de l'API, partie 4.8).

## 4.5 Lancement de l'application

1. **Créer le premier administrateur.** Il n'existe aucun moyen de devenir administrateur depuis
   le site : la commande `flask creer-admin` crée ce compte, en demandant au clavier le nom, le
   prénom, l'adresse e-mail et le mot de passe (masqué et confirmé), ou en les recevant en options
   comme sur la capture. Ici la variable `WELLMIND_DATABASE_URI` désigne une base de
   démonstration.

![Étape 1 : l'aide de la commande, puis la création de l'administrateur](../captures/terminal/05-creer-admin.png)

![La commande dans le code : elle appelle Administrateur.creer_compte() (app/commandes.py)](../captures/code/commandes.png)

2. **Lancer le serveur de développement** avec `python run.py`. La base `wellmind.db` et ses
   cinq tables sont créées au premier lancement par `db.create_all()` ; `completer_schema()` complète
   une base plus ancienne (partie 3.2).

![Étape 2 : démarrage du serveur sur http://127.0.0.1:5000](../captures/terminal/06-lancement.png)

![La base SQLite créée : les cinq tables, et le schéma de la table compte avec email_verifie](../captures/terminal/08-base-de-donnees.png)

3. **Ouvrir http://127.0.0.1:5000** dans un navigateur. Le parcours complet est illustré dans la
   section suivante.

## 4.6 L'application, page par page

Les captures ont été réalisées les 17, 18 et 20 décembre 2026 avec des comptes fictifs (Marie Dupont,
utilisatrice ; Halima Camara, administratrice) et un plan réellement produit par `qwen3:4b`.
Elles suivent l'ordre d'un parcours réel.

**01. Accueil, visiteur.** La page d'accueil présente l'outil et propose une démonstration du
questionnaire : les cinq questions officielles, le score calculé en direct dans le navigateur,
rien n'est enregistré. Elle rappelle le cadre éducatif de l'application.

![01. Accueil](../captures/01-accueil.png)

**02. Inscription.** Nom, prénom, adresse e-mail et mot de passe (huit caractères au moins). Le
bouton « œil » permet de vérifier le mot de passe saisi. Les règles sont vérifiées côté serveur
(partie 5.3) et le mot de passe est haché avant d'être enregistré (partie 5.1).

![02. Inscription](../captures/02-inscription.png)

**02 bis. Vérification de l'adresse e-mail («ajout»).** Dès le compte créé, un code à six chiffres est
envoyé à l'adresse saisie et la page demande de le confirmer : dix minutes de validité, trois essais,
bouton « Renvoyer un code ». Tant que le code n'est pas confirmé, `is_active` est faux et aucune session
ne peut s'ouvrir. Sans serveur e-mail configuré, comme sur cette installation locale, l'encadré affiche le
code à la place de l'envoi (partie 5.2).

![02 bis. Vérification de l'adresse e-mail](../captures/15-verification-email.png)

**03. Connexion.** Adresse e-mail et mot de passe ; le message d'erreur est identique que
l'adresse existe ou non. Une session Flask-Login est ouverte pour trente minutes (partie 5.2).

![03. Connexion](../captures/03-connexion.png)

**04. Accueil, utilisatrice connectée.** La barre de navigation donne accès au questionnaire
et à l'historique ; l'accueil rappelle la dernière évaluation et le prochain point conseillé.

![04. Accueil connecté](../captures/04-accueil-connecte.png)

**05. Questionnaire WHO-5.** Les cinq affirmations de l'OMS, mot pour mot, présentées une par
écran : le numéro en filigrane, la question en grand, les six réponses de l'échelle (5, tout le
temps, à 0, jamais) en lignes, et les flèches pour passer d'une question à l'autre. Dès qu'une
réponse est choisie, la question suivante s'affiche. Le panneau de gauche reprend la consigne
officielle, la liste des étapes (cochées au fur et à mesure, cliquables), l'échelle de réponse et
le rappel du calcul ; la barre du bas indique la progression. La dernière étape propose une note
personnelle facultative de 300 caractères, transmise au modèle de langage. Sans JavaScript, les
cinq questions s'affichent à la suite et le formulaire reste utilisable.

![05. Questionnaire](../captures/05-questionnaire.png)

**06. Questionnaire incomplet.** Si l'on demande le calcul du score alors qu'il manque des
réponses, la page revient à la première question sans réponse et la signale. Si le formulaire est
quand même envoyé (par exemple sans JavaScript), le serveur le refuse avec le code 400 et un
message, car `Questionnaire.valider_reponses()` exige cinq réponses entre 0 et 5.

![06. Questionnaire incomplet](../captures/06-questionnaire-incomplet.png)

**07. Résultats.** Le score (4 × la somme des réponses) s'affiche aussitôt avec la lecture
officielle de l'OMS, la variation par rapport à l'évaluation précédente et le bilan du plan
précédent. À droite, l'explication et le plan de sept jours produits par `qwen3:4b`, la mention
de leur origine, les journées réalisées cochées et l'avertissement éducatif.

![07. Résultats avec le plan généré par qwen3:4b](../captures/07-resultats-llm.png)

**08. Historique.** Toutes les évaluations de la personne, de la plus récente à la plus
ancienne, six par page, avec la courbe d'évolution, le seuil de l'OMS et le taux de réalisation
de chaque plan.

![08. Historique](../captures/08-historique.png)

**09. Administration, gestion des comptes.** L'administratrice voit les compteurs (tous,
actifs, inactifs avec le nombre de demandes de réactivation), la liste paginée par dix et, pour
chaque compte, son rôle, son état, ses évaluations et les actions possibles. Son propre compte
n'a aucune action.

![09. Administration](../captures/09-administration.png)

**10. Recherche d'un compte.** La recherche filtre instantanément sur le nom, le prénom ou
l'adresse e-mail (`Administrateur.lister_comptes(recherche=…)`).

![10. Administration, recherche](../captures/10-administration-recherche.png)

**11. Confirmation avant suppression.** La suppression est définitive : une boîte de dialogue
récapitule ce qui sera effacé (compte, évaluations, plans) et rappelle qu'une désactivation
suffit pour bloquer l'accès en gardant les données.

![11. Confirmation de suppression](../captures/11-administration-confirmation.png)

**12. Ressources d'écoute.** Page publique qui liste des lignes d'écoute réelles ; elle est
aussi proposée sur la page des résultats quand le score est inférieur à 50.

![12. Ressources](../captures/12-ressources.png)

**13. Connexion d'un compte désactivé.** Le titulaire est prévenu clairement et peut demander
sa réactivation depuis l'application ; la demande datée apparaît à l'administrateur (capture 09,
compte Lucas Martin).

![13. Compte désactivé](../captures/13-connexion-compte-desactive.png)

## 4.7 Organisation du travail et du dépôt

Le dépôt GitHub (https://github.com/halima2406/WellMind-Lab, public) est le livrable. Il est
organisé en **trois branches, une par livrable demandé par le sujet** :

| Branche | Contenu |
|---|---|
| `main` | le code source complet, les tests et la documentation (`docs/`) |
| `conception` | la conception UML : le modèle StarUML `WellMind-Lab.mdj` et les images des quatre diagrammes |
| `rapport` | ce rapport, en PDF |

Règles suivies pendant tout le projet :

- **jamais de commit direct sur `main`** : chaque fonctionnalité a été développée sur sa propre
  branche (`conception`, `structure`, `authentification`, `questionnaire`, `llm`, `interface`,
  `administration`…), fusionnée dans `main` par une pull request relue par l'autre membre, puis
  la branche a été supprimée ;
- **mêmes noms dans l'UML et dans le code**, vérifiés par un test automatique
  (`tests/test_conformite_uml.py`, partie 3.3) et consignés dans `docs/correspondance.md` ;
- **les tests partent avec la fonctionnalité**, dans la même branche et la même pull request ;
- **intégration continue** : GitHub Actions lance la suite de tests à chaque push et à chaque
  pull request (partie 7.2) ;
- messages de commit en français, à l'infinitif, qui disent ce que la version apporte.

![Les branches du dépôt et les derniers commits](../captures/terminal/09-git.png)

La modélisation (StarUML) a été faite en premier et validée contre le cahier des charges avant
d'écrire la moindre ligne de code ; le code a ensuite été écrit classe par classe en suivant le
diagramme, chaque classe accompagnée de ses tests.

## 4.8 Mise en ligne (ajout)

Le sujet demande une application locale ; pour épargner les installations à qui l'évalue, nous
l'avons aussi déployée : **https://wellmind-lab.onrender.com**. Le site tourne sur l'offre gratuite
de Render avec gunicorn (fichiers `render.yaml` et `Procfile`), en HTTPS, avec une protection CSRF
par jeton de session ajoutée pour l'occasion (`app/csrf.py`). Trois différences avec le lancement
local ont demandé du travail :

1. **La base de données.** Le disque d'une instance gratuite est effacé à chaque déploiement : une
   base SQLite y perdrait tous les comptes. La base est donc une PostgreSQL hébergée chez Neon,
   désignée par `WELLMIND_DATABASE_URI`. Le code SQLAlchemy est inchangé ; la configuration adapte
   seulement le préfixe de l'URI pour le pilote psycopg (`uri_base_de_donnees()` dans `config.py`).

2. **Le modèle de langage.** Il n'y a pas d'Ollama sur le serveur, et qwen3:4b demande quatre
   gigaoctets de mémoire. Le sujet impose un modèle *open source*, pas un lieu d'exécution : en
   ligne, l'application interroge **gpt-oss-20b**, modèle open source d'OpenAI (licence Apache 2.0)
   hébergé gratuitement par **Groq**. Groq expose le format d'API OpenAI, différent de celui
   d'Ollama : `ServiceLLM` reçoit deux attributs, `cle` (envoyée en `Authorization: Bearer` par
   `_en_tetes()`) et `api` (`ollama` ou `openai`), et `appeler_modele()` délègue à `_appeler_ollama()`
   (`/api/chat`, inchangé) ou à `_appeler_openai()` (`/chat/completions`, réponse contrainte à un
   JSON par `response_format`, raisonnement réduit par `reasoning_effort: low`). `est_disponible()`
   lit la liste des modèles sur `/models` au format OpenAI. Comme sécurité, `_interpreter()` extrait
   l'objet JSON même s'il est entouré de texte. Les variables : `LLM_API=openai`,
   `OLLAMA_URL=https://api.groq.com/openai/v1`, `OLLAMA_MODELE=openai/gpt-oss-20b`, `OLLAMA_CLE`.
   En local, rien ne change : qwen3:4b, format Ollama, sans clé. Mesuré : un plan en une à trois
   secondes, contre dix à quinze en local.

3. **Le premier administrateur.** Sans terminal sur l'hébergeur, `flask creer-admin` n'est pas
   utilisable : au démarrage, l'application crée l'administrateur décrit par
   `WELLMIND_ADMIN_EMAIL`, `WELLMIND_ADMIN_MOT_DE_PASSE`, `WELLMIND_ADMIN_NOM` et
   `WELLMIND_ADMIN_PRENOM` s'il n'existe pas encore (`creer_admin_depuis_config()`). Le cookie de
   session est marqué `Secure` par `WELLMIND_HTTPS=1`.

4. **Le serveur e-mail.** Le code de vérification de l'inscription part par SMTP : `MAIL_HOTE`,
   `MAIL_PORT` (587, STARTTLS), `MAIL_EXPEDITEUR` (aussi identifiant SMTP) et `MAIL_CLE`, par exemple
   le relais gratuit de Brevo (300 e-mails par jour). Sans ces variables, `ServiceEmail.est_configure()`
   est faux et le code est affiché à l'écran : l'application reste utilisable telle quelle.

![Les attributs du service, la configuration et l'en-tête d'authentification (app/services/service_llm.py, lignes 49 à 65)](../captures/code/service-en-tetes.png)

Ces ajouts sont couverts par `tests/test_deploiement.py` (clé envoyée en « Bearer », requête au
format OpenAI et lecture de `/models`, réglages réservés au serveur local, extraction du JSON,
adaptation de l'URI, administrateur créé une seule fois, cookie sécurisé) et le diagramme de
classes marque `cle`, `api`, `_en_tetes()`, `_appeler_ollama()` et `_appeler_openai()` du stéréotype
«ajout». Limite de l'offre gratuite : l'instance se met en veille après quinze minutes sans visite,
et la première page met alors environ une minute à s'afficher.

