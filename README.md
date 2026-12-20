# WellMind-Lab

Application web de suivi du bien-être réalisée pour le TP2 du cours *Système de santé*
(Master 1, Université Marie et Louis Pasteur, UFR Sciences de la santé), par Halima Léna Camara
et Joseph Auryl Akakpo.

L'utilisateur crée un compte, répond au questionnaire **WHO-5** de l'OMS, obtient un score de
bien-être sur 100, puis un plan de bien-être sur sept jours généré par un modèle de langage open
source. Il suit son évolution dans un historique. Un administrateur gère les comptes.

> **Avertissement** : application réalisée uniquement à des fins éducatives, avec des données
> fictives. Elle n'établit aucun diagnostic et ne propose aucun traitement médical.

## Sommaire

1. [Tester l'application](#1-tester-lapplication) : en ligne sans rien installer, ou en local
2. [Livrables](#2-livrables) : les trois branches du dépôt
3. [Fonctionnalités](#3-fonctionnalités)
4. [Installation en local, pas à pas](#4-installation-en-local-pas-à-pas)
5. [Version en ligne](#5-version-en-ligne) : hébergement, variables, clés
6. [Tests](#6-tests)
7. [Organisation du dépôt et du travail](#7-organisation-du-dépôt-et-du-travail)
8. [Documentation](#8-documentation)

---

## 1. Tester l'application

La même application existe en deux versions, avec le même code : une **version locale**, conforme au
sujet (SQLite, Ollama et Qwen3-4B sur la machine), et une **version en ligne**, pour être évaluée
sans installation (Render, PostgreSQL, modèle open source hébergé par Groq, e-mails réellement envoyés).

### 1.1 En ligne, sans rien installer

**https://wellmind-lab.onrender.com**

L'hébergement est gratuit : après quinze minutes sans visite, l'instance se met en veille et la
**première page met environ une minute** à s'afficher. Les suivantes sont immédiates.

Comptes fournis (données fictives ; les trois utilisateurs ont déjà un historique, le correcteur
peut aussi y répondre à nouveau) :

| Rôle | Adresse e-mail | Mot de passe | Ce qu'il permet de voir |
|---|---|---|---|
| Utilisateur de démonstration (Marie Dupont) | `demo@wellmind-lab.fr` | `WellMind2026!` | questionnaire, résultats, plan sur sept jours, historique de quatre évaluations avec courbe |
| Utilisateur (Lucas Martin) | `lucas-martin-demo@euploading.com` | `WellMind2026!` | trois évaluations en progression, notes personnelles, plans partiellement suivis |
| Utilisateur (Sophie Bernard) | `sophie-bernard-demo@euploading.com` | `WellMind2026!` | quatre évaluations, un plan entièrement réalisé, bilan du plan précédent |
| Administrateur | `admin@wellmind-lab.fr` | `WellMind2026!` | gestion des comptes : lister, filtrer, rechercher, désactiver, réactiver, supprimer |

Il est aussi possible de **créer son propre compte** : l'inscription est libre, un code à six chiffres
arrive par e-mail (valable dix minutes, trois essais, renvoi possible), et le compte est actif une fois
le code confirmé.

Parcours conseillé :

1. Accueil sans connexion : présentation et démonstration du questionnaire (rien n'est enregistré).
2. Connexion avec `demo@wellmind-lab.fr`, puis **Questionnaire** : cinq questions, note personnelle
   facultative, score immédiat ; le plan sur sept jours arrive quelques secondes plus tard
   (modèle `openai/gpt-oss-20b`, l'origine est affichée sous le plan). Les journées se cochent.
3. **Historique** : courbe des scores, seuil de l'OMS à 50, taux de réalisation des plans, rappel
   dans l'agenda.
4. Déconnexion, puis connexion avec `admin@wellmind-lab.fr` : page **Administration**. Un
   administrateur n'a pas accès au questionnaire (403) ; un utilisateur n'a pas accès à
   l'administration (403).
5. Facultatif : s'inscrire avec sa propre adresse pour recevoir le code de vérification.

### 1.2 En local

Résumé (détail dans la [partie 4](#4-installation-en-local-pas-à-pas)) :

```bash
git clone https://github.com/halima2406/WellMind-Lab.git
cd WellMind-Lab
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py                      # http://127.0.0.1:5000
```

Comptes en local : la base est créée vide au premier lancement, **aucun identifiant n'est fourni**.

| Besoin | Comment faire |
|---|---|
| Un utilisateur | s'inscrire sur le site ; sans serveur e-mail configuré, **le code de vérification s'affiche à l'écran** et dans le terminal |
| Un administrateur | `flask --app run creer-admin` (nom, prénom, e-mail, mot de passe) ; il n'existe aucun moyen de devenir administrateur depuis le site |
| Le plan sur sept jours | installer [Ollama](https://ollama.com) puis `ollama pull qwen3:4b` ; sans Ollama, l'application affiche un plan de secours générique et le signale |

---

## 2. Livrables

Le dépôt est organisé en trois branches, une par livrable demandé par le sujet :

| Branche | Contenu |
|---|---|
| [`main`](https://github.com/halima2406/WellMind-Lab/tree/main) | **le code source** complet : application Flask orientée objet, tests Pytest, et toute la documentation dans `docs/` |
| [`conception`](https://github.com/halima2406/WellMind-Lab/tree/conception) | **la conception UML** : modèle StarUML `WellMind-Lab.mdj`, images des quatre diagrammes et documentation de l'architecture |
| [`rapport`](https://github.com/halima2406/WellMind-Lab/tree/rapport) | **le rapport** : un seul fichier, `rapport.pdf` (ses sources Markdown et les captures restent dans `docs/` sur `main`) |

Les branches `conception` et `rapport` sont des extraits de `main`, republiés par
`docs/livrables/publier.sh` à chaque version. Dans `main`, les mêmes éléments sont dans
[`docs/conception/`](docs/conception/), [`docs/rapport/rapport.pdf`](docs/rapport/rapport.pdf),
[`docs/captures/`](docs/captures/), [`docs/correspondance.md`](docs/correspondance.md) et
[`docs/sujet/`](docs/sujet/).

---

## 3. Fonctionnalités

| Demandé par le sujet | Réalisation |
|---|---|
| Inscription, connexion, sessions | compte avec mot de passe haché (PBKDF2), Flask-Login, session de trente minutes, cookie `HttpOnly` / `SameSite` / `Secure` en HTTPS, jeton CSRF sur chaque formulaire |
| Questionnaire WHO-5 | les cinq affirmations officielles, échelle 0 à 5, validation côté serveur, score = 4 × somme, lecture OMS (seuil 50) sans diagnostic |
| Plan de bien-être sur sept jours | modèle open source (Qwen3-4B via Ollama en local, gpt-oss-20b via Groq en ligne), JSON strict, filtre des termes médicaux, réponse de secours si le modèle est indisponible, avertissement éducatif |
| Historique | évaluations paginées, courbe, écart notable, suivi des plans |
| Gestion des comptes | administrateur : lister, filtrer, rechercher, désactiver, réactiver, supprimer, demandes de réactivation |
| Base relationnelle | cinq tables (compte, evaluation, reponse, plan_bien_etre, code_otp), SQLite en local, PostgreSQL en ligne |

Ajouts de l'équipe, marqués «ajout» dans l'UML et le rapport : note personnelle, journées cochables et
bilan du plan, rappel `.ics`, lignes d'écoute, réactivation d'un compte, démonstration sur l'accueil,
vérification de l'e-mail par code OTP, protection CSRF, version en ligne complète.

---

## 4. Installation en local, pas à pas

Prérequis : Python 3.9 à 3.12, `git`. Testé sur macOS et sur Ubuntu (GitHub Actions).

### 4.1 Environnement Python

```bash
git clone https://github.com/halima2406/WellMind-Lab.git
cd WellMind-Lab
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

### 4.2 Lancement

```bash
python run.py
```

L'application répond sur http://127.0.0.1:5000. La base SQLite `instance/wellmind.db` est créée
automatiquement au premier lancement, vide ; les colonnes ajoutées par une version plus récente sont
complétées au démarrage. En cas de doute avec une base d'une ancienne version : `rm instance/wellmind.db`,
elle est recréée.

### 4.3 Comptes

- **Utilisateur** : s'inscrire sur la page « Créer un compte ». Sans serveur e-mail configuré (le cas
  par défaut en local), le code de vérification à six chiffres est **affiché sur la page et dans le
  terminal** ; le saisir active le compte.
- **Administrateur** :

  ```bash
  flask --app run creer-admin
  ```

  La commande demande un nom, un prénom, une adresse e-mail et un mot de passe. Un administrateur
  ne répond pas au questionnaire ; il gère les comptes.

### 4.4 Modèle de langage (facultatif)

```bash
# installer Ollama : https://ollama.com
ollama pull qwen3:4b             # 2,5 Go, une seule fois
ollama serve                     # si l'application de bureau ne tourne pas déjà
```

Sans Ollama, l'application fonctionne : le score est calculé, et un plan de secours générique est affiché
avec la mention de son origine. Avec Ollama, le plan est généré en 10 à 15 s sur un ordinateur portable.

### 4.5 E-mail de vérification (facultatif)

Pour envoyer réellement les codes en local, définir `MAIL_CLE` et `MAIL_EXPEDITEUR` (API HTTP de
[Brevo](https://www.brevo.com), gratuite) ; ou un serveur SMTP avec `MAIL_HOTE`, `MAIL_PORT` (587 ou 465),
`MAIL_UTILISATEUR`, `MAIL_CLE`. Sans ces variables, rien n'est envoyé et le code s'affiche à l'écran.

### 4.6 Variables d'environnement

Toutes facultatives en local. Jamais de valeur de clé dans le dépôt : les clés sont saisies dans
l'environnement (ou dans le tableau de bord de l'hébergeur).

| Variable | Défaut | Rôle |
|---|---|---|
| `WELLMIND_SECRET_KEY` | valeur de développement | signature des sessions ; obligatoire en production |
| `WELLMIND_DATABASE_URI` | `sqlite:///instance/wellmind.db` | base de données (`postgresql://…` en ligne) |
| `WELLMIND_HTTPS` | `0` | `1` : cookie de session `Secure` |
| `LLM_API` | `ollama` | `openai` pour un hébergeur au format OpenAI (Groq) |
| `OLLAMA_URL` | `http://localhost:11434` | adresse du modèle |
| `OLLAMA_MODELE` | `qwen3:4b` | nom du modèle |
| `OLLAMA_CLE` | — | clé API d'un modèle hébergé |
| `OLLAMA_DELAI_MAX` | `120` | délai maximal d'une génération, en secondes |
| `MAIL_CLE`, `MAIL_EXPEDITEUR` | — | API Brevo ; `MAIL_HOTE`, `MAIL_PORT`, `MAIL_UTILISATEUR` pour le repli SMTP |
| `WELLMIND_ADMIN_EMAIL`, `_MOT_DE_PASSE`, `_NOM`, `_PRENOM` | — | crée le premier administrateur au démarrage s'il n'existe pas |
| `WELLMIND_DEMO_EMAIL`, `_MOT_DE_PASSE`, `_NOM`, `_PRENOM` | — | crée le compte de démonstration au démarrage s'il n'existe pas |

---

## 5. Version en ligne

Le site https://wellmind-lab.onrender.com est déployé depuis la branche `main` ; chaque push redéploie.
Le fichier `render.yaml` décrit le service et ses variables ; `Procfile` sert aux hébergeurs qui le lisent.

| Composant | Service | Rôle |
|---|---|---|
| Serveur web | Render (Web Service, Python 3.12, offre gratuite) | `gunicorn "app:create_app()"`, HTTPS, veille après 15 min |
| Base de données | PostgreSQL Neon (offre gratuite) | `WELLMIND_DATABASE_URI=postgresql://…?sslmode=require` ; sans elle, SQLite effacée à chaque déploiement |
| Modèle de langage | Groq (offre gratuite, format OpenAI) | `LLM_API=openai`, `OLLAMA_URL=https://api.groq.com/openai/v1`, `OLLAMA_MODELE=openai/gpt-oss-20b`, `OLLAMA_CLE` |
| E-mails | Brevo (API HTTP, offre gratuite) | `MAIL_CLE`, `MAIL_EXPEDITEUR` ; les ports SMTP sont fermés sur Render gratuit, d'où l'API HTTP |
| Comptes | variables Render | `WELLMIND_ADMIN_*` et `WELLMIND_DEMO_*` créent l'administrateur et le compte de démonstration au premier démarrage |

`WELLMIND_HTTPS=1` et `WELLMIND_SECRET_KEY` (générée par Render) complètent la configuration. Le
même `ServiceLLM` parle les deux formats d'API (`_appeler_ollama()`, `_appeler_openai()`) ; Ollama
Cloud reste possible avec `LLM_API=ollama`, `OLLAMA_URL=https://ollama.com` et une clé d'ollama.com.
La procédure complète est dans la partie 7 du rapport.

---

## 6. Tests

```bash
python -m pytest -q
```

208 tests, quinze fichiers, environ 80 s en local. Ni le modèle de langage ni le service e-mail ne sont
appelés : le modèle est simulé, le code OTP est lu en session de test. GitHub Actions
(`.github/workflows/tests.yml`) relance la suite à chaque push et pull request.

---

## 7. Organisation du dépôt et du travail

```
app/                 code de l'application (Python, programmation orientée objet, Flask)
  models/            une classe du diagramme UML = une classe Python, même nom
  services/          ServiceLLM (Ollama / Groq, filtres, secours), ServiceEmail (Brevo / SMTP)
  routes/            pages : inscription, vérification, connexion, questionnaire, résultats, historique, administration
  templates/         pages HTML
  static/            feuille de style
  csrf.py            jeton CSRF
  commandes.py       flask creer-admin, création des comptes au démarrage, complément du schéma
tests/               tests Pytest (208), dont la conformité UML ↔ code
docs/
  sujet/             énoncé du TP
  conception/        modèle StarUML (WellMind-Lab.mdj) et images des diagrammes
  captures/          captures d'écran (pages, code, Terminal) utilisées par le rapport
  rapport/           sources Markdown du rapport, script d'assemblage, rapport.pdf
  livrables/         README des branches conception et rapport, script de publication
  correspondance.md  tableau de correspondance sujet → UML → code → tests
render.yaml          description du service Render
```

Chaque fonctionnalité a été développée sur une branche dédiée, fusionnée dans `main` par une pull
request relue par l'autre membre, tests inclus, CI verte avant fusion ; les branches de travail sont
supprimées après fusion, les pull requests restent consultables. Le modèle UML est mis à jour avant le
code, et un test (`tests/test_conformite_uml.py`) vérifie que le diagramme de classes et le code
coïncident.

---

## 8. Documentation

- Rapport : [`docs/rapport/rapport.pdf`](docs/rapport/rapport.pdf) (sources dans `docs/rapport/`)
- Diagrammes UML : [`docs/conception/`](docs/conception/)
- Captures d'écran : [`docs/captures/`](docs/captures/)
- Correspondance sujet → UML → code → tests : [`docs/correspondance.md`](docs/correspondance.md)
- Énoncé : [`docs/sujet/`](docs/sujet/)
