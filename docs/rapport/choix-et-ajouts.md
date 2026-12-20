# Annexe A. Choix de conception et ajouts au-delà du sujet

Cette annexe rassemble, pour chaque choix de conception et chaque ajout au-delà du sujet, la règle
retenue, sa justification, ses sources et l'endroit du code qui la porte. Ces notes ont été rédigées
au fil du développement, au moment de chaque décision.

## 1. Rythme conseillé : prochain point à 14 jours

- **Règle** : prochain questionnaire conseillé = date de la dernière évaluation + 14 jours.
  Constante `Evaluation.INTERVALLE_JOURS = 14`, fonction `prochain_point()` dans `app/routes/principal.py`.
- **Pourquoi** : le WHO-5 décrit les deux dernières semaines. Le repasser plus tôt mesure en partie la même
  période. L'OMS n'impose pas de fréquence ; la littérature recommande un intervalle régulier et montre
  qu'un intervalle court (quatre jours) ne fait pas bouger le score.
- **Le plan de 7 jours tient dans l'intervalle** : à 14 jours, les deux semaines évaluées contiennent le plan
  en entier, la nouvelle évaluation en mesure l'effet (bilan de fin de plan).
- **Ce n'est pas** un suivi médical : la date ne dépend pas du score, elle est la même pour tout le monde.
- **Rappel agenda** : fichier `.ics` (route `/historique/rappel.ics`) daté de ce prochain point, événement
  sur la journée entière, importable dans n'importe quel agenda. Aucun envoi d'e-mail, aucune donnée ne sort.
- Sources : guide clinique du WHO-5 (gesell.ai/blog/en/who-5-clinical-guide), psychapp.ca/blog/who5-wellbeing-index-clinical-use,
  projet pilote Salve Regina (digitalcommons.salve.edu/doctoral_dissertations/273).

## 2. Lecture des écarts : 10 points = évolution notable

- **Règle** : entre deux évaluations, un écart d'au moins 10 points est présenté comme « évolution notable »,
  en dessous comme « variations habituelles ». Constante `Evaluation.VARIATION_NOTABLE = 10`.
- **Pourquoi** : c'est le seuil retenu par les auteurs du WHO-5 comme changement cliniquement pertinent,
  appliqué au score sur 100 (fiche OMS en espagnol, reprise par les guides ci-dessus).
- Affichage : page résultats (encart variation) et historique (courbe avec la ligne du seuil OMS à 50).

## 3. Seuil OMS à 50 et lignes d'écoute

- **Règle** : score < 50 = « bien-être faible » (lecture OMS déjà imposée par le sujet). Dans ce cas, la page
  résultats ajoute l'encart « Besoin d'en parler ? » avec des lignes d'écoute réelles, vérifiées sur des sources
  officielles (sante.fr, info.gouv.fr) :
  09 72 39 40 50 SOS Amitié (écoute générale, 24 h/24) · 0 800 235 236 Fil Santé Jeunes (12-25 ans, 9 h-23 h) ·
  3114 numéro national de prévention du suicide (24 h/24) · service de santé étudiante · 15 / 112.
- **Pourquoi** : le sujet impose d'orienter vers un professionnel sans diagnostiquer ; les revues sur les
  applications de santé mentale concluent que le lien humain est le facteur décisif de leur utilité réelle.
- Page publique `/ressources`, lien dans le pied de page. Gabarit `_ressources.html`.

## 4. Note personnelle et plan personnalisé

- **Règle** : champ facultatif de 300 caractères au questionnaire (`Evaluation.commentaire`), transmis au modèle
  entre guillemets, avec la consigne explicite qu'il s'agit d'une information et non d'une instruction.
- **Pourquoi** : les revues de la littérature identifient « ajouter des notes personnelles à ses données »
  comme la première demande des utilisateurs ; un plan qui tient compte du contexte est plus suivi.
- **Sécurité** : nettoyage (`Evaluation.nettoyer_commentaire()`), longueur maximale refusée au-delà, filtre
  médical inchangé sur la réponse du modèle, test d'une note qui tente de détourner le modèle.
- Sources : revue Nature Digital Medicine 2021 (s41746-021-00386-8), scoping review 2024 (10.1080/0144929X.2024.2356630).

## 5. Suivi du plan et bilan de fin de plan

- **Règle** : chaque journée du plan peut être cochée (`PlanBienEtre.jours_realises`, `cocher_jour()`,
  `nb_jours_realises()`), taux affiché sur les résultats et l'historique. Sur la nouvelle évaluation, encart
  « Bilan de votre plan précédent : x jours sur 7 réalisés » relié à l'évolution du score.
- **Pourquoi** : le plan devient un outil et non un texte ; un programme court (7 jours) est le bon format,
  les études montrant que moins de 6 % des utilisateurs terminent un défi de 30 jours.
- Les phrases du bilan sont toujours bienveillantes, un plan peu suivi n'est jamais présenté comme un échec.

## 6. Score immédiat, plan généré en arrière-plan

- **Règle** : le score s'affiche dès l'envoi ; le plan est demandé au modèle depuis la page des résultats
  (route `/resultats/<id>/plan`, POST génère, GET interroge) et s'insère sans rechargement.
- **Pourquoi** : le modèle écrit environ 30 jetons par seconde sur un ordinateur portable, soit 10 à 14 s
  par plan. Réglages : réponses courtes (`LONGUEUR_MAX = 600` jetons), modèle gardé en mémoire 30 minutes.
- Si la page est quittée, la génération continue et le plan est disponible dans l'historique.
- **Modélisation** : la composition Evaluation ◆— PlanBienEtre est bien 1 — 1. Les quelques secondes de
  génération sont un détail d'exécution, pas de conception : toute évaluation a son plan, la réponse de
  secours le garantit même sans modèle.

## 7. Garde-fous du modèle de langage

- Format JSON strict, exactement sept journées non vides (sinon réponse refusée).
- Filtre médical sur la réponse (diagnostic, maladie, médicament, traitement) : réponse écartée.
- Langue : alphabet latin uniquement (Qwen glisse parfois un mot chinois), vouvoiement.
- Deux essais au plus, puis plan de secours écrit à la main (`reponse_de_secours()`), annoncé clairement.
- Pour un score < 50, le prompt exige une phrase qui invite à parler à un professionnel ou à un proche.

## 8. Choix techniques à rappeler

- Flask (léger, chaque classe UML devient une classe Python visible) plutôt que Django.
- SQLite : base relationnelle livrée avec Python, un fichier `instance/wellmind.db`, cinq tables = cinq
  classes avec identifiant ; changement de base possible par une variable d'environnement grâce à SQLAlchemy
  (PostgreSQL en ligne).
- Diagramme de classes identique au code : vérifié par un test Pytest (`tests/test_conformite_uml.py`).

## 9. Séparation des rôles : l'administrateur ne porte aucune donnée de bien-être

- **Règle** : un administrateur gère les comptes (lister, filtrer, désactiver, supprimer) et rien d'autre.
  Le questionnaire, les résultats, l'historique et le rappel agenda lui sont fermés (erreur 403), et la
  classe `Administrateur` ne possède pas ces méthodes. S'il veut essayer l'application, il crée un compte
  utilisateur, comme tout le monde.
- **Pourquoi** : dans un vrai service, la personne qui administre le système ne mélange pas son usage
  personnel et ses droits techniques. Le compte administrateur ne contient donc aucune donnée sensible,
  ce qui renforce la protection des données de chaque utilisateur demandée par le sujet.
- **Modélisation** : une classe abstraite `Compte` porte uniquement ce que les deux rôles partagent (identité,
  mot de passe haché, connexion, état actif) ; `Utilisateur` et `Administrateur` en héritent chacune de leur côté.
  Une première version faisait hériter Administrateur d'Utilisateur : l'administrateur héritait alors du
  questionnaire et de l'historique, ce qui était faux. Tests dans `tests/test_roles.py`.

## 10. Réactivation d'un compte et demande de réactivation

- **Règle** : l'administrateur peut réactiver un compte désactivé (`reactiver_compte()`), symétrique de
  la désactivation. Le titulaire d'un compte désactivé qui se connecte avec le bon mot de passe est prévenu
  clairement (son compte est désactivé, ses données sont conservées) et peut cliquer sur « Demander la
  réactivation » ; la demande est datée (`demande_reactivation`) et apparaît dans la gestion des comptes,
  à côté du bouton « Réactiver ». Le message n'est montré que si le mot de passe est correct : avec un
  mauvais mot de passe, le message reste générique, pour ne pas révéler l'existence d'un compte.
- **Pourquoi** : une désactivation qui ne se lève jamais n'est qu'une suppression lente. Deux options ont
  été comparées pour la demande : un e-mail à l'administrateur (simple, mais la demande sort de
  l'application et rien ne se voit en local) ou une demande enregistrée dans l'application (modélisable,
  stockée, testable, visible en démonstration). La seconde a été retenue, cohérente avec un projet qui
  tourne en local sans serveur d'envoi.
- **Modélisation** : cas d'utilisation « Réactiver un compte » (administrateur) et « Demander la
  réactivation de son compte » (utilisateur), attribut `demande_reactivation` et méthode
  `demander_reactivation()` sur `Utilisateur` (pas sur `Compte` : un administrateur désactivé s'adresse à un autre administrateur), méthode `reactiver_compte()` sur `Administrateur`, tous
  marqués «ajout». Tests dans `tests/test_utilisateur.py`, `tests/test_administrateur.py`,
  `tests/test_pages_admin.py`.

## 11. Page d'accueil avec démonstration du questionnaire

- **Règle** : la page d'accueil présente l'application comme une page vitrine : les cinq questions
  officielles avec des cases de 0 à 5, et le score qui se recalcule en direct (4 × somme, seuil de l'OMS),
  sans compte ni enregistrement. Suivent les trois étapes, un aperçu de la courbe d'évolution et du plan
  sur sept jours, et un rappel des limites (aucun diagnostic, aucun traitement, relais humain).
- **Pourquoi** : comprendre l'outil avant de s'inscrire, et montrer en une page ce que le projet réalise.
  Le calcul se fait dans le navigateur avec la même formule que le modèle `Evaluation.calculer_score()`.
- **Modélisation** : aucune classe nouvelle ; la page lit les questions du `Questionnaire` et le seuil de
  `Evaluation`. Rien n'est écrit en base.

## 12. Marquage des ajouts sur les diagrammes

- **Règle** : sur les diagrammes de cas d'utilisation et de classes, chaque cas, attribut ou méthode ajouté
  par l'équipe porte le stéréotype «ajout», et une note le rappelle sur chaque diagramme. Tout ce que
  l'application fait est sur les diagrammes, y compris les ajouts (suivi du plan, rappel calendrier, note
  personnelle, ressources d'écoute, démonstration, recherche d'un compte).
- **Pourquoi** : le sujet autorisait des ajouts personnels ; la convention permet de distinguer d'un coup
  d'œil la modélisation du cahier des charges et la valeur ajoutée du binôme.

## 13. Vérification de l'adresse e-mail par code OTP, à l'inscription seulement

- **Règle** : à l'inscription, un code à six chiffres est envoyé à l'adresse saisie ; le compte existe mais
  aucune session ne s'ouvre avant la confirmation (`is_active` faux). Dix minutes, trois essais, renvoi possible.
  La connexion n'est pas concernée : pas de second facteur à chaque connexion.
- **Pourquoi** : le sujet demande de « sécuriser l'authentification » et de protéger les données de chacun ;
  une adresse vérifiée garantit que la personne qui s'inscrit contrôle bien l'adresse du compte, et rend
  possible une future notification des demandes de réactivation.
- **Sans serveur e-mail** : le code est journalisé et affiché à l'écran, pour que l'application reste utilisable
  en local sans configuration ; en ligne, un serveur SMTP gratuit suffit.
- **Modélisation** : classes `CodeOTP` et `ServiceEmail`, attribut `Compte.email_verifie`, méthodes
  `Utilisateur.demander_code_otp(service)` et `confirmer_email(code)`, cas d'utilisation inclus dans « Créer un
  compte », acteur secondaire « Serveur e-mail » ; tout en «ajout».

## 14. Mise en ligne

- **Règle** : la même application tourne en local (SQLite, Qwen3-4B via Ollama) et en ligne (Render, PostgreSQL,
  modèle open source gpt-oss-20b hébergé par Groq) sans changer de code : seules des variables d'environnement
  diffèrent (partie 4.8).
- **Pourquoi** : épargner l'installation d'Ollama et d'un modèle de quatre gigaoctets à qui évalue le projet. Le
  sujet impose un modèle *open source*, pas un lieu d'exécution ; Qwen3-4B et Ollama n'y sont qu'un exemple.
- **Modélisation** : `ServiceLLM` reçoit `cle` et `api`, `appeler_modele()` délègue à `_appeler_ollama()` ou
  `_appeler_openai()` ; le reste du service (prompt, filtres, secours) est inchangé.
