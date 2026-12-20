# 4. Réalisation : choix techniques, version locale, application

## 4.1 Choix techniques

| Besoin | Choix | Pourquoi |
|---|---|---|
| Web Python orienté objet | **Flask 3**, fabrique `create_app()` | léger, classes métier au premier plan, testable |
| Base relationnelle | **Flask-SQLAlchemy** : SQLite en local, PostgreSQL en ligne | classes = tables, cascades, changement de base par une variable |
| Sessions | **Flask-Login** | cookie signé, `@login_required`, `is_active` |
| Hachage | **Werkzeug** PBKDF2-SHA256 salé | fourni avec Flask |
| LLM | **Ollama** + **Qwen3-4B** en local ; **Groq** + **gpt-oss-20b** en ligne | open source ; deux formats d'API dans `ServiceLLM` |
| HTTP | **requests** | délai maximal configurable |
| E-mail «ajout» | **requests** (API Brevo) et **smtplib** | bibliothèque standard pour le repli SMTP |
| Tests, CI | **Pytest**, **GitHub Actions** | 208 tests à chaque push |
| Serveur en ligne | **gunicorn** sur **Render** | partie 7 |
| Captures d'écran | **Playwright** (Chromium) | captures reproductibles sur une base de démonstration |

`requirements.txt` : Flask ≥ 3.0, Flask-SQLAlchemy ≥ 3.1, Flask-Login ≥ 0.6, requests ≥ 2.31, pytest ≥ 8.0,
gunicorn ≥ 22.0, psycopg[binary] ≥ 3.1. Python ≥ 3.9.

## 4.2 Structure

```
app/
  __init__.py        create_app() : application, base, completer_schema(), comptes admin et démo, pages
  config.py          Config (variables d'environnement) et TestConfig (base en mémoire, LLM coupé, pas d'e-mail)
  csrf.py            jeton CSRF sur chaque POST
  commandes.py       flask creer-admin, completer_schema(), creer_admin_depuis_config(), creer_demo_depuis_config()
  models/            Compte, Utilisateur, Administrateur, Questionnaire, Question, Evaluation, Reponse, PlanBienEtre, CodeOTP
  services/          ServiceLLM, ServiceEmail
  routes/            principal, authentification, questionnaire, administration (aucune logique métier)
  templates/, static/style.css
tests/               15 fichiers, 208 tests
render.yaml, Procfile, run.py, requirements.txt, .github/workflows/tests.yml
```

La fabrique reçoit une classe de configuration : les tests lancent exactement la même application sur une
base en mémoire.

![La fabrique d'application (app/__init__.py)](../captures/code/create-app.png)

![Configuration : base, clé secrète, modèle, e-mail, tout lu dans l'environnement (app/config.py)](../captures/code/config.png)

Règle : la route lit le formulaire, appelle une méthode du modèle, affiche un gabarit. Validation, calcul
et contrôles d'accès vivent dans les classes.

![La route du questionnaire : lecture du formulaire, appel du modèle, affichage (app/routes/questionnaire.py, lignes 30 à 50)](../captures/code/route-questionnaire.png)

## 4.3 Version locale : installation de l'environnement Python

Commandes réellement exécutées sur macOS ; identiques sous Linux, `.venv\Scripts\activate` sous Windows.

```
git clone https://github.com/halima2406/WellMind-Lab.git && cd WellMind-Lab
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

![Activation de l'environnement, installation et versions des bibliothèques](../captures/terminal/01-environnement-python.png)

## 4.4 Version locale : installation du modèle de langage

**Ollama** sert les modèles derrière une API HTTP locale (port 11434). **Qwen3-4B** (`qwen3:4b`) :
4 milliards de paramètres, quantification Q4_K_M (2,5 Go), licence Apache 2.0.

```
brew install ollama            # ou ollama.com ; Linux : curl -fsSL https://ollama.com/install.sh | sh
ollama serve                   # l'application de bureau le fait automatiquement
ollama pull qwen3:4b           # 2,5 Go, une seule fois
ollama list ; ollama show qwen3:4b
```

![Version d'Ollama, serveur en route, téléchargement et liste des modèles](../captures/terminal/02-ollama-installation.png)

![La fiche du modèle qwen3:4b](../captures/terminal/03-ollama-fiche-du-modele.png)

`ServiceLLM.est_disponible()` interroge `/api/tags` avant chaque génération ; l'appel de génération passe
par `/api/chat` avec `format: json` et `think: false` (le mode « thinking » de Qwen3 est coupé : deux à
trois fois plus rapide, même qualité de plan).

![La méthode qui vérifie la disponibilité du modèle (app/services/service_llm.py, lignes 92 à 107)](../captures/code/service-est-disponible.png)

![Un appel de génération à la main et la réponse réelle du modèle](../captures/terminal/04-ollama-generation.png)

Mesuré sur un MacBook : ~30 jetons/s, 10 à 15 s par plan, 3 s de chargement la première fois ; d'où le
score immédiat et le plan généré en arrière-plan (partie 6.1). Sans Ollama, `est_disponible()` renvoie faux
et la réponse de secours s'affiche, annoncée comme telle.

Variables locales, toutes facultatives : `OLLAMA_URL` (`http://localhost:11434`), `OLLAMA_MODELE`
(`qwen3:4b`), `OLLAMA_DELAI_MAX` (120 s), `WELLMIND_DATABASE_URI` (`sqlite:///wellmind.db`).

## 4.5 Version locale : lancement

```
flask --app run creer-admin    # premier administrateur : nom, prénom, e-mail, mot de passe (masqué, confirmé)
python run.py                  # http://127.0.0.1:5000 ; base et cinq tables créées au premier lancement
python -m pytest -q            # 208 tests, sans Ollama ni serveur e-mail
```

![L'aide de la commande, puis la création de l'administrateur](../captures/terminal/05-creer-admin.png)

![La commande dans le code : elle appelle Administrateur.creer_compte() (app/commandes.py)](../captures/code/commandes.png)

![Démarrage du serveur sur http://127.0.0.1:5000](../captures/terminal/06-lancement.png)

Il n'existe aucun moyen de devenir administrateur depuis le site. En local, le code de vérification de
l'inscription est affiché à l'écran : aucune boîte mail n'est nécessaire.

## 4.6 L'application page par page

Captures prises sur la **version en ligne** (https://wellmind-lab.onrender.com) : compte utilisateur
réel de Halima (cinq évaluations), compte administrateur `admin@wellmind-lab.fr`, compte jetable
« Jean Martin » pour l'inscription et la désactivation ; plan réellement produit par gpt-oss-20b. La
version locale affiche les mêmes pages avec Qwen3-4B.

**01. Accueil, visiteur.** Présentation, démonstration du questionnaire (score calculé dans le navigateur,
rien d'enregistré), rappel du cadre éducatif.

![01. Accueil](../captures/01-accueil.png)

**02. Inscription.** Nom, prénom, e-mail, mot de passe ≥ 8 caractères (bouton « œil »), validés côté
serveur, mot de passe haché. Le formulaire est rempli avec les identifiants du compte de démonstration
(tableau de la partie 1.3).

![02. Inscription](../captures/02-inscription.png)

**02 bis. Vérification de l'adresse e-mail («ajout»).** Code à six chiffres, dix minutes, trois essais,
renvoi. En ligne (capture), le code arrive par e-mail via Brevo ; en local, un encadré l'affiche à l'écran.
Aucune session avant confirmation.

![02 bis. Vérification de l'adresse e-mail](../captures/15-verification-email.png)

**03. Connexion.** Ici avec l'identifiant administrateur fourni au correcteur. Message identique que
l'adresse existe ou non ; session de trente minutes.

![03. Connexion](../captures/03-connexion.png)

**04. Accueil connecté.** Dernière évaluation, prochain point conseillé, menu selon le rôle.

![04. Accueil connecté](../captures/04-accueil-connecte.png)

**05. Questionnaire WHO-5.** Les cinq affirmations officielles, une par écran, échelle 0 à 5, progression,
note personnelle facultative (300 caractères). Sans JavaScript, les cinq questions s'affichent à la suite.

![05. Questionnaire](../captures/05-questionnaire.png)

**06. Questionnaire incomplet.** Retour à la première question sans réponse ; un envoi forcé reçoit 400
(`valider_reponses()` exige cinq valeurs entre 0 et 5).

![06. Questionnaire incomplet](../captures/06-questionnaire-incomplet.png)

**07. Résultats.** Score = 4 × somme, lecture OMS, variation, bilan du plan précédent ; explication et plan
sur sept jours du modèle, origine affichée, journées cochables, avertissement éducatif.

![07. Résultats avec le plan généré par gpt-oss-20b (version en ligne)](../captures/07-resultats-llm.png)

**08. Historique.** Évaluations paginées, courbe, seuil OMS à 50, écart notable, taux de réalisation des plans,
rappel `.ics`.

![08. Historique](../captures/08-historique.png)

**09 à 11. Administration.** Compteurs, filtres, recherche instantanée (ici « dupont »), pagination par dix,
désactiver / réactiver / supprimer avec confirmation détaillée (compte, évaluations, plans effacés) ; demandes
de réactivation datées.

![09. Administration](../captures/09-administration.png)

![10. Recherche d'un compte](../captures/10-administration-recherche.png)

![11. Confirmation avant suppression](../captures/11-administration-confirmation.png)

**12. Ressources d'écoute.** Page publique, aussi proposée sur les résultats quand le score est inférieur à 50.

![12. Ressources](../captures/12-ressources.png)

**13. Compte désactivé.** Le titulaire (mot de passe correct) est prévenu et sa demande de réactivation est
datée ; sinon message générique.

![13. Compte désactivé](../captures/13-connexion-compte-desactive.png)

## 4.7 Dépôt et livrables

| Branche | Contenu |
|---|---|
| `main` | code, tests, `docs/` (conception, captures, rapport, correspondance) |
| `conception` | modèle StarUML et images des quatre diagrammes |
| `rapport` | ce rapport en PDF |

Une branche par fonctionnalité, pull request relue, tests dans la même PR, CI verte avant fusion,
messages de commit en français à l'infinitif.

![Les branches du dépôt et les derniers commits](../captures/terminal/09-git.png)

