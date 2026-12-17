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

Dépendances exactes (`requirements.txt`) : Flask ≥ 3.0, Flask-SQLAlchemy ≥ 3.1,
Flask-Login ≥ 0.6, requests ≥ 2.31, pytest ≥ 8.0. Python 3.9 ou plus récent.

## 4.2 Structure de l'application

```
app/
  __init__.py        create_app() : crée l'application, la base, enregistre les pages
  config.py          Config (développement) et TestConfig (tests : base en mémoire, LLM coupé)
  extensions.py      db (SQLAlchemy) et login_manager (Flask-Login)
  models/            Compte, Utilisateur, Administrateur, Questionnaire, Question, Evaluation, Reponse, PlanBienEtre
  services/          ServiceLLM
  routes/            un blueprint par partie : principal, authentification, questionnaire, administration
  templates/         pages HTML (héritent toutes de base.html)
  static/style.css   feuille de style
tests/               un fichier de tests par classe, un par groupe de pages
run.py               python run.py → http://127.0.0.1:5000
```

Le cœur est la fabrique d'application. Elle reçoit une classe de configuration, ce qui permet
aux tests de lancer exactement la même application sur une base en mémoire :

```python
# app/__init__.py
def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    db.init_app(app)
    login_manager.init_app(app)
    from app import models  # enregistre les classes du modèle
    enregistrer_blueprints(app)
    with app.app_context():
        db.create_all()  # crée les tables au premier lancement
    return app
```

La configuration lit les paramètres du LLM dans l'environnement, avec des valeurs par défaut
qui correspondent à une installation standard d'Ollama :

```python
# app/config.py
class Config:
    SECRET_KEY = os.environ.get("WELLMIND_SECRET_KEY", "cle-de-developpement-a-changer")
    SQLALCHEMY_DATABASE_URI = os.environ.get("WELLMIND_DATABASE_URI", "sqlite:///wellmind.db")
    OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
    OLLAMA_MODELE = os.environ.get("OLLAMA_MODELE", "qwen3:4b")
    OLLAMA_DELAI_MAX = int(os.environ.get("OLLAMA_DELAI_MAX", "120"))  # secondes


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    OLLAMA_URL = "http://localhost:1"  # port fermé : la réponse de secours prend le relais
    OLLAMA_DELAI_MAX = 1
```

Chaque page suit le même schéma : la route lit le formulaire, appelle une méthode d'une classe
du modèle, puis affiche un gabarit. La logique n'est jamais dans la route :

```python
# app/routes/questionnaire.py
@bp.route("/questionnaire", methods=["GET", "POST"])
@login_required
def questionnaire():
    if request.method == "POST":
        valeurs = [...]  # lecture des cinq réponses q1..q5 du formulaire
        if not WHO5.valider_reponses(valeurs):
            flash("Veuillez répondre aux cinq questions.", "erreur")
            return render_template("questionnaire.html", questionnaire=WHO5, saisie=request.form), 400
        try:
            evaluation = current_user.repondre_questionnaire(valeurs, request.form.get("commentaire"))
        except ValueError as erreur:  # note personnelle trop longue
            flash(str(erreur), "erreur")
            return render_template("questionnaire.html", questionnaire=WHO5, saisie=request.form), 400
        # Le score s'affiche tout de suite ; le plan est demandé au modèle depuis la page des résultats.
        return redirect(url_for("questionnaire.resultats", id_evaluation=evaluation.id))
    return render_template("questionnaire.html", questionnaire=WHO5, saisie={})
```

## 4.3 Installation de l'environnement Python

```bash
git clone https://github.com/halima2406/WellMind-Lab.git
cd WellMind-Lab
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

L'environnement virtuel `.venv/` et la base `wellmind.db` sont exclus du dépôt par le
`.gitignore` : chaque machine crée les siens.

## 4.4 Installation du modèle de langage

Le sujet impose un LLM open source exécuté localement. Nous avons retenu **Ollama**, qui
télécharge, sert et exécute les modèles derrière une API HTTP locale (port 11434).

1. Installer Ollama : sur macOS avec Homebrew, `brew install ollama` (ou le programme
   d'installation de ollama.com sur macOS, Windows et Linux). Version utilisée : 0.40.1.
2. Démarrer le serveur : `ollama serve` (l'application de bureau le fait automatiquement).
3. Télécharger le modèle demandé par le sujet, Qwen3-4B (environ 2,5 Go) :

   ```bash
   ollama pull qwen3:4b
   ```

4. Vérifier que le serveur répond et connaît le modèle :

   ```bash
   curl http://localhost:11434/api/tags
   ```

   C'est exactement ce que fait `ServiceLLM.est_disponible()` avant chaque génération.

L'application appelle ensuite `POST /api/generate` avec le nom du modèle, le prompt, l'option
`format: json` (Ollama contraint la réponse à un JSON valide) et `think: false` (Qwen3 est un
modèle « raisonnant » ; désactiver cette phase divise le temps de réponse par deux ou trois sans
changer la qualité du plan). Mesures sur un MacBook : le modèle écrit environ 30 jetons par
seconde, soit 10 à 15 secondes par plan avec `qwen3:4b`, auxquelles s'ajoutent 3 secondes de
chargement la première fois (le modèle est ensuite gardé en mémoire 30 minutes). C'est pourquoi
le score s'affiche immédiatement et le plan est généré en arrière-plan (partie 6.1).
Si Ollama n'est pas lancé ou si le modèle n'est pas téléchargé, l'application fonctionne quand
même : la réponse de secours est affichée et annoncée comme telle (détail en partie 6).

## 4.5 Lancement et première utilisation

```bash
source .venv/bin/activate
python run.py
```

Puis ouvrir http://127.0.0.1:5000. La base `wellmind.db` est créée au premier lancement.
Parcours complet : découvrir l'application sur l'accueil (capture 01, avec une démonstration
du questionnaire dont le score se calcule en direct, sans rien enregistrer), créer un compte (02),
se connecter (03), répondre au questionnaire (05), lire le score et le plan (07), retrouver ses
évaluations dans l'historique (08). Un administrateur, lui, arrive sur la gestion des comptes
(09) ; le titulaire d'un compte désactivé est prévenu à la connexion et peut demander sa
réactivation (10). Captures réalisées le 15 et le 16 décembre avec un compte fictif et un plan
réellement produit par `qwen3:4b`.

![Accueil](../captures/01-accueil.png)

![Inscription](../captures/02-inscription.png)

![Questionnaire WHO-5](../captures/05-questionnaire.png)

![Résultats, explication et plan générés par qwen3:4b](../captures/07-resultats-llm.png)

![Historique](../captures/08-historique.png)

![Administration : gestion des comptes](../captures/09-administration.png)

![Connexion d'un compte désactivé : demande de réactivation](../captures/10-connexion-compte-desactive.png)

Pour créer le premier administrateur, une commande dédiée est fournie, `flask creer-admin`
(voir le README) : il n'existe aucun moyen de devenir administrateur depuis le site.

## 4.6 Tests et intégration continue

```bash
python -m pytest -q
```

Au 17 décembre : 160 tests, une cinquantaine de secondes (détail en partie 7). Les tests utilisent `TestConfig` : base SQLite en
mémoire recréée à chaque test, LLM pointé vers un port fermé pour que la réponse de secours
soit exercée, et un faux service pour tester le dialogue avec le modèle sans Ollama. Le fichier
`.github/workflows/tests.yml` lance la même commande sur GitHub à chaque push et à chaque pull
request : la coche verte sur `main` atteste que la version livrée passe tous les tests.

## 4.7 Organisation du travail et du dépôt

Le dépôt GitHub est le livrable. Il a été organisé pour qu'un correcteur retrouve chaque
exigence du sujet :

- **une branche par partie du sujet** (`conception`, `structure`, `authentification`,
  `questionnaire`, `llm`, `extras`, `interface`, `ameliorations`, `administration`, `rapport`),
  chacune fusionnée dans `main` par une pull request relue par l'autre membre ; jamais de commit
  direct sur `main` ;
- **mêmes noms dans l'UML et dans le code**, vérifiés par un test automatique (`tests/test_conformite_uml.py`, partie 3.3)
  et consignés dans `docs/correspondance.md` ;
- **les tests partent avec la fonctionnalité**, dans la même branche ;
- messages de commit en français, à l'infinitif, qui disent ce que la version apporte.

La modélisation (StarUML) a été faite en premier et validée contre le cahier des charges avant
d'écrire la moindre ligne de code ; le code a ensuite été écrit classe par classe en suivant le
diagramme, chaque classe accompagnée de ses tests.
