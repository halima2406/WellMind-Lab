# Annexe A. Choix de conception et ajouts au-delà du sujet

| N° | Ajout ou choix | Règle | Pourquoi | Code |
|---|---|---|---|---|
| 1 | Rythme de 14 jours | prochain point = dernière évaluation + 14 j ; rappel `.ics` | le WHO-5 couvre deux semaines ; le plan de 7 jours tient dans l'intervalle. Sources : guide clinique WHO-5 (gesell.ai), psychapp.ca | `Evaluation.INTERVALLE_JOURS`, `/historique/rappel.ics` |
| 2 | Écart notable à 10 points | ≥ 10 points = évolution notable | seuil des auteurs du WHO-5 (changement cliniquement pertinent) | `Evaluation.VARIATION_NOTABLE` |
| 3 | Lignes d'écoute | score < 50 : encart avec 3114, SOS Amitié 09 72 39 40 50, Fil Santé Jeunes 0 800 235 236, 15/112 | orienter sans diagnostiquer ; numéros vérifiés sur sante.fr, info.gouv.fr | `/ressources`, `_ressources.html` |
| 4 | Note personnelle | 300 caractères, citée au modèle comme information, pas comme consigne | première demande des utilisateurs (Nature Digital Medicine 2021) ; filtre médical inchangé | `Evaluation.commentaire`, `nettoyer_commentaire()` |
| 5 | Suivi du plan | journées cochables, taux, bilan à l'évaluation suivante | un programme court est suivi ; < 6 % terminent un défi de 30 jours | `PlanBienEtre.cocher_jour()`, `nb_jours_realises()` |
| 6 | Score immédiat, plan en arrière-plan | POST génère, GET interroge, insertion sans rechargement | 10 à 15 s de génération locale ; la composition 1 — 1 reste vraie | `/resultats/<id>/plan` |
| 7 | Garde-fous du modèle | JSON strict, sept journées, alphabet latin, vouvoiement, filtre médical, deux essais, secours | limite médicale du sujet | `ServiceLLM` |
| 8 | Flask + SQLAlchemy | chaque classe UML visible en Python ; base changée par une variable | lisibilité pour la correction ; PostgreSQL en ligne | `config.py` |
| 9 | Séparation des rôles | `Administrateur` hérite de `Compte`, pas d'`Utilisateur` ; pages 403 | le compte technique ne porte aucune donnée de bien-être | `test_roles.py` |
| 10 | Réactivation | `reactiver_compte()` ; demande datée par le titulaire (mot de passe vérifié), visible dans la gestion | une désactivation sans retour est une suppression lente ; demande stockée plutôt qu'e-mail, testable en local | `demande_reactivation`, `demander_reactivation()` |
| 11 | Démonstration sur l'accueil | cinq questions, score en direct, rien d'enregistré | comprendre l'outil avant de s'inscrire | `accueil.html` |
| 12 | Stéréotype «ajout» | tout ajout marqué sur les diagrammes, note de rappel | distinguer le sujet de la valeur ajoutée | `test_conformite_uml.py` |
| 13 | Code OTP à l'inscription | six chiffres hachés, 10 min, 3 essais ; aucune session avant confirmation ; pas de second facteur à chaque connexion | « sécuriser l'authentification » : l'adresse est bien contrôlée par la personne ; sans SMTP, code à l'écran | `CodeOTP`, `ServiceEmail`, `email_verifie` |
| 14 | CSRF | jeton de session sur chaque POST | nécessaire dès que le site est public | `app/csrf.py` |
| 15 | Version en ligne | même code, variables d'environnement ; Render, Neon, Groq, Brevo, compte de démonstration | épargner l'installation locale au correcteur ; le sujet impose un modèle open source, pas un lieu d'exécution | partie 7 |
