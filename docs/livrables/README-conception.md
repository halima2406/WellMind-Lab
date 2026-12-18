# WellMind-Lab · Conception UML

Documentation de l'architecture du système, livrable 2 du TP2 « Système de santé » (Master 1,
Université Marie et Louis Pasteur). Cette branche contient le modèle StarUML et les images des
quatre diagrammes. Le code qui réalise cette conception est sur la branche
[`main`](https://github.com/halima2406/WellMind-Lab/tree/main) ; le rapport technique complet est
sur la branche [`rapport`](https://github.com/halima2406/WellMind-Lab/tree/rapport).

| Fichier | Contenu |
|---|---|
| `WellMind-Lab.mdj` | le modèle complet, à ouvrir avec [StarUML](https://staruml.io) (diagramme de contexte, deux diagrammes de cas d'utilisation, diagramme de classes) |
| `images/contexte.png` | diagramme de contexte : le système et ses trois acteurs (l'Utilisateur et l'Administrateur dépendent du système, le système dépend du LLM) |
| `images/cas-utilisation-utilisateur.png` | cas d'utilisation de l'utilisateur et du LLM |
| `images/cas-utilisation-administrateur.png` | cas d'utilisation de l'administrateur |
| `images/diagramme-de-classes.png` | diagramme de classes : attributs, méthodes, relations |

Sur tous les diagrammes, le stéréotype **«ajout»** marque ce que l'équipe a ajouté au-delà du sujet. Le stéréotype **«prévu»** marque ce qui est conçu mais pas encore codé : la vérification de l'adresse e-mail par code OTP à l'inscription (cas d'utilisation, acteur « Serveur e-mail », classes `CodeOTP` et `ServiceEmail`, `Compte.email_verifie`, `Utilisateur.confirmer_email`). Le test de conformité les exclut de la comparaison avec le code tant qu'ils ne sont pas codés.

## 1. Acteurs

| Acteur | Rôle |
|---|---|
| **Utilisateur** | crée un compte, se connecte, répond au questionnaire WHO-5, consulte ses résultats et son historique |
| **Administrateur** | gère les comptes : liste, filtre, recherche, désactivation, réactivation, suppression. Il n'est pas un utilisateur : les deux acteurs partagent seulement un compte de connexion |
| **LLM** | modèle de langage open source (Qwen3-4B exécuté localement avec Ollama) qui explique le score et génère le plan de bien-être sur sept jours. Acteur secondaire : il ne déclenche rien, l'application le sollicite |
| **Serveur e-mail** «prévu» | service d'envoi d'e-mails (SMTP) qui transmet le code OTP à l'inscription. Acteur secondaire, à droite du système, sollicité par l'application |

![Diagramme de contexte](images/contexte.png)

## 2. Cas d'utilisation

### Utilisateur

![Cas d'utilisation de l'utilisateur](images/cas-utilisation-utilisateur.png)

| Cas d'utilisation | Exigence du cahier des charges | Relation |
|---|---|---|
| Créer un compte | inscription | — |
| Se connecter | connexion, sessions | inclus par tous les cas protégés |
| Se déconnecter | sessions | — |
| Répondre au questionnaire WHO-5 | questionnaire officiel, score = 4 × somme | «include» Se connecter, «include» Générer l'explication et le plan |
| Consulter ses résultats | page résultats | «include» Se connecter |
| Consulter l'historique de ses évaluations | historique | «include» Se connecter |
| Générer l'explication et le plan 7 jours | LLM | relié à l'acteur LLM |
| Fournir la réponse de secours | réponse de secours si le LLM est indisponible | «extend» Générer l'explication et le plan |
| Vérifier son adresse e-mail par code OTP «prévu» | Serveur e-mail | «include» Créer un compte : code à six chiffres envoyé par e-mail, compte utilisable une fois le code confirmé |
| Demander la réactivation de son compte «ajout» | — | depuis la page de connexion, compte désactivé |
| Suivre son plan sur 7 jours «ajout» | — | «extend» Consulter ses résultats |
| Télécharger le rappel calendrier «ajout» | — | «extend» Consulter l'historique |
| Ajouter une note personnelle «ajout» | — | «extend» Répondre au questionnaire |
| Consulter les ressources d'écoute «ajout» | — | page publique |
| Essayer la démonstration du questionnaire «ajout» | — | page d'accueil, sans compte |

### Administrateur

![Cas d'utilisation de l'administrateur](images/cas-utilisation-administrateur.png)

| Cas d'utilisation | Exigence du cahier des charges | Relation |
|---|---|---|
| Se connecter / Se déconnecter | communs aux deux acteurs | — |
| Consulter la liste des comptes | gestion des comptes | «include» Se connecter |
| Filtrer par compte actif / par compte désactivé | gestion des comptes | «extend» Consulter la liste des comptes |
| Rechercher un compte «ajout» | — | «extend» Consulter la liste des comptes |
| Désactiver un compte | gestion des comptes | «include» Se connecter |
| Réactiver un compte «ajout» | — | «include» Se connecter |
| Supprimer un compte | gestion des comptes | «include» Se connecter |

L'administrateur ne répond pas au questionnaire, ne consulte ni résultats ni historique.

## 3. Diagramme de classes

![Diagramme de classes](images/diagramme-de-classes.png)

Neuf classes, chacune réalisée par une classe Python du même nom dans `app/models/` ou `app/services/`.

| Classe | Rôle |
|---|---|
| `Compte` (abstraite) | tronc commun des deux rôles : identité, e-mail, mot de passe haché, état actif, connexion et déconnexion |
| `Utilisateur` | hérite de `Compte` ; répond au questionnaire, consulte ses résultats et son historique, demande la réactivation de son compte |
| `Administrateur` | hérite de `Compte` ; liste, filtre, recherche, désactive, réactive et supprime les comptes |
| `Questionnaire` | le WHO-5 officiel : consigne, échelle de 0 à 5, validation des cinq réponses |
| `Question` | une des cinq questions : numéro et libellé |
| `Evaluation` | une passation : date, score = 4 × somme, note personnelle ; calcule le score et demande le plan |
| `Reponse` | la valeur (0 à 5) donnée à une question dans une évaluation |
| `PlanBienEtre` | explication du score et plan sur sept jours, généré par le LLM ou par la réponse de secours ; suivi des journées réalisées |
| `ServiceLLM` | dialogue avec Ollama : prompt, appel, interprétation, filtre des recommandations médicales, réponse de secours |
| `CodeOTP` «prévu» | code à usage unique de l'inscription : hachage, expiration, nombre d'essais ; `generer(compte)`, `verifier(code)`, `est_expire()` |
| `ServiceEmail` «prévu» | envoi du code par SMTP (`envoyer_code`, `est_configure`, `depuis_config`) ; sans serveur configuré, le code est écrit dans le journal |

| Relation | Lecture |
|---|---|
| `Utilisateur` → `Compte`, `Administrateur` → `Compte` (généralisations) | un utilisateur et un administrateur sont des comptes ; aucun n'est l'autre |
| `Utilisateur` ◆— `Evaluation` (1 — 0..\*) | un utilisateur possède ses évaluations, supprimées avec lui |
| `Evaluation` ◆— `Reponse` (1 — 5) | une évaluation est faite d'exactement cinq réponses |
| `Evaluation` ◆— `PlanBienEtre` (1 — 1) | chaque évaluation a son plan, et un seul |
| `Questionnaire` ◆— `Question` (1 — 5) | le WHO-5 est fait de ses cinq questions |
| `Reponse` — `Question` (0..\* — 1) | chaque réponse se rapporte à une question ; les cinq questions sont partagées par toutes les évaluations |
| `Evaluation` ⇢ `ServiceLLM` («use») | l'évaluation reçoit le service en paramètre pour produire son plan |
| `ServiceLLM` ⇢ `PlanBienEtre` («create») | le service fabrique les plans |
| `Utilisateur` ⇢ `ServiceEmail` («use», «prévu») | l'inscription envoie le code par le service |
| `Compte` 1 — 0..1 `CodeOTP` («prévu») | rôle `code_otp` : le code en attente de confirmation |

## 4. Conformité entre la conception et le code

Le test `tests/test_conformite_uml.py` de la branche `main` lit le fichier `WellMind-Lab.mdj` et vérifie
que les neuf classes, leurs attributs, leurs méthodes, les paramètres et leurs valeurs par défaut, les rôles
d'association, les deux héritages, les dépendances dessinées et les stéréotypes «ajout» sont exactement
ceux du code Python. La conception et le code ne peuvent donc pas diverger sans que la suite de tests
échoue.

Équipe : Halima Lena Camara, Joseph Auryl Akakpo.
