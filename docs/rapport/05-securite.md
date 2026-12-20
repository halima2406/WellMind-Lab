# 5. Sécurité de l'application

Le sujet demande de « sécuriser l'authentification et les accès : mots de passe hachés,
sessions, validation des saisies et protection des données de chaque utilisateur ». Cette
partie détaille les quatre mécanismes mis en place et montre, pour chacun, l'extrait de code
qui le réalise et le test qui le vérifie.

## 5.1 Hachage des mots de passe

Aucun mot de passe n'est stocké en clair. La méthode `definir_mot_de_passe()` enregistre
uniquement un haché PBKDF2-SHA256 avec un sel aléatoire, produit par Werkzeug. La
vérification compare le haché stocké au mot de passe saisi, sans jamais reconstruire le mot
de passe original.

![Hachage, vérification et connexion (app/models/compte.py, lignes 63 à 70)](../captures/code/compte-mot-de-passe.png)

Le test `test_le_mot_de_passe_est_hache_et_jamais_stocke_en_clair` crée un compte et vérifie
que la colonne `mot_de_passe_hash` ne contient pas le mot de passe en clair, qu'elle commence
par le préfixe `pbkdf2:sha256$` et que `verifier_mot_de_passe()` reconnaît le bon mot de passe
et refuse un mauvais.

PBKDF2-SHA256 a été préféré à scrypt parce que scrypt n'est pas disponible sur toutes les
installations Python (il dépend d'OpenSSL ≥ 1.1). Ce choix est consigné dans la constante
`METHODE_HACHAGE` pour être facile à changer.

## 5.2 Sessions et contrôle d'accès

La gestion des sessions repose sur Flask-Login. Après vérification du mot de passe,
`se_connecter()` appelle `login_user()`, qui crée un cookie de session signé par la clé
secrète de l'application. Les pages protégées utilisent le décorateur `@login_required` :
toute requête sans session valide est redirigée vers `/connexion`.

![La route de connexion : compte désactivé prévenu, message générique sinon (app/routes/authentification.py, lignes 105 à 135)](../captures/code/authentification-connexion.png)

### Règles simples sur la session

Quatre règles, volontairement légères et toutes testées dans `tests/test_sessions.py`, complètent
Flask-Login :

- **Le cookie est protégé et limité dans le temps** : `HttpOnly` (inaccessible au JavaScript de la
  page), `SameSite=Lax` (jamais envoyé depuis un autre site) et expiré après trente minutes sans
  activité ; chaque page visitée prolonge la session.
- **La session est renouvelée à la connexion et vidée à la déconnexion** (`session.clear()` dans
  `se_connecter()` et `se_deconnecter()`) : rien d'une session antérieure ne survit et un ancien
  cookie ne vaut plus rien.
- **Les pages vues en étant connecté ne sont pas gardées par le navigateur** (`Cache-Control:
  no-store`, posé par `after_request`). Après une déconnexion, le bouton « retour » redemande la page
  au serveur, qui renvoie vers la connexion au lieu d'afficher une copie de l'historique. Un lien
  copié dans un autre navigateur, sans cookie, est lui aussi renvoyé vers la connexion.
- **Le retour vers la page demandée est encadré.** Quand une page protégée est demandée sans
  session, l'adresse est reprise dans le paramètre `next` et la connexion y ramène. Ce retour n'est
  fait que vers une page de ce site, jamais vers une autre adresse, et jamais vers une action
  (formulaire POST) : une action tentée après l'expiration de la session n'est pas rejouée.

![Redirection vers la connexion et retour « next » encadré (app/routes/authentification.py, lignes 12 à 30)](../captures/code/authentification-connexion-requise.png)

Nous avions d'abord lié la session au navigateur qui l'avait ouverte (empreinte de l'adresse et du
navigateur vérifiée à chaque requête). Cette règle, plus lourde que nécessaire pour une application
pédagogique, a été retirée : elle est sensible aux changements d'adresse et le reste des règles
suffit au besoin exprimé.

Un compte désactivé par un administrateur ne peut plus se connecter : la condition
`not self.actif` refuse la connexion même si le mot de passe est correct. De plus, la
propriété `is_active` (exigée par Flask-Login) renvoie `self.actif and self.email_verifie`, ce qui invalide la
session d'un compte désactivé après coup, et interdit toute session à un compte dont l'adresse n'est pas vérifiée : Flask-Login recharge l'utilisateur à chaque
requête via `charger_compte()` et refuse les sessions dont `is_active` est faux.

![Déconnexion et propriété is_active lue par Flask-Login (app/models/compte.py, lignes 81 à 89)](../captures/code/compte-is-active.png)

Le message affiché dépend de ce que la personne a prouvé. Si l'adresse est inconnue ou le mot
de passe faux, le message reste générique (« adresse e-mail ou mot de passe incorrect ») : on ne
révèle pas si un compte existe. Si le mot de passe est correct mais le compte désactivé, la
personne est bien le titulaire : la page lui dit alors clairement que son compte a été
désactivé, que ses données sont conservées, et lui propose de demander la réactivation. Le
compte concerné est mémorisé dans la session signée, jamais le mot de passe, et la demande
(`Utilisateur.demander_reactivation()`, réservée aux utilisateurs : un administrateur désactivé s'adresse à un autre administrateur) n'est acceptée que dans cette session. Le test
`test_connexion_signale_un_compte_desactive_au_titulaire` vérifie les deux messages.

![Connexion d'un compte désactivé](../captures/13-connexion-compte-desactive.png)

### Vérification de l'adresse e-mail à l'inscription par code OTP («ajout»)

| Étape | Mécanisme | Code |
|---|---|---|
| Inscription | compte créé, `email_verifie = False`, code généré et envoyé | `Utilisateur.demander_code_otp(service)` |
| Code | six chiffres tirés par `secrets.randbelow`, stocké **haché** (PBKDF2-SHA256 salé), expiration à dix minutes, au plus un code par compte (le nouveau remplace l'ancien) | `CodeOTP.generer(compte)` |
| Saisie | chaque essai est compté ; au troisième essai faux ou après dix minutes, le code est refusé même s'il est bon | `CodeOTP.verifier(code)`, `est_expire()` |
| Confirmation | `email_verifie = True`, ligne `code_otp` supprimée ; la personne se connecte ensuite normalement | `Utilisateur.confirmer_email(code)` |
| Session | le compte en attente est mémorisé dans la session signée (`verification_pour`), jamais le code ; la page de saisie n'existe que dans cette session | `/inscription/verifier`, `/inscription/renvoyer` |
| Connexion avant confirmation | mot de passe correct et adresse non vérifiée : nouveau code envoyé et retour à la saisie ; mot de passe faux : message générique habituel | route `/connexion` |
| Envoi | SMTP avec STARTTLS et authentification ; sans serveur configuré, code écrit dans le journal et affiché à l'écran (installation locale, tests) | `ServiceEmail.envoyer_code()` |

![Classe CodeOTP : génération, hachage, expiration, essais (app/models/code_otp.py, lignes 19 à 62)](../captures/code/code-otp-classe.png)

![Routes de saisie et de renvoi du code (app/routes/authentification.py, lignes 77 à 103)](../captures/code/authentification-verifier.png)

![Service d'envoi : SMTP ou journal (app/services/service_email.py, lignes 12 à 51)](../captures/code/service-email.png)

Les quatorze tests de `tests/test_otp.py` couvrent le code (longueur, hachage, essais, expiration, remplacement),
les deux méthodes de `Utilisateur`, le refus de session avant confirmation, le parcours web complet (inscription,
mauvais code 400, bon code, connexion), le renvoi, le code épuisé, la connexion d'un compte non vérifié et le
service e-mail (journal sans serveur, SMTP simulé avec serveur).

### Protection CSRF

Tous les formulaires et appels POST portent un jeton de session (`app/csrf.py`) : champ caché `csrf_token`
ou en-tête `X-CSRF-Token`, comparé au jeton de la session signée avant toute route ; une requête sans jeton
ou avec un jeton faux reçoit 403. Vérifié par quatre tests de `tests/test_sessions.py` (`test_post_sans_jeton_csrf_refuse`,
`test_jeton_csrf_invalide_refuse`, jeton accepté en champ et en en-tête).

Les pages d'administration ajoutent un second niveau de contrôle. Le décorateur
`administrateur_requis` vérifie que l'utilisateur connecté est un administrateur ; sinon, il
renvoie une erreur 403 :

![Le décorateur qui réserve les pages d'administration (app/routes/administration.py, lignes 16 à 26)](../captures/code/administration-requis.png)

Les tests `test_anonyme_redirige_vers_connexion` et `test_utilisateur_simple_recoit_403`
vérifient ces deux niveaux : un visiteur anonyme est redirigé, un utilisateur simple reçoit
une erreur 403.

## 5.3 Validation des saisies

Toutes les saisies sont validées côté serveur, dans les méthodes du modèle et non dans les
routes. La méthode `creer_compte()` vérifie quatre règles avant d'enregistrer un compte :

| Règle | Vérification | Message d'erreur |
|---|---|---|
| Nom et prénom obligatoires | `not nom or not prenom` | « Le nom et le prénom sont obligatoires. » |
| Adresse e-mail valide | regex `^[^@\s]+@[^@\s]+\.[^@\s]+$` | « L'adresse e-mail n'est pas valide. » |
| Mot de passe ≥ 8 caractères | `len(mot_de_passe) < 8` | « Le mot de passe doit contenir au moins 8 caractères. » |
| Adresse e-mail unique | `query.filter_by(email=email)` | « Un compte existe déjà avec cette adresse e-mail. » |
| Code de vérification («ajout») | six chiffres, haché comparé, dix minutes, trois essais | « Code incorrect. » ou « Ce code n'est plus valable : demandez-en un nouveau. » (400) |

L'adresse e-mail est normalisée en minuscules avant enregistrement (`email.strip().lower()`),
ce qui empêche les doublons liés à la casse.

Le questionnaire est validé par `Questionnaire.valider_reponses()` : exactement cinq réponses
entières comprises entre 0 et 5. Le calcul du score refuse une évaluation incomplète
(`calculer_score()` lève `ValueError` si les réponses ne sont pas toutes valides). Les tests
paramétrés `test_valider_reponses_refuse_les_saisies_incorrectes` couvrent huit cas limites :
`None`, liste vide, trop ou trop peu de valeurs, valeurs hors bornes, flottants, booléens.

Les messages flash sont affichés avec la catégorie `erreur` et le formulaire est renvoyé
prérempli, pour que l'utilisateur corrige sans tout retaper.

## 5.4 Protection des données de chaque utilisateur

Chaque utilisateur ne peut consulter que ses propres évaluations. La méthode
`consulter_resultat()` vérifie que l'évaluation demandée appartient bien à l'utilisateur
connecté :

![Chaque utilisateur ne voit que ses évaluations (app/models/utilisateur.py, lignes 66 à 77)](../captures/code/utilisateur-consulter.png)

Le test `test_consulter_resultat_protege_les_donnees_de_chacun` crée deux utilisateurs, fait
passer le questionnaire à l'un et vérifie que l'autre reçoit une erreur en tentant de
consulter le résultat. Ce même contrôle est exercé par la route `/resultats/<id>` : la page
renvoie une erreur 404 (et non 403, pour ne pas révéler l'existence de l'évaluation).

Le message d'erreur est volontairement identique, qu'il s'agisse d'une évaluation inexistante
ou d'une évaluation qui ne lui appartient pas : un attaquant ne peut pas distinguer les deux
cas.

La connexion elle-même suit la même logique : `test_connexion_refusee_sans_reveler_si_l_adresse_existe`
vérifie que le message est identique, que l'adresse existe ou non (« Identifiants incorrects »),
pour empêcher l'énumération des comptes.

## 5.5 Gestion des comptes par l'administrateur

L'administrateur peut lister, filtrer, désactiver, réactiver et supprimer les comptes depuis la
page `/admin/comptes`. La page signale les demandes de réactivation en attente, et la suppression
passe par une boîte de confirmation qui détaille ce qui sera effacé (compte, évaluations, plans)
et rappelle que l'action est définitive.

![Page d'administration](../captures/09-administration.png)

![Recherche d'un compte](../captures/10-administration-recherche.png)

![Confirmation détaillée avant une suppression définitive](../captures/11-administration-confirmation.png)

Deux garde-fous empêchent un administrateur de se couper l'accès :

![Les méthodes de gestion des comptes et leurs garde-fous (app/models/utilisateur.py, lignes 60 à 100)](../captures/code/administrateur-classe.png)

La suppression efface le compte et, par composition (cascade SQLAlchemy), toutes ses
évaluations, réponses et plans. Le test `test_supprimer_un_compte_supprime_ses_evaluations` le
vérifie en comptant les évaluations avant et après la suppression.

Le premier administrateur est créé par la commande `flask creer-admin`, qui demande nom,
prénom, e-mail et mot de passe en ligne de commande. Il n'existe aucun moyen de devenir
administrateur depuis le site : c'est un choix délibéré pour éviter l'élévation de privilèges.

## 5.6 Séparation des rôles

Le compte administrateur sert à gérer les comptes et à rien d'autre. Il ne peut ni répondre au
questionnaire, ni consulter des résultats ou un historique : ces pages lui renvoient une erreur
403. Surtout, la classe `Administrateur` ne possède pas ces méthodes : elle hérite de `Compte`
(connexion, mot de passe, état actif) et non d'`Utilisateur`, si bien qu'un appel direct à
`repondre_questionnaire()` sur un administrateur n'existe tout simplement pas (`test_roles.py`).

![Les pages de bien-être sont fermées aux administrateurs (app/routes/questionnaire.py, lignes 23 à 29)](../captures/code/questionnaire-refus-admin.png)

Le menu et l'accueil s'adaptent au rôle. Ainsi, le compte qui détient les droits techniques ne
contient aucune donnée sensible de bien-être, ce qui renforce la protection des données de
chaque utilisateur demandée par le sujet. Tests : `tests/test_roles.py`.

## 5.7 Résumé

| Exigence du sujet | Mécanisme | Vérifié par |
|---|---|---|
| Mots de passe hachés | PBKDF2-SHA256 salé, `definir_mot_de_passe()` | `test_le_mot_de_passe_est_hache_et_jamais_stocke_en_clair` |
| Sessions | Flask-Login, `@login_required`, cookie signé, `HttpOnly`, `SameSite`, 30 minutes, vidée à la déconnexion, pages connectées jamais en cache, retour `next` encadré | `test_connexion_et_deconnexion`, `tests/test_sessions.py` |
| Validation des saisies | `creer_compte()`, `valider_reponses()`, `calculer_score()` | `test_saisies_invalides_refusees`, `test_valider_reponses_*` |
| Protection des données | `consulter_resultat()` vérifie `utilisateur_id` ; page 404 | `test_consulter_resultat_protege_les_donnees_de_chacun`, `test_resultats_d_un_autre_utilisateur_introuvables` |
| Gestion des comptes | `Administrateur`, décorateur `administrateur_requis`, 403 | `test_administrateur.py`, `test_pages_admin.py` |
| Séparation des rôles | `Administrateur` hérite de `Compte`, pas d'`Utilisateur` : aucune méthode de bien-être ; pages fermées (403) | `test_roles.py` |
| Compte désactivé | message explicite seulement si le mot de passe est bon ; demande de réactivation liée à la session | `test_connexion_signale_un_compte_desactive_au_titulaire`, `test_demande_de_reactivation_depuis_la_page_de_connexion` |
| Adresse e-mail vérifiée (ajout) | code OTP haché, dix minutes, trois essais ; `is_active` faux avant confirmation | `tests/test_otp.py` (14 tests) |
| CSRF | jeton de session sur chaque POST, 403 sinon | `test_post_sans_jeton_csrf_refuse`, `test_jeton_csrf_invalide_refuse` |
