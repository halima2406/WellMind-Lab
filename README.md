# WellMind-Lab

Application web de bien-être psychologique réalisée pour le TP2 du cours
*Système de santé* (Master 1, Université Marie et Louis Pasteur, UFR Sciences de la santé).

L'utilisateur crée un compte, répond au questionnaire **WHO-5** de l'OMS, obtient
un score de bien-être sur 100, puis un plan pédagogique de bien-être sur sept jours
généré par un modèle de langage open source (Qwen3-4B via Ollama). Il peut consulter
l'historique de ses évaluations. Un administrateur gère les comptes.

> **Avertissement** : application réalisée uniquement à des fins éducatives, avec des
> données fictives. Elle n'établit aucun diagnostic et ne propose aucun traitement médical.

## Livrables

Le dépôt est organisé en trois branches, une par livrable demandé par le sujet :

| Branche | Contenu |
|---|---|
| [`main`](https://github.com/halima2406/WellMind-Lab/tree/main) | **le code source** complet : application Flask orientée objet, tests Pytest, et toute la documentation dans `docs/` |
| [`conception`](https://github.com/halima2406/WellMind-Lab/tree/conception) | **la conception UML** : modèle StarUML `WellMind-Lab.mdj`, images des quatre diagrammes et documentation de l'architecture |
| [`rapport`](https://github.com/halima2406/WellMind-Lab/tree/rapport) | **le rapport technique** : un seul fichier, `rapport.pdf` (ses sources Markdown et les captures restent dans `docs/` sur `main`) |

Les branches `conception` et `rapport` sont des extraits de `main`, republiés par `docs/livrables/publier.sh`
à chaque version. Dans `main`, les mêmes éléments sont dans [`docs/conception/`](docs/conception/),
[`docs/rapport/rapport.pdf`](docs/rapport/rapport.pdf), [`docs/captures/`](docs/captures/),
[`docs/correspondance.md`](docs/correspondance.md) et [`docs/sujet/`](docs/sujet/).

## Équipe

- Halima Lena Camara
- Joseph Auryl Akakpo

## Organisation du dépôt

```
app/                 code de l'application (Python, programmation orientée objet, Flask)
  models/            une classe du diagramme UML = une classe Python, même nom
  services/          ServiceLLM : appel à Ollama, réponse de secours, filtre médical
  routes/            pages : inscription, connexion, questionnaire, résultats, historique, administration
  templates/         pages HTML
  static/            feuilles de style
tests/               tests Pytest, un fichier par classe
docs/
  sujet/             énoncé du TP
  conception/        modèle StarUML (WellMind-Lab.mdj) et images des diagrammes
  rapport/           rapport final (PDF)
  correspondance.md  tableau de correspondance sujet → UML → code → tests
```

## Branches

| Branche | Partie du sujet |
|---|---|
| `main` | version stable, livrable |
| `conception` | diagrammes UML |
| `structure` | squelette de l'application, base de données, README |
| `authentification` | inscription, connexion, sessions, hachage, validation des saisies |
| `questionnaire` | WHO-5, score, résultats, historique |
| `llm` | plan sur 7 jours, réponse de secours, limites médicales |
| `administration` | gestion des comptes |
| `rapport` | rapport final |

Chaque branche est fusionnée dans `main` par une pull request relue par l'autre membre.

## Installation

```bash
git clone https://github.com/halima2406/WellMind-Lab.git
cd WellMind-Lab
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

### E-mail de vérification à l'inscription (facultatif, ajout)

À l'inscription, un code à six chiffres est envoyé à l'adresse saisie ; le compte n'est utilisable qu'une fois
le code confirmé (dix minutes, trois essais). L'envoi passe par un serveur SMTP décrit par `MAIL_HOTE`,
`MAIL_PORT` (défaut 587), `MAIL_EXPEDITEUR` (sert aussi d'identifiant SMTP) et `MAIL_CLE` (mot de passe ou clé
SMTP). **Sans `MAIL_HOTE`, rien n'est envoyé** : le code est écrit dans le terminal et affiché sur la page,
pour que l'inscription reste possible en local sans boîte mail.

### Modèle de langage (facultatif pour lancer l'application)

```bash
# installer Ollama : https://ollama.com
ollama pull qwen3:4b
```

Si Ollama n'est pas disponible, l'application fournit une réponse de secours.

Variables d'environnement du modèle : `OLLAMA_URL` (défaut `http://localhost:11434`), `OLLAMA_MODELE`
(défaut `qwen3:4b`), `OLLAMA_DELAI_MAX` (défaut 120 s) et, uniquement pour un modèle hébergé en ligne
(voir « Mise en ligne »), `OLLAMA_CLE` (clé API) et `LLM_API` (`ollama` par défaut, ou `openai`).

## Lancement

```bash
source .venv/bin/activate
python run.py
```

L'application répond sur http://127.0.0.1:5000. La base SQLite `instance/wellmind.db` est créée
automatiquement au premier lancement.

**Base locale déjà existante** : les tables sont créées, mais pas modifiées, par l'application.
Après une mise à jour qui ajoute une colonne, le plus simple est de supprimer sa base de test
(`rm instance/wellmind.db`, elle sera recréée vide). Pour la garder, ajouter les colonnes à la main :

```bash
sqlite3 instance/wellmind.db "ALTER TABLE plan_bien_etre ADD COLUMN jours_realises TEXT NOT NULL DEFAULT '[]';"
sqlite3 instance/wellmind.db "ALTER TABLE evaluation ADD COLUMN commentaire VARCHAR(300);"
sqlite3 instance/wellmind.db "ALTER TABLE utilisateur ADD COLUMN demande_reactivation DATETIME;"
sqlite3 instance/wellmind.db "DROP TABLE IF EXISTS compte; ALTER TABLE utilisateur RENAME TO compte;"  # la table des comptes s'appelle désormais compte ; sinon, supprimer instance/wellmind.db et recréer les comptes
```

**Sessions** : le cookie de session est `HttpOnly`, `SameSite=Lax` et expire après trente minutes
sans activité. Les pages vues en étant connecté ne sont pas gardées en cache par le navigateur.

### Créer un compte administrateur

```bash
flask creer-admin
```

La commande demande un nom, un prénom, une adresse e-mail et un mot de passe,
puis crée un compte administrateur sans passer par la page d'inscription.
Il n'existe aucun moyen de devenir administrateur depuis le site.

## Mise en ligne (ajout)

Le site est déployé sur Render : https://wellmind-lab.onrender.com. Le fichier `render.yaml` décrit
le service (gunicorn) et ses variables ; `Procfile` sert aux hébergeurs qui le lisent. Trois points
distinguent la mise en ligne du lancement local :

| Besoin | En local | En ligne |
|---|---|---|
| Base de données | SQLite `instance/wellmind.db` | PostgreSQL (Neon, gratuit) : `WELLMIND_DATABASE_URI=postgresql://…?sslmode=require`. Sans cette variable, Render utilise une base SQLite **effacée à chaque déploiement**. |
| Modèle de langage | Ollama et `qwen3:4b` sur la machine | Un modèle **open source hébergé** chez Groq (offre gratuite, format d'API OpenAI) : `LLM_API=openai`, `OLLAMA_URL=https://api.groq.com/openai/v1`, `OLLAMA_MODELE=openai/gpt-oss-20b`, `OLLAMA_CLE` (clé créée sur https://console.groq.com/keys). `ServiceLLM` parle les deux formats (`_appeler_ollama()`, `_appeler_openai()`) ; Ollama Cloud reste possible avec `LLM_API=ollama`, `OLLAMA_URL=https://ollama.com` et une clé d'ollama.com (payant à l'usage). |
| E-mail de vérification | code affiché à l'écran | serveur SMTP gratuit (Brevo, ou Gmail avec un mot de passe d'application) : `MAIL_HOTE`, `MAIL_PORT`, `MAIL_EXPEDITEUR`, `MAIL_CLE` |
| Premier administrateur | `flask creer-admin` | créé au démarrage s'il n'existe pas : `WELLMIND_ADMIN_EMAIL`, `WELLMIND_ADMIN_MOT_DE_PASSE`, `WELLMIND_ADMIN_NOM`, `WELLMIND_ADMIN_PRENOM` |

`WELLMIND_HTTPS=1` marque le cookie de session `Secure` (le site est servi en HTTPS) et
`WELLMIND_SECRET_KEY` est générée par Render. Les formulaires sont protégés contre le CSRF par un
jeton de session (`app/csrf.py`). L'instance gratuite se met en veille après quinze minutes sans
visite : la première page met alors une minute à s'afficher.

## Tests

```bash
pytest
```

## Documentation

- Diagrammes UML : `docs/conception/`
- Correspondance sujet → UML → code → tests : `docs/correspondance.md`
- Rapport : `docs/rapport/`
