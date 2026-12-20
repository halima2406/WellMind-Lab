# 1. Contexte, cahier des charges et déroulement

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
| Pages | inscription, connexion, questionnaire, résultats, historique | partie 4.5 |
| Données | base relationnelle : utilisateurs, réponses, scores | partie 3.2 |
| Sécurité | mots de passe hachés, sessions, validation des saisies, données de chacun | partie 5 |
| Questionnaire | WHO-5 officiel, score = 4 × somme, lecture OMS | parties 3 et 6.6 |
| Modèle de langage | LLM open source : explication du score et plan sur sept jours | partie 6 |
| Secours | réponse de secours si le modèle est indisponible | partie 6.5 |
| Limite médicale | ni diagnostic, ni traitement, ni médicament | partie 6.4 |
| Qualité | tests Pytest | partie 8.1 |
| Livrables | code sur GitHub, UML, rapport | partie 4.6 |

## 1.3 Déroulement du projet

Dépôt public : https://github.com/halima2406/WellMind-Lab (96 commits, 14 pull requests, du 6 novembre
au 20 décembre 2026). Chaque étape a sa branche, fusionnée dans `main` par pull request après relecture
par l'autre membre, tests inclus.

| Étape | Date | Branche (pull request) | Contenu |
|---|---|---|---|
| 1 | 6 nov. | `main` | sujet, modèle StarUML : contexte, cas d'utilisation, classes |
| 2 | 11–16 déc. | `structure` (#1) | dossiers `app/`, `tests/`, `docs/`, fabrique Flask, SQLAlchemy |
| 3 | 16 déc. | `authentification` (#2) | `Compte`, `Utilisateur`, `Administrateur`, hachage, Flask-Login |
| 4 | 16 déc. | `questionnaire` (#3) | WHO-5, `Evaluation`, `Reponse`, score, historique |
| 5 | 16 déc. | `llm` (#4) | `ServiceLLM`, Ollama + Qwen3-4B, prompt JSON, filtre médical, secours |
| 6 | 16 déc. | `extras`, `interface`, `ameliorations` (#5–#7) | note personnelle, suivi du plan, courbe, rappel, sessions, test UML ↔ code |
| 7 | 16–18 déc. | `administration`, `accueil-et-administration` (#8, #10) | gestion des comptes, rôles, réactivation, accueil avec démonstration |
| 8 | 16 déc. | `rapport` (#9) | première version du rapport et script PDF |
| 9 | 18 déc. | `deploiement-en-ligne`, `modele-groq` (#11, #12) | Render, PostgreSQL Neon, CSRF, modèle hébergé par Groq (partie 7) |
| 10 | 18 déc. | `uml-otp`, `otp-inscription` (#13, #14) | code OTP à l'inscription : UML «prévu», puis code et UML «ajout» |
| 11 | 20 déc. | `rapport-final` | ce rapport |

Convention : tout ce qui dépasse le sujet porte le stéréotype **«ajout»** sur les diagrammes et la
mention « ajout » dans ce rapport (justifications en annexe A).

## 1.4 Plan

2. Acteurs et cas d'utilisation · 3. Classes et base de données · 4. Réalisation et installation ·
5. Sécurité · 6. Modèle de langage et limites médicales · 7. Mise en ligne : hébergement, API, clés ·
8. Tests et bilan · Annexe A. Choix et ajouts.
