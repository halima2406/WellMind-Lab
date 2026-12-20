# 2. Acteurs et cas d'utilisation

Modèle StarUML `docs/conception/WellMind-Lab.mdj` : un diagramme de contexte, deux diagrammes de cas
d'utilisation (un par acteur principal), un diagramme de classes. Chaque cas d'utilisation est réalisé
par une méthode d'une classe (partie 2.4).

## 2.1 Acteurs

| Acteur | Rôle | Type |
|---|---|---|
| **Utilisateur** | crée un compte, répond au WHO-5, consulte score, plan, historique | principal |
| **Administrateur** | gère les comptes : lister, filtrer, désactiver, réactiver, supprimer. Pas un utilisateur : seule la classe `Compte` est commune | principal |
| **LLM** | modèle open source sollicité par le système : explication du score, plan sur sept jours (Qwen3-4B via Ollama en local, gpt-oss-20b via Groq en ligne) | secondaire |
| **Serveur e-mail** «ajout» | service d'envoi (API Brevo ou SMTP) sollicité pour le code de vérification à l'inscription ; en local, code affiché à l'écran | secondaire |

## 2.2 Diagramme de contexte

![Diagramme de contexte](../conception/images/contexte.png)

Le système est une boîte noire. À gauche, les deux acteurs humains dépendent du système ; à droite, le
système dépend de deux services externes : le LLM et le serveur e-mail («ajout»).

## 2.3 Cas d'utilisation

![Cas d'utilisation de l'utilisateur](../conception/images/cas-utilisation-utilisateur.png)

| Cas d'utilisation (Utilisateur) | Sujet | Relation |
|---|---|---|
| Créer un compte | inscription | `<<include>>` Vérifier son adresse e-mail par code OTP |
| Vérifier son adresse e-mail par code OTP | ajout | acteur Serveur e-mail ; code à six chiffres, compte utilisable après confirmation |
| Se connecter / Se déconnecter | connexion, sessions | inclus par tous les cas protégés |
| Répondre au questionnaire WHO-5 | questionnaire, score | `<<include>>` Se connecter, `<<include>>` Générer l'explication et le plan 7 jours |
| Consulter ses résultats / son historique | résultats, historique | `<<include>>` Se connecter |
| Générer l'explication et le plan 7 jours | LLM | acteur LLM ; `<<extend>>` Fournir la réponse de secours |
| Fournir la réponse de secours | LLM indisponible | étend le cas précédent |
| Demander la réactivation de son compte | ajout | depuis la connexion, compte désactivé et mot de passe vérifié |
| Suivre son plan sur 7 jours | ajout | `<<extend>>` Consulter ses résultats |
| Télécharger le rappel calendrier | ajout | `<<extend>>` Consulter l'historique (`.ics`) |
| Ajouter une note personnelle | ajout | `<<extend>>` Répondre au questionnaire |
| Consulter les ressources d'écoute · Essayer la démonstration | ajout | pages publiques |

`<<include>>` : étape obligatoire (répondre inclut la connexion et la génération du plan ; créer un compte
inclut la vérification de l'adresse). `<<extend>>` : comportement conditionnel (le secours n'intervient
que si le modèle est absent, répond mal ou franchit la limite médicale : `ServiceLLM.generer_plan()`).

![Cas d'utilisation de l'administrateur](../conception/images/cas-utilisation-administrateur.png)

| Cas d'utilisation (Administrateur) | Sujet | Relation |
|---|---|---|
| Consulter la liste des comptes | gestion des comptes | `<<include>>` Se connecter |
| Filtrer par compte actif / désactivé | gestion des comptes | `<<extend>>` Consulter la liste |
| Rechercher un compte | ajout | `<<extend>>` Consulter la liste |
| Désactiver / Supprimer un compte | gestion des comptes | `<<include>>` Se connecter |
| Réactiver un compte | ajout | `<<include>>` Se connecter |
| Questionnaire, résultats, historique | fermés | refus 403 : l'administrateur ne porte aucune donnée de bien-être |

Désactiver ≠ supprimer : un compte désactivé garde ses données mais `se_connecter()` le refuse ;
la suppression efface le compte et, par composition, ses évaluations.

## 2.4 Du diagramme au code

| Cas d'utilisation | Méthode | Route |
|---|---|---|
| Créer un compte | `Compte.creer_compte()` | `/inscription` |
| Vérifier son adresse e-mail | `Utilisateur.demander_code_otp(service)`, `confirmer_email(code)`, `CodeOTP.generer()`, `verifier()`, `ServiceEmail.envoyer_code()` | `/inscription/verifier`, `/inscription/renvoyer` |
| Se connecter | `Compte.se_connecter()` | `/connexion` |
| Répondre au questionnaire | `Utilisateur.repondre_questionnaire()` | `/questionnaire` |
| Générer le plan / secours | `Evaluation.generer_plan()`, `ServiceLLM.generer_plan()`, `reponse_de_secours()` | `/resultats/<id>/plan` |
| Consulter résultats / historique | `Utilisateur.consulter_resultat()`, `consulter_historique()` | `/resultats/<id>`, `/historique` |
| Gestion des comptes | `Administrateur.lister_comptes(actif, recherche)`, `desactiver_compte()`, `reactiver_compte()`, `supprimer_compte()` | `/admin/comptes` |
| Demander la réactivation | `Utilisateur.demander_reactivation()` | `/connexion` |
| Suivre son plan | `PlanBienEtre.cocher_jour()`, `nb_jours_realises()` | `/resultats/<id>` |
| Rappel calendrier | route `rappel_calendrier` (`Evaluation.INTERVALLE_JOURS`) | `/historique/rappel.ics` |
| Note personnelle | `Evaluation.commentaire`, `nettoyer_commentaire()` | `/questionnaire` |
