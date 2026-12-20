# 5. Sécurité

## 5.1 Mots de passe

`definir_mot_de_passe()` stocke un haché PBKDF2-SHA256 salé (Werkzeug, constante `METHODE_HACHAGE`) ;
`verifier_mot_de_passe()` compare sans jamais reconstruire le mot de passe.
Test : `test_le_mot_de_passe_est_hache_et_jamais_stocke_en_clair` (préfixe `pbkdf2:sha256$`).

![Hachage, vérification et connexion (app/models/compte.py, lignes 63 à 70)](../captures/code/compte-mot-de-passe.png)

## 5.2 Sessions et accès

| Règle | Mécanisme | Test |
|---|---|---|
| Session signée | Flask-Login `login_user()`, `SECRET_KEY`, `@login_required` → `/connexion` | `test_connexion_et_deconnexion` |
| Cookie | `HttpOnly`, `SameSite=Lax`, `Secure` en HTTPS, 30 min glissantes | `test_sessions.py` |
| Renouvellement | `session.clear()` à la connexion et à la déconnexion | `test_sessions.py` |
| Pas de cache | `Cache-Control: no-store` sur les pages connectées (bouton « retour » inopérant) | `test_sessions.py` |
| Retour `next` | vers une page du site seulement, jamais une action POST ni un autre domaine | `test_sessions.py` |
| Compte désactivé ou non vérifié | `is_active = actif and email_verifie`, relu à chaque requête par `charger_compte()` | `test_utilisateur.py`, `test_otp.py` |
| Message générique | « adresse e-mail ou mot de passe incorrect », identique que l'adresse existe ou non | `test_connexion_refusee_sans_reveler_si_l_adresse_existe` |
| CSRF | jeton de session (`app/csrf.py`) exigé sur chaque POST : champ `csrf_token` ou en-tête `X-CSRF-Token`, sinon 403 | `test_post_sans_jeton_csrf_refuse`, `test_jeton_csrf_invalide_refuse` |
| Administration | décorateur `administrateur_requis` → 403 | `test_utilisateur_simple_recoit_403` |

![La route de connexion (app/routes/authentification.py, lignes 105 à 135)](../captures/code/authentification-connexion.png)

![Redirection vers la connexion et retour « next » encadré (app/routes/authentification.py, lignes 12 à 30)](../captures/code/authentification-connexion-requise.png)

![Propriété is_active lue par Flask-Login (app/models/compte.py, lignes 81 à 89)](../captures/code/compte-is-active.png)

## 5.3 Vérification de l'adresse e-mail par code OTP («ajout»)

| Étape | Mécanisme | Code |
|---|---|---|
| Inscription | compte créé, `email_verifie = False`, code généré et envoyé | `Utilisateur.demander_code_otp(service)` |
| Code | six chiffres par `secrets.randbelow`, stocké haché (PBKDF2-SHA256), expiration 10 min, un seul code par compte | `CodeOTP.generer(compte)` |
| Saisie | essais comptés ; refusé après 3 essais ou 10 min, même s'il est bon | `CodeOTP.verifier()`, `est_expire()` |
| Confirmation | `email_verifie = True`, ligne `code_otp` supprimée | `Utilisateur.confirmer_email(code)` |
| Session | compte en attente dans la session signée (`verification_pour`), jamais le code | `/inscription/verifier`, `/inscription/renvoyer` |
| Connexion avant confirmation | mot de passe correct : nouveau code et retour à la saisie ; sinon message générique | `/connexion` |
| Envoi | API HTTP Brevo, repli SMTP (587 STARTTLS ou 465 SSL) ; sans clé ni expéditeur : journal + affichage à l'écran ; un échec d'envoi ne bloque pas l'inscription | `ServiceEmail.envoyer_code()` (partie 7.5) |

![Classe CodeOTP (app/models/code_otp.py, lignes 19 à 62)](../captures/code/code-otp-classe.png)

![Routes de saisie et de renvoi du code (app/routes/authentification.py, lignes 77 à 103)](../captures/code/authentification-verifier.png)

14 tests dans `tests/test_otp.py` : code, hachage, essais, expiration, remplacement, session refusée avant
confirmation, parcours web complet (inscription → mauvais code 400 → bon code → connexion), renvoi, SMTP simulé.

## 5.4 Validation des saisies

| Règle | Vérification | Message |
|---|---|---|
| Nom et prénom | `not nom or not prenom` | « Le nom et le prénom sont obligatoires. » |
| E-mail | regex `^[^@\s]+@[^@\s]+\.[^@\s]+$`, normalisé en minuscules | « L'adresse e-mail n'est pas valide. » |
| Mot de passe | `len < 8` | « Le mot de passe doit contenir au moins 8 caractères. » |
| Unicité | `filter_by(email=email)` | « Un compte existe déjà avec cette adresse e-mail. » |
| Réponses WHO-5 | cinq entiers de 0 à 5 (`valider_reponses()`, `calculer_score()` lève `ValueError`) | 400 |
| Note personnelle | `nettoyer_commentaire()` : espaces réduits, vide → NULL, > 300 → refusé | 400 |
| Code OTP | six chiffres, haché comparé, délai, essais | « Code incorrect. » (400) |

Tout est validé dans les méthodes du modèle, pas dans les routes. Huit cas limites paramétrés
(`test_valider_reponses_refuse_les_saisies_incorrectes`).

## 5.5 Données de chacun et rôles

`consulter_resultat()` vérifie `utilisateur_id` ; la page `/resultats/<id>` renvoie 404 (pas 403) pour une
évaluation d'autrui, sans révéler son existence. `Administrateur` hérite de `Compte`, pas d'`Utilisateur` :
aucune méthode de bien-être n'existe sur un administrateur, et les pages correspondantes renvoient 403.
Un administrateur ne peut ni se désactiver ni se supprimer. Le premier administrateur est créé hors du
site (`flask creer-admin` ou variables d'environnement en ligne).

![Chaque utilisateur ne voit que ses évaluations (app/models/utilisateur.py, lignes 66 à 77)](../captures/code/utilisateur-consulter.png)

![Le décorateur des pages d'administration (app/routes/administration.py, lignes 16 à 26)](../captures/code/administration-requis.png)

![Les pages de bien-être sont fermées aux administrateurs (app/routes/questionnaire.py, lignes 23 à 29)](../captures/code/questionnaire-refus-admin.png)

![Les méthodes de gestion des comptes et leurs garde-fous (app/models/utilisateur.py, lignes 78 à 117)](../captures/code/administrateur-classe.png)

Tests : `test_consulter_resultat_protege_les_donnees_de_chacun`, `test_resultats_d_un_autre_utilisateur_introuvables`,
`test_roles.py`, `test_administrateur.py`, `test_pages_admin.py`.
