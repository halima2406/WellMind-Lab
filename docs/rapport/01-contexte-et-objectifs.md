# 1. Contexte, cahier des charges et organisation

## 1.1 Contexte

TP2 de l'unité « Système de santé » (Master 1, Université Marie et Louis Pasteur), en binôme :
concevoir en UML puis réaliser en Python orienté objet une application web de suivi du bien-être,
testée et livrée sur GitHub. **WellMind-Lab** repose sur le questionnaire **WHO-5** de l'OMS : cinq
questions sur les deux dernières semaines, notées de 0 à 5, score = 4 × somme, sur 100.

Application **éducative**, données **fictives** : aucun diagnostic, aucun traitement. L'avertissement
figure sur chaque page et des garde-fous techniques (partie 6) l'imposent au modèle de langage.

## 1.2 Cahier des charges

Chaque exigence est tracée dans `docs/correspondance.md` (cas d'utilisation, méthode, test, page).

| Domaine | Exigence | Réalisé en |
|---|---|---|
| Modélisation | cas d'utilisation et classes, avant le code | parties 2 et 3 |
| Application | web, Python, orienté objet, Flask | partie 4 |
| Pages | inscription, connexion, questionnaire, résultats, historique | partie 4.6 |
| Données | base relationnelle : utilisateurs, réponses, scores | partie 3.2 |
| Sécurité | mots de passe hachés, sessions, validation des saisies, données de chacun | partie 5 |
| Questionnaire | WHO-5 officiel, score = 4 × somme, lecture OMS | parties 3 et 6.6 |
| Modèle de langage | LLM open source : explication du score et plan sur sept jours | partie 6 |
| Secours | réponse de secours si le modèle est indisponible | partie 6.5 |
| Limite médicale | ni diagnostic, ni traitement, ni médicament | partie 6.4 |
| Qualité | tests Pytest | partie 8.1 |
| Livrables | code sur GitHub, UML, rapport | partie 4.7 |

## 1.3 Deux versions de la même application : locale et en ligne

Le sujet demande une application qui tourne sur la machine, avec un modèle de langage local. C'est la
**version locale** : SQLite, Ollama et Qwen3-4B sur l'ordinateur, code de vérification affiché à l'écran.
Elle demande d'installer Python, Ollama et un modèle de 2,5 Go.

Pour que le correcteur puisse évaluer le projet **sans rien installer**, la même application a aussi été
mise en ligne : **https://wellmind-lab.onrender.com**. C'est la **version en ligne** : serveur Render,
base PostgreSQL, modèle open source hébergé par Groq, e-mails de vérification réellement envoyés. Le code
est strictement le même ; seules des variables d'environnement changent (partie 7).

| | Version locale | Version en ligne |
|---|---|---|
| Lancement | `python run.py` | Render, gunicorn, HTTPS |
| Base de données | SQLite `instance/wellmind.db` | PostgreSQL (Neon) |
| Modèle de langage | Qwen3-4B via Ollama (`/api/chat`) | gpt-oss-20b via Groq (format OpenAI) |
| Code de vérification | affiché à l'écran et journalisé | envoyé par e-mail (API Brevo, repli SMTP) |
| Premier administrateur | `flask creer-admin` | variables `WELLMIND_ADMIN_*` au démarrage |
| Compte de démonstration | inscription libre | `WELLMIND_DEMO_*` créé au démarrage |
| Tests | `python -m pytest -q`, 208 tests | GitHub Actions à chaque push |

Comptes pour tester la version en ligne (données fictives) :

| Rôle | Adresse e-mail | Mot de passe | Ce qu'il permet |
|---|---|---|---|
| Utilisateur (démonstration, Marie Dupont) | `demo@wellmind-lab.fr` | `WellMind2026!` | questionnaire, résultats, plan, historique (quatre évaluations) |
| Administrateur | `admin@wellmind-lab.fr` | `WellMind2026!` | gestion des comptes ; pages de bien-être fermées (403) |

L'inscription est libre : un compte personnel reçoit son code de vérification par e-mail. En local, aucun
identifiant n'est fourni : le premier administrateur est créé par `flask creer-admin` et l'inscription
affiche le code à l'écran (partie 4.5).

## 1.4 Organisation du travail

Dépôt public : https://github.com/halima2406/WellMind-Lab. Chaque étape a été développée sur une branche
dédiée, fusionnée dans `main` par pull request après relecture par l'autre membre, tests inclus ; les branches
de travail sont supprimées après fusion, les pull requests restent consultables sur GitHub. Trois branches
subsistent : `main` (code), `conception` (UML), `rapport` (PDF).

| Étape | Pull request | Contenu |
|---|---|---|
| 1 | — | sujet, modèle StarUML : contexte, cas d'utilisation, classes |
| 2 | #1 | dossiers `app/`, `tests/`, `docs/`, fabrique Flask, SQLAlchemy |
| 3 | #2 | `Compte`, `Utilisateur`, `Administrateur`, hachage, Flask-Login |
| 4 | #3 | WHO-5, `Evaluation`, `Reponse`, score, historique |
| 5 | #4 | `ServiceLLM`, Ollama + Qwen3-4B, prompt JSON, filtre médical, secours |
| 6 | #5 à #7 | note personnelle, suivi du plan, courbe, rappel, sessions, test UML ↔ code |
| 7 | #8, #10 | gestion des comptes, rôles, réactivation, accueil avec démonstration |
| 8 | #11, #12 | version en ligne : Render, PostgreSQL, CSRF, modèle hébergé par Groq |
| 9 | #13, #14 | code OTP à l'inscription : UML d'abord, puis code |
| 10 | — | envoi des e-mails par l'API Brevo, compte de démonstration |
| 11 | #15 | ce rapport |

Répartition des tâches (relecture croisée de chaque pull request) :

| Tâche | Halima | Auryl |
|---|---|---|
| Modèle StarUML (contexte, cas d'utilisation, classes), test UML ↔ code | ● | relecture |
| Fabrique Flask, configuration, modèle de données, SQLAlchemy | ● | |
| `Compte`, `Utilisateur`, `Administrateur`, hachage, Flask-Login, sessions | ● | |
| Questionnaire WHO-5, `Evaluation`, score, historique, courbe | ● | ● |
| `ServiceLLM` : prompt, JSON, filtres, secours, double API Ollama / Groq | | ● |
| Pages d'administration, rôles, réactivation | ● | |
| Code OTP (`CodeOTP`, `ServiceEmail`) : UML puis code | ● | |
| Déploiement Render, PostgreSQL Neon, CSRF, Groq, API Brevo, compte de démonstration | | ● |
| Tests Pytest, intégration continue | ● | ● |
| Rapport, captures, PDF | ● | relecture |

Convention : tout ce qui dépasse le sujet porte le stéréotype **«ajout»** sur les diagrammes et la
mention « ajout » dans ce rapport (justifications en annexe A).
