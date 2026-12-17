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

```python
# app/models/compte.py
METHODE_HACHAGE = "pbkdf2:sha256"

def definir_mot_de_passe(self, mot_de_passe):
    """Enregistre uniquement le haché du mot de passe : PBKDF2-SHA256 avec sel aléatoire."""
    self.mot_de_passe_hash = generate_password_hash(mot_de_passe, method=METHODE_HACHAGE)

def verifier_mot_de_passe(self, mot_de_passe):
    return check_password_hash(self.mot_de_passe_hash, mot_de_passe or "")
```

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

```python
# app/models/compte.py
def se_connecter(self, mot_de_passe):
    """Ouvre la session si le mot de passe est bon et le compte actif."""
    if not self.actif or not self.verifier_mot_de_passe(mot_de_passe):
        return False
    session.clear()  # nouvelle session à chaque connexion : rien de l'ancienne ne survit
    session.permanent = True  # la durée de vie configurée (30 minutes) s'applique
    login_user(self)
    return True
```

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

```python
# app/routes/authentification.py
@login_manager.unauthorized_handler
def connexion_requise():
    flash("Connectez-vous pour accéder à cette page.", "info")
    if request.method == "GET":
        return redirect(url_for("auth.connexion", next=request.full_path.rstrip("?")))
    return redirect(url_for("auth.connexion"))
```

Nous avions d'abord lié la session au navigateur qui l'avait ouverte (empreinte de l'adresse et du
navigateur vérifiée à chaque requête). Cette règle, plus lourde que nécessaire pour une application
pédagogique, a été retirée : elle est sensible aux changements d'adresse et le reste des règles
suffit au besoin exprimé.

Un compte désactivé par un administrateur ne peut plus se connecter : la condition
`not self.actif` refuse la connexion même si le mot de passe est correct. De plus, la
propriété `is_active` (exigée par Flask-Login) renvoie `self.actif`, ce qui invalide la
session d'un compte désactivé après coup : Flask-Login recharge l'utilisateur à chaque
requête via `charger_compte()` et refuse les sessions dont `is_active` est faux.

```python
# app/models/compte.py
@property
def is_active(self):
    """Flask-Login refuse les sessions des comptes désactivés."""
    return self.actif
```

Le message affiché dépend de ce que la personne a prouvé. Si l'adresse est inconnue ou le mot
de passe faux, le message reste générique (« adresse e-mail ou mot de passe incorrect ») : on ne
révèle pas si un compte existe. Si le mot de passe est correct mais le compte désactivé, la
personne est bien le titulaire : la page lui dit alors clairement que son compte a été
désactivé, que ses données sont conservées, et lui propose de demander la réactivation. Le
compte concerné est mémorisé dans la session signée, jamais le mot de passe, et la demande
(`Utilisateur.demander_reactivation()`, réservée aux utilisateurs : un administrateur désactivé s'adresse à un autre administrateur) n'est acceptée que dans cette session. Le test
`test_connexion_signale_un_compte_desactive_au_titulaire` vérifie les deux messages.

![Connexion d'un compte désactivé](../captures/13-connexion-compte-desactive.png)

Les pages d'administration ajoutent un second niveau de contrôle. Le décorateur
`administrateur_requis` vérifie que l'utilisateur connecté est un administrateur ; sinon, il
renvoie une erreur 403 :

```python
# app/routes/administration.py
def administrateur_requis(vue):
    """Décorateur : connecté ET administrateur, sinon 403."""
    @wraps(vue)
    @login_required
    def verifier(*args, **kwargs):
        if not isinstance(current_user._get_current_object(), Administrateur):
            abort(403)
        return vue(*args, **kwargs)
    return verifier
```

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

```python
# app/models/utilisateur.py
def consulter_resultat(self, id_evaluation):
    """Retourne une de SES évaluations ; LookupError sinon (protection des données de chacun)."""
    evaluation = db.session.get(Evaluation, id_evaluation)
    if evaluation is None or evaluation.utilisateur_id != self.id:
        raise LookupError("Cette évaluation n'existe pas ou ne vous appartient pas.")
    return evaluation
```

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

```python
# app/models/utilisateur.py (classe Administrateur)
def desactiver_compte(self, compte):
    if compte.id == self.id:
        raise ValueError("Un administrateur ne peut pas désactiver son propre compte.")
    compte.actif = False
    if isinstance(compte, Utilisateur):
        compte.demande_reactivation = None
    db.session.commit()

def reactiver_compte(self, compte):
    compte.actif = True
    if isinstance(compte, Utilisateur):
        compte.demande_reactivation = None  # la demande est satisfaite
    db.session.commit()

def supprimer_compte(self, compte):
    if compte.id == self.id:
        raise ValueError("Un administrateur ne peut pas supprimer son propre compte.")
    db.session.delete(compte)
    db.session.commit()
```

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

```python
# app/routes/questionnaire.py
@bp.before_request
def refuser_aux_administrateurs():
    if isinstance(current_user._get_current_object(), Administrateur):
        abort(403)
```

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
