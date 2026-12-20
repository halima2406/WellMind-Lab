# 8. Tests, bilan et perspectives

## 8.1 Tests Pytest

**208 tests**, quinze fichiers, `python -m pytest -q`, environ 80 s en local, moins d'une minute sur GitHub
Actions. Ni le LLM ni le SMTP ne sont appelés : `TestConfig` pointe Ollama vers un port fermé et ne configure
aucun serveur e-mail ; le dialogue avec le modèle est testé avec un faux service (`ServiceFactice` : JSON
correct, JSON cassé, chinois, tutoiement, texte médical).

![La suite complète : 208 tests réussis (20 décembre 2026)](../captures/terminal/07-pytest.png)

| Fichier | Tests | Vérifie |
|---|---|---|
| `test_structure.py` | 2 | accueil, avertissement éducatif |
| `test_utilisateur.py` | 20 | création, hachage, e-mail normalisé, saisies refusées, connexion, désactivation, réactivation |
| `test_questionnaire.py` | 15 | cinq questions officielles, échelle, validation (cas limites) |
| `test_evaluation.py` | 10 | score = 4 × somme, cinq réponses, historique, données de chacun, cascade |
| `test_lecture_score.py` | 7 | seuil OMS, aucun diagnostic |
| `test_service_llm.py` | 31 | sept jours, secours, Ollama absent, réponses inexploitables, langue, tutoiement, prompt, filtre médical |
| `test_pages.py` | 16 | pages protégées, questionnaire, 404 d'autrui, historique, courbe, ressources |
| `test_plan_evaluation.py` | 13 | plan enregistré, génération à la demande, jours cochés, note, bilan, `.ics` |
| `test_administrateur.py` | 10 | lister, filtrer, rechercher, désactiver, réactiver, supprimer, garde-fous |
| `test_pages_admin.py` | 16 | redirection, 403, filtres, pagination, demandes de réactivation |
| `test_roles.py` | 9 | aucune méthode de bien-être sur un administrateur, pages 403 |
| `test_conformite_uml.py` | 18 | StarUML = code : onze classes, membres, héritages, «ajout», aucun «prévu» |
| `test_sessions.py` | 10 | cookie, cache, `next`, session vierge, CSRF |
| `test_otp.py` | 14 | code OTP, expiration, essais, parcours web, SMTP simulé |
| `test_deploiement.py` | 17 | Bearer, format OpenAI, `/models`, JSON extrait, URI PostgreSQL, administrateur, cookie `Secure` |

![Exemple : tests de la formule du score (tests/test_evaluation.py)](../captures/code/test-evaluation.png)

## 8.2 Intégration continue

`.github/workflows/tests.yml` lance `pytest -q` sous Python 3.12 à chaque push et pull request ; plus de cent
exécutions, toutes vertes avant fusion.

![Intégration continue sur GitHub Actions](../captures/14-integration-continue.png)

## 8.3 Bilan par rapport au sujet

| Exigence | Réalisation | Où |
|---|---|---|
| UML avant le code | contexte, deux diagrammes de cas d'utilisation, classes ; conformité testée | parties 2, 3 |
| Flask orienté objet | onze classes UML = onze classes Python, routes sans logique | partie 4 |
| Pages | inscription, vérification e-mail, connexion, questionnaire, résultats, historique, administration | partie 4.5 |
| Base relationnelle | cinq tables, cascades ; SQLite en local, PostgreSQL en ligne | partie 3.2 |
| Sécurité | PBKDF2, Flask-Login, sessions, CSRF, validation serveur, 404/403, OTP | partie 5 |
| WHO-5 | questions officielles, 4 × somme, seuil 50 | parties 3, 6.6 |
| LLM open source, plan 7 jours | Qwen3-4B (local), gpt-oss-20b (Groq), JSON strict | parties 6, 7 |
| Secours | plan générique annoncé | partie 6.5 |
| Aucune recommandation médicale | prompt, filtre, secours, avertissement | partie 6.4 |
| Tests | 208, CI | partie 8.1 |
| GitHub | PR par fonctionnalité, trois branches de livrables | partie 4.6 |

Toutes les exigences sont réalisées et testées.

## 8.4 Ajouts au-delà du sujet

Score immédiat et plan en arrière-plan · note personnelle · suivi du plan et bilan · courbe et seuil OMS ·
rythme de 14 jours et rappel `.ics` · lignes d'écoute · séparation des rôles · réactivation d'un compte ·
démonstration sur l'accueil · recherche et pagination · vérification de l'e-mail par code OTP · CSRF ·
mise en ligne (Render, Neon, Groq, SMTP). Justifications en annexe A.

## 8.5 Limites et perspectives

- Filtre médical par regex : première barrière, pas un classificateur ; un second modèle de vérification
  serait nécessaire en production.
- Génération : 10 à 15 s en local, 1 à 3 s en ligne ; instance Render en veille après 15 min.
- Perspectives : export et suppression de ses données par l'utilisateur, accessibilité, notification par
  e-mail des demandes de réactivation (le serveur SMTP existe désormais).

## 8.6 Conclusion

Modélisation, puis code, puis tests, livrés sur GitHub et en ligne. Chaque classe du diagramme est dans le
code, chaque exigence a un test, et l'application reste un outil éducatif de bien-être, jamais médical.
