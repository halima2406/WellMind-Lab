# 4. Réalisation : choix techniques, installation, application

## 4.1 Choix techniques

| Besoin | Choix | Pourquoi |
|---|---|---|
| Web Python orienté objet | **Flask 3**, fabrique `create_app()` | léger, classes métier au premier plan, testable |
| Base relationnelle | **Flask-SQLAlchemy** : SQLite en local, PostgreSQL en ligne | classes = tables, cascades, changement de base par une variable |
| Sessions | **Flask-Login** | cookie signé, `@login_required`, `is_active` |
| Hachage | **Werkzeug** PBKDF2-SHA256 salé | fourni avec Flask |
| LLM | **Ollama** + **Qwen3-4B** en local ; **Groq** + **gpt-oss-20b** en ligne | open source ; deux formats d'API dans `ServiceLLM` |
| HTTP | **requests** | délai maximal configurable |
| E-mail «ajout» | **smtplib** STARTTLS | bibliothèque standard |
| Tests, CI | **Pytest**, **GitHub Actions** | 208 tests à chaque push |
| Serveur en ligne | **gunicorn** sur **Render** | partie 7 |

`requirements.txt` : Flask ≥ 3.0, Flask-SQLAlchemy ≥ 3.1, Flask-Login ≥ 0.6, requests ≥ 2.31, pytest ≥ 8.0,
gunicorn ≥ 22.0, psycopg[binary] ≥ 3.1. Python ≥ 3.9.

## 4.2 Structure

```
app/
  __init__.py        create_app() : application, base, completer_schema(), creer_admin_depuis_config(), pages
  config.py          Config (variables d'environnement) et TestConfig (base en mémoire, LLM coupé, pas de SMTP)
  csrf.py            jeton CSRF sur chaque POST
  commandes.py       flask creer-admin, completer_schema(), creer_admin_depuis_config()
  models/            Compte, Utilisateur, Administrateur, Questionnaire, Question, Evaluation, Reponse, PlanBienEtre, CodeOTP
  services/          ServiceLLM, ServiceEmail
  routes/            principal, authentification, questionnaire, administration (aucune logique métier)
  templates/, static/style.css
tests/               15 fichiers, 208 tests
render.yaml, Procfile, run.py, requirements.txt, .github/workflows/tests.yml
```

![La fabrique d'application (app/__init__.py)](../captures/code/create-app.png)

Règle : la route lit le formulaire, appelle une méthode du modèle, affiche un gabarit. La validation,
le calcul et les contrôles d'accès vivent dans les classes.

## 4.3 Installation locale

```
git clone https://github.com/halima2406/WellMind-Lab.git && cd WellMind-Lab
python3 -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
brew install ollama            # ou ollama.com ; Linux : curl -fsSL https://ollama.com/install.sh | sh
ollama serve && ollama pull qwen3:4b                      # 2,5 Go, une fois ; API sur le port 11434
flask --app run creer-admin    # premier administrateur (nom, prénom, e-mail, mot de passe)
python run.py                  # http://127.0.0.1:5000 ; base et tables créées au premier lancement
python -m pytest -q            # 208 tests, sans Ollama ni SMTP
```

![Ollama : version, serveur, téléchargement et liste des modèles](../captures/terminal/02-ollama-installation.png)

![Un appel de génération à la main et la réponse réelle de qwen3:4b](../captures/terminal/04-ollama-generation.png)

Variables locales (toutes facultatives) : `OLLAMA_URL` (`http://localhost:11434`), `OLLAMA_MODELE` (`qwen3:4b`),
`OLLAMA_DELAI_MAX` (120 s), `WELLMIND_DATABASE_URI` (`sqlite:///wellmind.db`), `WELLMIND_SECRET_KEY`.
Sans Ollama, `est_disponible()` renvoie faux et la réponse de secours s'affiche, annoncée comme telle.

## 4.4 Qwen3-4B

`ollama show qwen3:4b` : 4 milliards de paramètres, quantification Q4_K_M (2,5 Go), licence Apache 2.0,
mode « thinking » désactivé à chaque appel (`think: false`, deux à trois fois plus rapide). Mesuré sur un
MacBook : ~30 jetons/s, 10 à 15 s par plan, d'où le score immédiat et le plan généré en arrière-plan.

## 4.5 L'application page par page

Captures des 17, 18 et 20 décembre 2026, comptes fictifs, plan réellement produit par qwen3:4b.

**Inscription** : nom, prénom, e-mail, mot de passe ≥ 8 caractères, validés côté serveur, mot de passe haché.

![02. Inscription](../captures/02-inscription.png)

**Vérification de l'adresse e-mail («ajout»)** : code à six chiffres, dix minutes, trois essais, renvoi. Sans
serveur SMTP (installation locale), l'encadré affiche le code. Aucune session avant confirmation.

![02 bis. Vérification de l'adresse e-mail](../captures/15-verification-email.png)

**Questionnaire WHO-5** : les cinq affirmations officielles, une par écran, échelle 0 à 5, note personnelle
facultative (300 caractères). Serveur : `valider_reponses()` exige cinq valeurs entre 0 et 5, sinon 400.

![05. Questionnaire](../captures/05-questionnaire.png)

**Résultats** : score = 4 × somme, lecture OMS, variation, puis explication et plan sur sept jours du modèle,
origine affichée, journées cochables, avertissement éducatif.

![07. Résultats avec le plan généré par qwen3:4b](../captures/07-resultats-llm.png)

**Historique** : évaluations paginées, courbe, seuil OMS à 50, taux de réalisation des plans, rappel `.ics`.

![08. Historique](../captures/08-historique.png)

**Administration** : compteurs, filtres, recherche, pagination, désactiver / réactiver / supprimer avec
confirmation détaillée ; demandes de réactivation datées.

![09. Administration](../captures/09-administration.png)

**Compte désactivé** : le titulaire (mot de passe correct) est prévenu et peut demander la réactivation ;
sinon message générique.

![13. Compte désactivé](../captures/13-connexion-compte-desactive.png)

## 4.6 Dépôt et livrables

| Branche | Contenu |
|---|---|
| `main` | code, tests, `docs/` (conception, captures, rapport, correspondance) |
| `conception` | modèle StarUML et images des quatre diagrammes |
| `rapport` | ce rapport en PDF |

Jamais de commit direct sur `main` : une branche par fonctionnalité, pull request relue, tests dans la
même PR, CI verte avant fusion, messages de commit en français à l'infinitif.
