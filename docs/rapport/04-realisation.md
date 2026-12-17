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

## 4.3 Installation de l'environnement Python, étape par étape

Toutes les sorties ci-dessous sont celles réellement obtenues sur la machine de développement
(macOS, 17 décembre 2026). Les mêmes commandes fonctionnent sous Linux ; les différences pour
Windows sont indiquées.

**Étape 1 : récupérer le code et vérifier Python** (3.9 ou plus récent).

```
$ git clone https://github.com/halima2406/WellMind-Lab.git
$ cd WellMind-Lab
$ python3 --version
Python 3.9.6
```

**Étape 2 : créer et activer un environnement virtuel**, pour isoler les dépendances du projet.

```
$ python3 -m venv .venv
$ source .venv/bin/activate          # Windows : .venv\Scripts\activate
```

**Étape 3 : installer les dépendances** listées dans `requirements.txt` (Flask ≥ 3.0,
Flask-SQLAlchemy ≥ 3.1, Flask-Login ≥ 0.6, requests ≥ 2.31, pytest ≥ 8.0), puis vérifier les
versions installées.

```
$ pip install -r requirements.txt
$ pip list | grep -i -E "flask|sqlalchemy|login|pytest|requests|werkzeug"
Flask              3.1.3
Flask-Login        0.6.3
Flask-SQLAlchemy   3.1.1
pytest             8.4.2
requests           2.32.5
SQLAlchemy         2.0.59
Werkzeug           3.1.9
```

L'environnement virtuel `.venv/` et la base `wellmind.db` sont exclus du dépôt par le
`.gitignore` : chaque machine crée les siens.

## 4.4 Installation du modèle de langage (Ollama et Qwen3-4B), étape par étape

Le sujet impose un LLM open source exécuté localement. Nous avons retenu **Ollama**, un
logiciel libre qui télécharge, sert et exécute les modèles derrière une API HTTP locale
(port 11434), et le modèle **Qwen3-4B** (`qwen3:4b`), modèle ouvert de 4 milliards de
paramètres publié sous licence Apache 2.0, assez léger pour un ordinateur portable.

**Étape 1 : installer Ollama.** Sur macOS avec Homebrew : `brew install ollama` ; sinon le
programme d'installation de ollama.com (macOS, Windows), ou sous Linux
`curl -fsSL https://ollama.com/install.sh | sh`. Vérification :

```
$ ollama --version
ollama version is 0.40.1
```

**Étape 2 : démarrer le serveur Ollama** (`ollama serve` ; l'application de bureau le fait
automatiquement au démarrage) et vérifier qu'il répond sur le port 11434 :

```
$ ollama serve
$ curl http://localhost:11434/api/version
{"version":"0.40.1"}
```

**Étape 3 : télécharger le modèle** (environ 2,5 Go, une seule fois) :

```
$ ollama pull qwen3:4b
pulling 2d54db2b9bb2: 100% ▕██████████████████▏ 1.5 KB
pulling d18a5cc71b84: 100% ▕██████████████████▏  11 KB
pulling cff3f395ef37: 100% ▕██████████████████▏  120 B
pulling e18a783aae55: 100% ▕██████████████████▏  487 B
verifying sha256 digest
writing manifest
success
```

**Étape 4 : vérifier que le modèle est installé et lire sa fiche.**

```
$ ollama list
NAME        ID              SIZE      MODIFIED
qwen3:4b    359d7dd4bcda    2.5 GB    5 days ago

$ ollama show qwen3:4b
  Model
    architecture        qwen3
    parameters          4.0B
    context length      262144
    embedding length    2560
    quantization        Q4_K_M

  Capabilities
    completion
    tools
    thinking

  Parameters
    temperature       0.6
    top_k             20
    top_p             0.95
    repeat_penalty    1

  License
    Apache License
    Version 2.0, January 2004
```

La fiche confirme les caractéristiques utiles au projet : un modèle de 4 milliards de
paramètres quantifié en 4 bits (Q4_K_M, 2,5 Go en mémoire), une fenêtre de contexte très
large (notre prompt tient en quelques centaines de jetons), et la capacité « thinking », que
nous **désactivons** à chaque appel (`think: false`) pour diviser le temps de réponse par deux
ou trois sans changer la qualité du plan.

**Étape 5 : vérifier depuis l'API, comme le fait l'application.** `ServiceLLM.est_disponible()`
interroge `/api/tags` avant chaque génération et cherche `qwen3:4b` dans la liste :

```
$ curl -s http://localhost:11434/api/tags
{"models":[{"name":"qwen3:4b","size":2497275168,"details":{"family":"qwen3",
"parameter_size":"4.0B","quantization_level":"Q4_K_M"}, ...}]}
```

```python
# app/services/service_llm.py
def est_disponible(self):
    """Vrai si le serveur Ollama répond et connaît le modèle demandé."""
    try:
        reponse = requests.get(f"{self.url}/api/tags", timeout=min(self.delai_max, 3))
        reponse.raise_for_status()
        noms = [m.get("name", "") for m in reponse.json().get("models", [])]
    except (requests.RequestException, ValueError):
        return False
    base = self.modele.split(":")[0]
    return any(nom == self.modele or nom.split(":")[0] == base for nom in noms)
```

**Étape 6 : l'appel de génération.** L'application envoie `POST /api/generate` avec le nom du
modèle, le prompt (partie 6.3), `format: json` (Ollama contraint la réponse à un JSON valide),
`think: false`, et garde le modèle en mémoire trente minutes entre deux questionnaires :

```python
# app/services/service_llm.py
def appeler_modele(self, prompt):
    """Appel HTTP à Ollama (/api/generate) ; retourne le texte brut produit par le modèle."""
    reponse = requests.post(
        f"{self.url}/api/generate",
        json={
            "model": self.modele, "prompt": prompt, "stream": False, "format": "json", "think": False,
            "keep_alive": "30m",  # garde le modèle chargé en mémoire entre deux questionnaires
            "options": {"temperature": self.TEMPERATURE, "num_predict": self.LONGUEUR_MAX},
        },
        timeout=self.delai_max,
    )
    reponse.raise_for_status()
    return reponse.json().get("response", "")
```

Réponse réellement produite par `qwen3:4b` pour un score de 72 avec la note « Reprise de la
marche le soir, ça me fait du bien » (c'est le plan visible sur la capture 07) :

```json
{"explication": "Votre score de 72 sur 100 sur l'indice WHO-5 indique une bienveillance
émotionnelle forte ces deux dernières semaines. Cela montre que vous vivez des moments de
bien-être et de satisfaction dans votre quotidien. Ce score est une belle indication de votre
capacité à profiter de petites actions qui renforcent votre équilibre émotionnel.",
 "jours": ["Jour 1 : Prenez 5 minutes pour une respiration profonde et sereine, comme si vous étiez en plein air.",
  "Jour 2 : Marchez doucement le soir pour renforcer votre énergie et votre humeur.",
  "Jour 3 : Notez trois choses que vous appréciez chaque jour dans un carnet de gratitude.",
  "Jour 4 : Partagez un moment de conversation calme avec un proche pour renforcer votre lien social.",
  "Jour 5 : Allumez une lampe naturelle pour vous aider à dormir plus profondément et réellement.",
  "Jour 6 : Découvrez un coin de nature proche pour un court moment de calme et de connexion avec l'environnement.",
  "Jour 7 : Réduisez vos écrans une heure avant le coucher pour favoriser un sommeil paisible."]}
```

Le modèle a tenu compte de la note (la marche du soir revient au jour 2), vouvoie, écrit en
français et ne nomme ni maladie ni traitement. Mesures sur un MacBook : environ 30 jetons par
seconde, soit 10 à 15 secondes par plan, plus 3 secondes de chargement la première fois. C'est
pourquoi le score s'affiche immédiatement et le plan est généré en arrière-plan (partie 6.1).

**Si Ollama n'est pas lancé ou si le modèle n'est pas téléchargé**, l'application fonctionne
quand même : `est_disponible()` renvoie faux et la réponse de secours est affichée et annoncée
comme telle (partie 6.6). C'est le cas pendant toute la suite de tests, où Ollama est pointé
vers un port fermé.

Les paramètres sont modifiables sans toucher au code, par variables d'environnement :
`OLLAMA_URL` (défaut `http://localhost:11434`), `OLLAMA_MODELE` (défaut `qwen3:4b`),
`OLLAMA_DELAI_MAX` (défaut 120 secondes).

## 4.5 Lancement de l'application

**Étape 1 : créer le premier administrateur.** Il n'existe aucun moyen de devenir
administrateur depuis le site : une commande Flask dédiée crée ce compte, en demandant les
informations au clavier (mot de passe masqué et confirmé).

```
$ flask --app run creer-admin --help
Usage: flask creer-admin [OPTIONS]

  Créer le premier compte administrateur sans passer par l'inscription.

Options:
  --nom TEXT
  --prenom TEXT
  --email TEXT
  --mot-de-passe TEXT
  --help               Show this message and exit.

$ flask --app run creer-admin
Nom: Camara
Prénom: Halima
Adresse e-mail: admin@wellmind.local
Mot de passe:
Repeat for confirmation:
Administrateur créé : Halima Camara (admin@wellmind.local)
```

```python
# app/commandes.py
@click.command("creer-admin")
@click.option("--nom", prompt="Nom")
@click.option("--prenom", prompt="Prénom")
@click.option("--email", prompt="Adresse e-mail")
@click.option("--mot-de-passe", prompt="Mot de passe", hide_input=True, confirmation_prompt=True)
@with_appcontext
def creer_admin(nom, prenom, email, mot_de_passe):
    """Créer le premier compte administrateur sans passer par l'inscription."""
    try:
        admin = Administrateur.creer_compte(nom=nom, prenom=prenom, email=email, mot_de_passe=mot_de_passe)
        click.echo(f"Administrateur créé : {admin.prenom} {admin.nom} ({admin.email})")
    except ValueError as erreur:
        raise click.ClickException(str(erreur))
```

**Étape 2 : lancer le serveur de développement.** La base `wellmind.db` et ses quatre tables
sont créées au premier lancement par `db.create_all()`.

```
$ python run.py
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
Press CTRL+C to quit
```

```
$ sqlite3 instance/wellmind.db ".tables"
compte          evaluation      plan_bien_etre  reponse
```

**Étape 3 : ouvrir http://127.0.0.1:5000** dans un navigateur. Le parcours complet est
illustré dans la section suivante.

## 4.6 L'application, page par page

Les captures ont été réalisées le 17 décembre 2026 avec des comptes fictifs (Marie Dupont,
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

**03. Connexion.** Adresse e-mail et mot de passe ; le message d'erreur est identique que
l'adresse existe ou non. Une session Flask-Login est ouverte pour trente minutes (partie 5.2).

![03. Connexion](../captures/03-connexion.png)

**04. Accueil, utilisatrice connectée.** La barre de navigation donne accès au questionnaire
et à l'historique ; l'accueil rappelle la dernière évaluation et le prochain point conseillé.

![04. Accueil connecté](../captures/04-accueil-connecte.png)

**05. Questionnaire WHO-5.** Les cinq affirmations de l'OMS, mot pour mot, sur une échelle de
0 (jamais) à 5 (tout le temps), avec une barre de progression et une note personnelle
facultative de 300 caractères, transmise au modèle de langage.

![05. Questionnaire](../captures/05-questionnaire.png)

**06. Questionnaire incomplet.** Le navigateur signale la question sans réponse ; si le
formulaire est quand même envoyé (par exemple sans JavaScript), le serveur le refuse avec le
code 400 et un message, car `Questionnaire.valider_reponses()` exige cinq réponses entre 0 et 5.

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

La modélisation (StarUML) a été faite en premier et validée contre le cahier des charges avant
d'écrire la moindre ligne de code ; le code a ensuite été écrit classe par classe en suivant le
diagramme, chaque classe accompagnée de ses tests.
