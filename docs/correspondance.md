# Correspondance sujet → UML → code → tests

Ce tableau montre, pour chaque exigence du cahier des charges, le cas d'utilisation
qui la modélise, la classe et la méthode qui la réalisent, le test qui la vérifie et
la page qui l'affiche. Il est tenu à jour à chaque pull request.

| Exigence du sujet | Cas d'utilisation | Classe et méthode | Test | Page |
|---|---|---|---|---|
| Créer un compte | Créer un compte | `Compte.creer_compte()`, `definir_mot_de_passe()` | `tests/test_utilisateur.py` | `/inscription` |
| *Ajout au-delà du sujet* : vérification de l'adresse e-mail par code OTP à l'inscription (code haché, dix minutes, trois essais ; session refusée avant confirmation) | Vérifier son adresse e-mail par code OTP «ajout» | `Utilisateur.demander_code_otp()`, `confirmer_email()`, `CodeOTP`, `ServiceEmail`, `Compte.email_verifie` | `tests/test_otp.py` | `/inscription/verifier`, `/inscription/renvoyer` |
| Se connecter, sessions | Se connecter, Se déconnecter | `Compte.se_connecter()`, `se_deconnecter()`, `verifier_mot_de_passe()`, `charger_compte()`, cookie `HttpOnly`/`SameSite`/30 min, pages connectées jamais en cache, retour `next` encadré | `tests/test_utilisateur.py`, `tests/test_sessions.py` | `/connexion` |
| Mots de passe hachés | Se connecter | `Compte.mot_de_passe_hash`, `definir_mot_de_passe()` | `tests/test_utilisateur.py` | — |
| Validation des saisies | Répondre au questionnaire WHO-5 | `Questionnaire.valider_reponses()`, `Reponse.est_valide()` | `tests/test_questionnaire.py` | `/questionnaire` |
| Questionnaire WHO-5 officiel (5 questions, deux dernières semaines) | Répondre au questionnaire WHO-5 | `Questionnaire`, `Question` | `tests/test_questionnaire.py` | `/questionnaire` |
| Score = 4 × somme des cinq réponses | Répondre au questionnaire WHO-5 | `Evaluation.calculer_score()` | `tests/test_evaluation.py` | `/resultats` |
| Enregistrer utilisateurs, réponses et scores | Répondre au questionnaire WHO-5 | `Compte`/`Utilisateur`, `Evaluation`, `Reponse` (tables SQLite) | `tests/test_evaluation.py` | — |
| LLM : expliquer le score, plan sur 7 jours | Générer l'explication et le plan 7 jours | `ServiceLLM.generer_plan()`, `Evaluation.generer_plan()`, `PlanBienEtre.get_jour()` | `tests/test_service_llm.py`, `tests/test_plan_evaluation.py` | `/resultats` |
| Réponse de secours si le LLM est indisponible | Fournir la réponse de secours | `ServiceLLM.est_disponible()`, `reponse_de_secours()` | `tests/test_service_llm.py` | `/resultats` |
| Empêcher les recommandations médicales | Générer l'explication et le plan 7 jours | `ServiceLLM.contient_recommandation_medicale()`, `construire_prompt()` (interdits dans le prompt) | `tests/test_service_llm.py` | `/resultats` |
| Consulter ses résultats | Consulter ses résultats | `Utilisateur.consulter_resultat()` | `tests/test_pages.py` | `/resultats/<id>` |
| Historique des évaluations | Consulter l'historique de ses évaluations | `Utilisateur.consulter_historique()` | `tests/test_pages.py` | `/historique` |
| Protection des données de chaque utilisateur | Consulter ses résultats | `Utilisateur.consulter_resultat()` refuse l'accès aux évaluations d'autrui | `tests/test_pages.py` | — |
| Gestion des comptes par l'administrateur | Consulter la liste, Désactiver, Supprimer, Filtrer | `Administrateur.lister_comptes()`, `desactiver_compte()`, `supprimer_compte()` | `tests/test_administrateur.py`, `tests/test_pages_admin.py` | `/admin/comptes` |
| *Ajout au-delà du sujet* : réactiver un compte désactivé, et demande de réactivation par le titulaire (message explicite à la connexion, demande datée visible par l'administrateur) | Réactiver un compte «ajout», Demander la réactivation de son compte «ajout» | `Administrateur.reactiver_compte()`, `Utilisateur.demande_reactivation`, `Utilisateur.demander_reactivation()` | `tests/test_administrateur.py`, `tests/test_pages_admin.py`, `tests/test_utilisateur.py` | `/connexion`, `/admin/comptes` |
| *Ajout au-delà du sujet* : page d'accueil avec démonstration du questionnaire (score calculé en direct, rien n'est enregistré) | Essayer la démonstration du questionnaire «ajout» | gabarit `accueil.html` (calcul côté navigateur de 4 × somme) | `tests/test_structure.py` | `/` |
| *Ajout au-delà du sujet* : lecture officielle OMS du score (sous 50, bien-être faible, orientation sans diagnostic) | Consulter ses résultats | `Evaluation.lecture_score()` | `tests/test_lecture_score.py` | `/resultats/<id>`, `/historique` |
| *Ajout au-delà du sujet* : score affiché immédiatement, plan généré en arrière-plan | Générer l'explication et le plan 7 jours | route `/resultats/<id>/plan` (POST génère, GET interroge), `Evaluation.generer_plan()` | `tests/test_plan_evaluation.py` | `/resultats/<id>` |
| *Ajout au-delà du sujet* : évolution du bien-être (courbe des scores, variation depuis l'évaluation précédente) | Consulter l'historique de ses évaluations | routes `historique` et `resultats` (calcul de la courbe et de la variation) | `tests/test_pages.py`, `tests/test_plan_evaluation.py` | `/historique`, `/resultats/<id>` |
| *Ajout au-delà du sujet* : lecture des écarts (10 points = évolution notable, d'après les auteurs du WHO-5) et rythme conseillé (tous les 14 jours) | Consulter ses résultats, Consulter l'historique | `Evaluation.VARIATION_NOTABLE`, `Evaluation.INTERVALLE_JOURS`, `principal.prochain_point()` | `tests/test_pages.py`, `tests/test_plan_evaluation.py` | `/`, `/resultats/<id>`, `/historique` |
| *Ajout au-delà du sujet* : lignes d'écoute (3114, Fil Santé Jeunes, SOS Amitié, service de santé étudiante), proposées si le score est faible, et page publique | Consulter les ressources d'écoute «ajout», Consulter ses résultats | gabarit `_ressources.html`, route `principal.ressources` | `tests/test_pages.py` | `/resultats/<id>` (score < 50), `/ressources`, pied de page |
| *Ajout au-delà du sujet* : suivi du plan (cocher les journées réalisées, taux affiché sur les résultats et l'historique) | Suivre son plan sur 7 jours «ajout» | `PlanBienEtre.jours_realises`, `cocher_jour()`, `nb_jours_realises()` ; route `/resultats/<id>/plan/jour/<n>` | `tests/test_plan_evaluation.py` | `/resultats/<id>`, `/historique` |
| *Ajout au-delà du sujet* : note personnelle facultative (300 caractères), transmise au modèle comme information pour adapter le plan | Ajouter une note personnelle «ajout», Générer l'explication et le plan 7 jours | `Evaluation.commentaire`, `Evaluation.nettoyer_commentaire()`, `Utilisateur.repondre_questionnaire(valeurs, commentaire)`, `ServiceLLM.construire_prompt(score, commentaire)` | `tests/test_plan_evaluation.py` | `/questionnaire`, `/resultats/<id>`, `/historique` |
| *Ajout au-delà du sujet* : bilan de fin de plan (jours réalisés du plan précédent, lien avec l'évolution du score) | Suivre son plan sur 7 jours «ajout», Consulter ses résultats | `principal.plan_termine()`, gabarits `resultats.html` et `accueil.html` | `tests/test_plan_evaluation.py`, `tests/test_pages.py` | `/`, `/resultats/<id>` |
| *Ajout au-delà du sujet* : rappel du prochain point au format calendrier (.ics) | Télécharger le rappel calendrier «ajout» | route `questionnaire.rappel_calendrier` | `tests/test_plan_evaluation.py` | `/historique/rappel.ics` |
| *Ajout au-delà du sujet* : recherche d'un compte dans la gestion des comptes, sur toutes les pages | Rechercher un compte «ajout» | `Administrateur.lister_comptes(recherche)` | `test_lister_comptes_avec_une_recherche` | — | `/admin/comptes` |
| Séparation des rôles (ajout au-delà du sujet) | — | `Utilisateur` et `Administrateur` héritent de `Compte`, pas l'un de l'autre : l'administrateur n'a aucune méthode de bien-être ; pages fermées (403) | `tests/test_roles.py` | `/`, menu |
| Créer un administrateur en ligne de commande | — | `flask creer-admin` (`app/commandes.py`) | — | — |
| *Ajout au-delà du sujet* : mise en ligne (Render, PostgreSQL, modèle open source hébergé par Groq au format OpenAI, administrateur et serveur e-mail par variables d'environnement) | — | `ServiceLLM.cle`, `api`, `_appeler_openai()`, `uri_base_de_donnees()`, `creer_admin_depuis_config()` | `tests/test_deploiement.py` | https://wellmind-lab.onrender.com |
| Tests Pytest | — | — | `tests/` | — |
| Documentation (diagrammes UML) | — | `docs/conception/` | `tests/test_conformite_uml.py` (diagramme de classes = code) | — |

Sur les diagrammes, le stéréotype «ajout» marque les cas d'utilisation, attributs et méthodes
ajoutés par l'équipe au-delà du sujet.

Les colonnes *Test* et *Page* indiquent où chaque élément sera implémenté ; elles sont
mises à jour quand la branche correspondante est fusionnée.
