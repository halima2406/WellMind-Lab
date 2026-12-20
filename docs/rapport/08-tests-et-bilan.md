# 8. Tests, bilan et perspectives

## 8.1 Tests Pytest

**208 tests**, quinze fichiers, `python -m pytest -q`, environ 80 s en local, moins d'une minute sur GitHub
Actions. Ni le LLM ni le SMTP ne sont appelés : `TestConfig` pointe Ollama vers un port fermé et ne configure
aucun serveur e-mail ; le dialogue avec le modèle est testé avec un faux service (`ServiceFactice` : JSON
correct, JSON cassé, chinois, tutoiement, texte médical).

![La suite complète : 208 tests réussis](../captures/terminal/07-pytest.png)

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

Chaque règle de sécurité a son test, y compris les cas négatifs : un utilisateur qui demande l'évaluation d'un
autre, un administrateur qui tente de se supprimer, un visiteur qui ouvre une page protégée, un POST sans jeton
CSRF, un code OTP épuisé.

## 8.2 Intégration continue

`.github/workflows/tests.yml` lance `pytest -q` sous Python 3.12 à chaque push et pull request : le correcteur
peut vérifier sur la page du dépôt que la version livrée passe tous les tests, sans rien installer.

![Le workflow GitHub Actions (.github/workflows/tests.yml)](../captures/code/workflow-tests.png)

![Intégration continue sur GitHub Actions](../captures/14-integration-continue.png)

## 8.3 Bilan par rapport au sujet

| Exigence | Réalisation | Où |
|---|---|---|
| UML avant le code | contexte, deux diagrammes de cas d'utilisation, classes ; conformité testée | parties 2, 3 |
| Flask orienté objet | onze classes UML = onze classes Python, routes sans logique | partie 4 |
| Pages | inscription, vérification e-mail, connexion, questionnaire, résultats, historique, administration | partie 4.6 |
| Base relationnelle | cinq tables, cascades ; SQLite en local, PostgreSQL en ligne | partie 3.2 |
| Sécurité | PBKDF2, Flask-Login, sessions, CSRF, validation serveur, 404/403, OTP | partie 5 |
| WHO-5 | questions officielles, 4 × somme, seuil 50 | parties 3, 6.6 |
| LLM open source, plan 7 jours | version locale : Qwen3-4B via Ollama ; version en ligne : gpt-oss-20b via Groq ; JSON strict | parties 6, 7 |
| Secours | plan générique annoncé | partie 6.5 |
| Aucune recommandation médicale | prompt, filtre, secours, avertissement | partie 6.4 |
| Tests | 208, CI | partie 8.1 |
| GitHub | PR par fonctionnalité, trois branches de livrables | partie 4.7 |

Toutes les exigences sont réalisées et testées.

## 8.4 Ajouts au-delà du sujet

Score immédiat et plan en arrière-plan · note personnelle · suivi du plan et bilan · courbe et seuil OMS ·
rythme de 14 jours et rappel `.ics` · lignes d'écoute · séparation des rôles · réactivation d'un compte ·
démonstration sur l'accueil · recherche et pagination · vérification de l'e-mail par code OTP · CSRF ·
version en ligne complète (Render, PostgreSQL Neon, Groq, e-mails Brevo, compte de démonstration) pour que le
correcteur n'installe rien. Justifications en annexe A.

## 8.5 Difficultés rencontrées et solutions

| Difficulté | Constat | Solution retenue | Où |
|---|---|---|---|
| Modèle lent en local | 10 à 15 s par plan sur un portable ; la page des résultats attendait | score affiché immédiatement, plan généré en arrière-plan (POST puis GET), verrou par évaluation | 6.1 |
| JSON entouré de texte | Qwen ajoute parfois une phrase avant ou après l'objet | `_interpreter()` extrait le premier objet `{…}` ; sinon nouvel essai | 6.4 |
| Caractères chinois | Qwen3 glisse des idéogrammes dans un texte français | filtre `ECRITURES_ETRANGERES`, réponse écartée | 6.4 |
| Conseils médicaux | malgré le prompt, « antidépresseur », « diagnostic » apparaissaient | filtre regex `TERMES_MEDICAUX`, un essai, puis secours | 6.4 |
| Pas d'Ollama en ligne | Render gratuit : 512 Mo, aucun GPU, Qwen3-4B ne tient pas | même `ServiceLLM`, second format d'API (OpenAI) vers Groq, choisi par `LLM_API` | 7.4 |
| Raisonnement compté | gpt-oss-20b dépensait la limite de jetons en raisonnement, réponse tronquée | `reasoning_effort: low`, `max_completion_tokens` doublé | 6.3 |
| URI PostgreSQL | Neon fournit `postgres://`, SQLAlchemy 2 attend `postgresql+psycopg://` | `uri_base_de_donnees()` réécrit le schéma | 7.6 |
| Colonne ajoutée après coup | `email_verifie` absente des bases déjà créées | `completer_schema()` : `ALTER TABLE` au démarrage, comptes existants marqués vérifiés | 3.2 |
| SMTP bloqué | Render gratuit ferme les ports 587 et 465 sortants : aucun code OTP ne partait | API HTTP Brevo en premier (HTTPS, port 443), SMTP conservé en local | 7.5 |
| Veille de l'instance | première page en une minute après 15 min sans visite | accepté (offre gratuite) ; indiqué au correcteur sur l'accueil et ici | 7.2 |
| UML et code désynchronisés | une modification poussée sans mettre le modèle à jour a fait échouer `test_conformite_uml.py` | règle : le modèle d'abord ; le test bloque la fusion tant que StarUML ≠ code | 3.3 |
| Tester sans modèle ni e-mail | les tests ne doivent dépendre ni d'Ollama ni de Brevo | `ServiceFactice`, port fermé, SMTP simulé, code OTP lu en session de test | 8.1 |

## 8.6 Limites et perspectives

- Filtre médical par regex : première barrière, pas un classificateur ; un second modèle de vérification
  serait nécessaire en production.
- Génération : 10 à 15 s en local, 1 à 3 s en ligne ; instance Render en veille après 15 min.
- Perspectives : export et suppression de ses données par l'utilisateur, accessibilité, notification par
  e-mail des demandes de réactivation (le serveur SMTP existe désormais).

## 8.7 Conclusion

Modélisation, puis code, puis tests, livrés sur GitHub en trois branches et en deux versions : locale, conforme
au sujet, et en ligne, pour être évaluée sans installation. Chaque classe du diagramme est dans le code, chaque
exigence a un test, et l'application reste un outil éducatif de bien-être, jamais médical.

## 8.8 Références

- Topp C. W., Østergaard S. D., Søndergaard S., Bech P., « The WHO-5 Well-Being Index: A Systematic Review
  of the Literature », *Psychotherapy and Psychosomatics*, 84(3), 2015, p. 167–176.
- Organisation mondiale de la santé, Bureau régional pour l'Europe, *Wellbeing measures in primary health
  care: the DepCare Project*, 1998 (questionnaire WHO-5 original).
- Flask, documentation officielle : https://flask.palletsprojects.com ; Flask-Login :
  https://flask-login.readthedocs.io ; SQLAlchemy : https://docs.sqlalchemy.org.
- Ollama, API REST : https://github.com/ollama/ollama/blob/main/docs/api.md ; Qwen3 (Alibaba, licence
  Apache 2.0) : https://github.com/QwenLM/Qwen3.
- Groq, API compatible OpenAI : https://console.groq.com/docs ; gpt-oss-20b (OpenAI, licence Apache 2.0) :
  https://github.com/openai/gpt-oss.
- Render, Web Services Python : https://render.com/docs ; Neon PostgreSQL : https://neon.tech/docs.
- Brevo, API transactionnelle : https://developers.brevo.com.
- Pytest : https://docs.pytest.org ; GitHub Actions : https://docs.github.com/actions.
- OWASP, *Cheat Sheet Series* (sessions, CSRF, stockage des mots de passe) : https://cheatsheetseries.owasp.org.
