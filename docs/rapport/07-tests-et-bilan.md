# 7. Tests, bilan et perspectives

## 7.1 Les tests Pytest

La suite compte **208 tests**, répartis en quinze fichiers, un par classe du modèle ou par groupe
de pages. Ils s'exécutent avec `python -m pytest -q` : environ une minute sur GitHub Actions,
une minute et demie sur un ordinateur portable. Capture réelle du 20 décembre 2026 :

![La suite complète dans le Terminal : 208 tests réussis](../captures/terminal/07-pytest.png)

| Fichier | Tests | Ce qui est vérifié |
|---|---|---|
| `test_structure.py` | 2 | la page d'accueil répond, l'avertissement éducatif est présent |
| `test_utilisateur.py` | 20 | création de compte, hachage, normalisation de l'e-mail, saisies refusées, connexion, déconnexion, compte désactivé, message identique que l'adresse existe ou non, titulaire prévenu de la désactivation, demande de réactivation |
| `test_questionnaire.py` | 15 | les cinq questions officielles, l'échelle de 0 à 5, validation des réponses (cas limites paramétrés) |
| `test_evaluation.py` | 10 | score = 4 × somme, cinq réponses exigées, historique du plus récent au plus ancien, protection des données de chacun, suppression en cascade |
| `test_lecture_score.py` | 7 | seuil OMS à 50, la lecture ne pose aucun diagnostic, affichage sur résultats et historique |
| `test_service_llm.py` | 31 | plan de sept jours, secours toujours disponible, Ollama absent, réponse correcte, réponse inexploitable redemandée puis secours, autre langue écartée, tutoiement redemandé, contenu du prompt, erreur réseau, filtre médical (termes détectés, conseils de bien-être laissés passer) |
| `test_pages.py` | 16 | pages réservées aux connectés, questionnaire complet et incomplet, résultats d'autrui introuvables (404), historique et sa pagination, courbe, rythme conseillé, lignes d'écoute, page ressources, bilan du plan, affichage du mot de passe à la saisie |
| `test_plan_evaluation.py` | 13 | plan enregistré avec l'évaluation, régénération, score affiché avant le plan, plan généré à la demande, jours cochés, note personnelle, bilan du plan précédent, rappel calendrier |
| `test_administrateur.py` | 10 | lister, filtrer, rechercher, désactiver, réactiver, supprimer, refus sur son propre compte, cascade |
| `test_pages_admin.py` | 16 | accès (redirection, 403), filtres, recherche, pagination par dix, actions qui conservent la page et le filtre, demande de réactivation affichée puis effacée, erreurs 404 |
| `test_roles.py` | 9 | un administrateur n'a aucune méthode de bien-être (il hérite de `Compte`, pas d'`Utilisateur`), pages de bien-être fermées (403), menus et pied de page distincts |
| `test_conformite_uml.py` | 18 | le fichier StarUML et le code décrivent les mêmes onze classes, attributs, méthodes et paramètres ; rôles d'association, les deux héritages vers `Compte`, valeurs par défaut des paramètres, dépendances dessinées réelles, unicité des éléments du modèle, stéréotype «ajout», aucun élément «prévu» restant |
| `test_sessions.py` | 10 | cookie `HttpOnly`/`SameSite` à durée limitée, pages connectées jamais en cache, bouton « retour » après déconnexion, session vierge à chaque connexion, retour `next` vers une page seulement et jamais vers un autre site, jeton CSRF (refusé absent ou faux, accepté en champ ou en en-tête) |
| `test_otp.py` | 14 | code de vérification : six chiffres, haché, essais comptés, expiration, remplacement ; adresse vérifiée par `confirmer_email()`, session refusée avant confirmation, parcours web complet, renvoi, code épuisé, connexion d'un compte non vérifié, service e-mail avec et sans serveur |
| `test_deploiement.py` | 17 | mise en ligne : clé API en « Bearer », requête au format Ollama (local) ou OpenAI (Groq), lecture de `/models`, extraction du JSON, URI PostgreSQL adaptée, administrateur créé une seule fois au démarrage, cookie `Secure` en HTTPS |

![Exemple : les tests de la formule du score et de l'enregistrement (tests/test_evaluation.py)](../captures/code/test-evaluation.png)

Trois principes ont guidé l'écriture des tests :

- **Ni le LLM ni le serveur e-mail ne sont appelés pendant les tests.** `TestConfig` pointe Ollama vers un port fermé et ne configure aucun serveur SMTP (le code de vérification est lu dans le journal ou la page),
  ce qui exerce la réponse de secours ; le dialogue avec le modèle est testé avec un faux service
  (`ServiceFactice`) qui renvoie des réponses choisies : JSON correct, JSON cassé, texte en chinois,
  texte qui tutoie, texte médical.
- **Chaque règle de sécurité a son test**, y compris les cas négatifs : un utilisateur qui demande
  l'évaluation d'un autre, un administrateur qui tente de se supprimer, un visiteur qui ouvre une
  page protégée.
- **Les tests partent avec la fonctionnalité**, dans la même branche et la même pull request.

## 7.2 Intégration continue

Le fichier `.github/workflows/tests.yml` lance `pytest -q` sur GitHub Actions à chaque push et à
chaque pull request, sous Python 3.12. Un correcteur peut ainsi vérifier sur la page du dépôt que
la version livrée passe tous les tests, sans rien installer.

![Le workflow GitHub Actions (.github/workflows/tests.yml)](../captures/code/workflow-tests.png)

Plus de cent exécutions ont eu lieu pendant le projet ; la capture montre les dernières, toutes
vertes, chacune en moins d'une minute.

![Intégration continue sur GitHub Actions](../captures/14-integration-continue.png)

## 7.3 Bilan par rapport au cahier des charges

| Exigence du sujet | Réalisation | Où le vérifier |
|---|---|---|
| Diagrammes UML avant le code | contexte, deux diagrammes de cas d'utilisation, diagramme de classes (StarUML), conformité au code testée | `docs/conception/`, parties 2 et 3, `test_conformite_uml.py` |
| Application Flask orientée objet | onze classes du diagramme = onze classes Python, routes sans logique métier | `app/models/`, `app/services/` |
| Pages demandées | inscription, connexion, questionnaire, résultats, historique, plus administration et ressources | captures en partie 4.6 |
| Base relationnelle | SQLite via SQLAlchemy (PostgreSQL en ligne), cinq tables, cascades | partie 3.2 |
| Sécurité | PBKDF2-SHA256, Flask-Login, sessions à durée limitée, pages connectées jamais en cache, validation côté serveur, données par utilisateur, 403 pour les rôles, CSRF, adresse e-mail vérifiée par code OTP (ajout) | partie 5 |
| WHO-5 officiel et score | cinq questions mot pour mot, score = 4 × somme, seuil OMS à 50 | partie 3, `test_evaluation.py` |
| LLM open source, plan sur sept jours | Qwen3-4B via Ollama en local, gpt-oss-20b via Groq en ligne, JSON strict, sept journées | parties 6 et 4.8 |
| Réponse de secours | plan générique adapté au niveau du score, annoncé comme tel | partie 6.4 |
| Aucune recommandation médicale | prompt, filtre, deux essais puis secours, avertissement sur chaque page | partie 6.5 |
| Tests Pytest | 208 tests, intégration continue | partie 7.1 |
| GitHub et documentation | une branche par fonctionnalité fusionnée par pull request, trois branches de livrables, correspondance UML ↔ code | partie 4.7 |

Toutes les exigences du sujet sont réalisées et testées.

## 7.4 Ce que nous avons ajouté au-delà du sujet

Ces ajouts sont détaillés et justifiés, avec leurs sources, en annexe A. Ils ont tous été choisis
pour être utiles à la personne qui utilise l'application, sans jamais franchir la limite médicale.
Sur les diagrammes UML, ils portent le stéréotype «ajout», pour ne pas être confondus avec la
modélisation du sujet.

- **Score immédiat, plan généré en arrière-plan** : le modèle met dix à quinze secondes ; la
  personne voit son score tout de suite.
- **Note personnelle** (300 caractères) transmise au modèle comme une information, jamais comme une
  consigne, pour un plan adapté à sa situation.
- **Suivi du plan** : chaque journée peut être cochée ; le taux de réalisation est affiché, et un
  bilan de fin de plan apparaît à l'évaluation suivante.
- **Courbe d'évolution** dans l'historique, avec le seuil de l'OMS et la règle des 10 points des
  auteurs du WHO-5 pour qualifier un écart.
- **Rythme conseillé de quatorze jours** et rappel à ajouter à son agenda (fichier `.ics`).
- **Lignes d'écoute réelles** (vérifiées sur les sites officiels) proposées quand le score est faible.
- **Séparation des rôles** : le compte administrateur ne porte aucune donnée de bien-être.
- **Réactivation d'un compte** : l'administrateur peut lever une désactivation ; le titulaire d'un
  compte désactivé est prévenu clairement à la connexion et peut demander sa réactivation depuis
  l'application, sans e-mail.
- **Page d'accueil avec démonstration** : les cinq questions du WHO-5 et le calcul du score en
  direct, sans compte ni enregistrement, pour comprendre l'outil avant de s'inscrire.
- **Gestion des comptes soignée** : recherche instantanée, compteurs, pagination, et confirmation
  détaillée avant une suppression (ce qui sera effacé, caractère définitif).
- **Confort de saisie** : affichage du mot de passe à la demande (bouton « œil »), pagination de
  l'historique.
- **Vérification de l'adresse e-mail à l'inscription** par un code à usage unique envoyé par e-mail
  (haché, dix minutes, trois essais) ; sans serveur e-mail, le code est affiché à l'écran.
- **Mise en ligne** : site déployé sur Render, base PostgreSQL, modèle open source hébergé par Groq,
  administrateur et serveur e-mail configurés par variables d'environnement (partie 4.8).

## 7.5 Limites et perspectives

- **Le filtre médical** est une expression régulière : une première barrière adaptée au cadre du
  TP, pas un classificateur. Un déploiement réel demanderait un second modèle de vérification.
- **Le temps de génération** dépend de la machine : dix à quinze secondes sur un ordinateur
  portable avec Qwen3-4B, une à trois secondes en ligne avec le modèle hébergé. La génération en
  arrière-plan le rend supportable dans les deux cas.
- **La base SQLite** convient à un projet pédagogique ; en ligne, la même application tourne sur
  PostgreSQL par une seule variable d'environnement.
- **Perspectives** : export et suppression de ses propres données par l'utilisateur (droit d'accès
  et d'effacement), accessibilité (navigation au clavier, lecteurs d'écran), une étude de
  l'intervalle entre deux questionnaires avec de vrais utilisateurs, et une notification par e-mail des
  demandes de réactivation, désormais possible avec le serveur d'envoi du code de vérification.

## 7.6 Conclusion

Le projet a été mené dans l'ordre demandé : modélisation, puis code, puis tests, le tout livré sur
GitHub en trois branches : le code, la conception et ce rapport. Le résultat est une application complète, dont chaque classe
du diagramme se retrouve dans le code, dont chaque exigence du sujet est couverte par un test, et
qui reste à sa place : un outil éducatif de bien-être, jamais un outil médical.
