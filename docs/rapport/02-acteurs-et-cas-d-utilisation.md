# 2. Acteurs et cas d'utilisation

La modélisation a été réalisée avec StarUML (fichier `docs/conception/WellMind-Lab.mdj`). Elle part
du cahier des charges : chaque fonctionnalité demandée devient un cas d'utilisation, et chaque
cas d'utilisation est ensuite réalisé par une méthode d'une classe (voir partie 3 et
`docs/correspondance.md`). Le modèle comporte un diagramme de contexte et deux diagrammes de
cas d'utilisation, un par acteur principal.

## 2.1 Les acteurs

| Acteur | Rôle | Type |
|---|---|---|
| **Utilisateur** | Personne qui crée un compte, répond au questionnaire WHO-5, consulte son score, son plan et son historique. | principal |
| **Administrateur** | Personne chargée de la gestion des comptes : il consulte la liste des comptes, les filtre, désactive, réactive ou supprime un compte. Il n'est **pas** un utilisateur : les deux acteurs partagent seulement un compte de connexion (classe `Compte`, partie 3). | principal |
| **LLM** | Modèle de langage open source (Qwen3-4B exécuté localement par Ollama ; gpt-oss-20b hébergé par Groq en ligne). Il ne déclenche rien de lui-même : le système le sollicite pour expliquer un score et produire le plan sur sept jours. | secondaire |
| **Serveur e-mail** «ajout» | Serveur SMTP que le système sollicite pour envoyer le code de vérification à l'inscription. Sans serveur configuré (installation locale), le code est affiché à l'écran. | secondaire |

Le LLM est un acteur **secondaire** : il est dessiné à droite du système et relié uniquement au
cas d'utilisation « Générer l'explication et le plan 7 jours ». Ce choix traduit le sujet, qui
présente le modèle de langage comme un composant externe au service de l'application, et non
comme un utilisateur. Le serveur e-mail («ajout») est un second acteur secondaire, du même type : relié au
seul cas « Vérifier son adresse e-mail par code OTP ».

## 2.2 Le diagramme de contexte

![Diagramme de contexte](../conception/images/contexte.png)

Le diagramme de contexte situe le système WellMind-Lab, représenté par une boîte noire (son
intérieur n'est pas décrit ici), entre ses quatre acteurs, sans entrer dans les cas d'utilisation :
c'est le rôle des deux diagrammes suivants. L'Utilisateur et l'Administrateur, à gauche, dépendent
du système (flèches pointillées vers la boîte) : ils l'utilisent. Le système, lui, dépend de deux
services externes, à droite : le LLM, qu'il sollicite pour l'explication du score et le plan sur
sept jours, et le serveur e-mail («ajout»), qu'il sollicite pour envoyer le code de vérification
à l'inscription. Ce diagramme répond à la
première exigence du sujet (représenter les acteurs et le système) et fixe le périmètre : tout
ce qui n'y figure pas n'est pas développé.

## 2.3 Cas d'utilisation de l'Utilisateur

![Cas d'utilisation de l'utilisateur](../conception/images/cas-utilisation-utilisateur.png)

| Cas d'utilisation | Exigence du sujet | Relation |
|---|---|---|
| Créer un compte | inscription | `<<include>>` Vérifier son adresse e-mail par code OTP |
| Vérifier son adresse e-mail par code OTP «ajout» | — (ajout de l'équipe) | inclus par Créer un compte ; relié à l'acteur Serveur e-mail : code à six chiffres envoyé à l'adresse saisie, compte utilisable après confirmation |
| Se connecter | connexion, sessions | inclus par tous les cas protégés |
| Se déconnecter | sessions | — |
| Répondre au questionnaire WHO-5 | questionnaire officiel, score = 4 × somme | `<<include>>` Se connecter, `<<include>>` Générer l'explication et le plan 7 jours |
| Consulter ses résultats | page résultats | `<<include>>` Se connecter |
| Consulter l'historique de ses évaluations | historique | `<<include>>` Se connecter |
| Générer l'explication et le plan 7 jours | LLM | relié à l'acteur LLM ; `<<extend>>` Fournir la réponse de secours |
| Fournir la réponse de secours | LLM indisponible | étend le cas précédent |
| Demander la réactivation de son compte «ajout» | — (ajout de l'équipe) | depuis la page de connexion, compte désactivé et mot de passe vérifié |
| Suivre son plan sur 7 jours «ajout» | — (ajout de l'équipe) | `<<extend>>` Consulter ses résultats : cocher les journées réalisées, bilan du plan |
| Télécharger le rappel calendrier «ajout» | — (ajout de l'équipe) | `<<extend>>` Consulter l'historique : fichier `.ics` du prochain point |
| Ajouter une note personnelle «ajout» | — (ajout de l'équipe) | `<<extend>>` Répondre au questionnaire : note facultative transmise au modèle |
| Consulter les ressources d'écoute «ajout» | — (ajout de l'équipe) | page publique des lignes d'écoute |
| Essayer la démonstration du questionnaire «ajout» | — (ajout de l'équipe) | sur l'accueil, sans compte : score calculé en direct, rien n'est enregistré |

**Convention de lecture.** Sur tous les diagrammes, le stéréotype **«ajout»** marque ce que
l'équipe a ajouté au-delà du sujet (cas d'utilisation, attributs, méthodes) ; une note le
rappelle sur chaque diagramme. Tout ce qui ne porte pas ce stéréotype modélise une exigence du
sujet. Le prof distingue ainsi d'un coup d'œil la modélisation du cahier des charges et la
valeur ajoutée du binôme (annexe A).

Deux conventions UML structurent ce diagramme :

- **`<<include>>`** exprime une étape obligatoire. Répondre au questionnaire inclut toujours la
  connexion (seul un utilisateur authentifié peut répondre) et inclut toujours la génération du
  plan : dans l'application, le score s'affiche dès l'envoi du questionnaire et le plan est
  demandé au modèle dans la foulée, depuis la page des résultats, sans action supplémentaire de
  la personne (partie 6.1). Créer un compte inclut la vérification de l'adresse («ajout») : le
  compte est enregistré, mais aucune session ne peut s'ouvrir avant la confirmation du code (partie 5.2).
- **`<<extend>>`** exprime un comportement optionnel qui ne se déclenche que sous condition. La
  réponse de secours n'intervient que si le LLM est indisponible, s'il répond de façon
  inexploitable ou si sa réponse franchit la limite médicale. Dans le code, cette condition est
  portée par `ServiceLLM.generer_plan()`, qui appelle `reponse_de_secours()` dans ces trois cas.
  Les ajouts de l'équipe qui enrichissent une page existante (suivi du plan, rappel calendrier,
  note personnelle) sont eux aussi des extensions : la page fonctionne sans eux.

## 2.4 Cas d'utilisation de l'Administrateur

![Cas d'utilisation de l'administrateur](../conception/images/cas-utilisation-administrateur.png)

| Cas d'utilisation | Exigence du sujet | Relation |
|---|---|---|
| Se connecter / Se déconnecter | communs aux deux acteurs (classe `Compte`) | — |
| Répondre au questionnaire, consulter résultats et historique | **non accessibles** à l'administrateur (séparation des rôles) | refus 403 |
| Consulter la liste des comptes | gestion des comptes | `<<include>>` Se connecter |
| Filtrer par compte actif | gestion des comptes | `<<extend>>` Consulter la liste des comptes |
| Filtrer par compte désactivé | gestion des comptes | `<<extend>>` Consulter la liste des comptes |
| Rechercher un compte «ajout» | — (ajout de l'équipe) | `<<extend>>` Consulter la liste des comptes : recherche instantanée par nom ou e-mail |
| Désactiver un compte | gestion des comptes | `<<include>>` Se connecter |
| Réactiver un compte «ajout» | — (ajout de l'équipe) | `<<include>>` Se connecter |
| Supprimer un compte | gestion des comptes | `<<include>>` Se connecter |

Le sujet demande une « gestion des comptes » sans la détailler. Nous l'avons décomposée en
quatre actions concrètes, chacune vérifiable : lister, filtrer, désactiver, supprimer, auxquelles
nous avons ajouté la réactivation et la recherche d'un compte (stéréotype «ajout», voir ci-dessous). Les
filtres et la recherche sont des extensions de la consultation (ils sont facultatifs), tandis que la connexion
est incluse partout : aucune action d'administration n'est possible sans authentification, et
le code refuse l'accès (erreur 403) à un utilisateur connecté qui n'est pas administrateur.

**L'administrateur ne porte aucune donnée de bien-être.** Dans la vraie vie, la personne qui
administre un système ne mélange pas son usage personnel et ses droits techniques. Le compte
administrateur n'a donc accès qu'à la gestion des comptes : le questionnaire, les résultats et
l'historique lui sont fermés (erreur 403), et la classe `Administrateur` ne possède même pas ces
méthodes : `Utilisateur` et `Administrateur` héritent toutes deux d'une classe `Compte` (identité,
mot de passe haché, connexion, état actif) et non l'une de l'autre. S'il souhaite essayer
l'application, il crée un compte utilisateur comme tout le monde (annexe A, point 9).

La désactivation est distincte de la suppression : un compte désactivé conserve ses données
mais ne peut plus se connecter (`Compte.se_connecter()` refuse un compte dont l'attribut
`actif` est faux), alors que la suppression efface le compte et, par composition, toutes ses
évaluations.

**Réactiver un compte et demander sa réactivation («ajout»).** Une désactivation qui ne peut
jamais être levée n'est qu'une suppression lente. Nous avons donc ajouté le cas symétrique,
« Réactiver un compte », et, côté utilisateur, « Demander la réactivation de son compte » :
quand le titulaire d'un compte désactivé se connecte avec le bon mot de passe, la page le lui
dit clairement et lui propose un bouton ; la demande est datée et apparaît dans la gestion des
comptes, à côté du bouton « Réactiver ». Tout reste dans l'application : aucun e-mail n'est
nécessaire, ce qui est cohérent avec un projet qui tourne en local (annexe A, point 10).

## 2.5 Du diagramme au code

Chaque cas d'utilisation correspond à une méthode d'une classe et à une page de l'application.
Le tableau complet est tenu à jour dans `docs/correspondance.md` ; en voici l'essentiel :

| Cas d'utilisation | Méthode | Page |
|---|---|---|
| Créer un compte | `Compte.creer_compte()` (appelée sur `Utilisateur`) | `/inscription` |
| Vérifier son adresse e-mail par code OTP «ajout» | `Utilisateur.demander_code_otp(service)`, `confirmer_email(code)` ; `CodeOTP.generer()`, `verifier()` ; `ServiceEmail.envoyer_code()` | `/inscription/verifier`, `/inscription/renvoyer` |
| Se connecter | `Compte.se_connecter()` | `/connexion` |
| Répondre au questionnaire WHO-5 | `Utilisateur.repondre_questionnaire()` | `/questionnaire` |
| Générer l'explication et le plan 7 jours | `Evaluation.generer_plan()`, `ServiceLLM.generer_plan()` | `/resultats/<id>` |
| Fournir la réponse de secours | `ServiceLLM.reponse_de_secours()` | `/resultats/<id>` |
| Consulter ses résultats | `Utilisateur.consulter_resultat()` | `/resultats/<id>` |
| Consulter l'historique | `Utilisateur.consulter_historique()` | `/historique` |
| Gestion des comptes | `Administrateur.lister_comptes()`, `desactiver_compte()`, `supprimer_compte()` | `/admin/comptes` |
| Réactiver un compte «ajout» | `Administrateur.reactiver_compte()` | `/admin/comptes` |
| Demander la réactivation de son compte «ajout» | `Utilisateur.demander_reactivation()` | `/connexion` |
| Suivre son plan sur 7 jours «ajout» | `PlanBienEtre.cocher_jour()`, `nb_jours_realises()` | `/resultats/<id>` |
| Télécharger le rappel calendrier «ajout» | route `rappel_calendrier` (`Evaluation.INTERVALLE_JOURS`) | `/historique/rappel.ics` |
| Ajouter une note personnelle «ajout» | `Evaluation.commentaire`, `nettoyer_commentaire()` | `/questionnaire` |
| Consulter les ressources d'écoute «ajout» | gabarit `ressources.html` | `/ressources` |
| Essayer la démonstration du questionnaire «ajout» | gabarit `accueil.html` (calcul 4 × somme côté navigateur) | `/` |
| Rechercher un compte «ajout» | `Administrateur.lister_comptes(recherche)` | `/admin/comptes` |
