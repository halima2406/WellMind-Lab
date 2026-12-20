# Captures d'écran

Captures des pages de l'application, réalisées le 20 décembre 2026 sur la **version en ligne**
(https://wellmind-lab.onrender.com) : compte utilisateur réel de Halima Léna Camara, compte
administrateur `admin@wellmind-lab.fr`, compte jetable « Jean Martin » (supprimé ensuite) pour
l'inscription et la désactivation ; plan réellement généré par `openai/gpt-oss-20b` via Groq. Elles sont
utilisées par le rapport (`docs/rapport/`) et par le README. Elles sont reproductibles : script
Playwright, fenêtre de 1280 pixels, densité 2.

| Fichier | Page | Consigne du sujet |
|---|---|---|
| `01-accueil.png` | accueil, visiteur non connecté (démonstration du questionnaire en direct) | interface graphique |
| `02-inscription.png` | création de compte, mot de passe affiché grâce au bouton « œil » | inscription |
| `03-connexion.png` | connexion, avec l'identifiant administrateur fourni au correcteur | connexion, sessions |
| `04-accueil-connecte.png` | accueil, utilisatrice connectée | sessions |
| `05-questionnaire.png` | questionnaire WHO-5 officiel, une question par écran, panneau des étapes et échelle | questionnaire |
| `06-questionnaire-incomplet.png` | calcul demandé avec des réponses manquantes : retour à la question sans réponse (le serveur refuse aussi, code 400) | validation des saisies |
| `07-resultats-llm.png` | score, lecture OMS, réponses, explication et plan 7 jours générés par le LLM, suivi du plan | score, LLM, limites médicales |
| `08-historique.png` | historique des évaluations paginé, courbe d'évolution | historique |
| `09-administration.png` | gestion des comptes (administratrice) : compteurs, liste paginée, demande de réactivation, actions | gestion des comptes |
| `10-administration-recherche.png` | recherche instantanée d'un compte | gestion des comptes |
| `11-administration-confirmation.png` | confirmation détaillée avant une suppression définitive | gestion des comptes |
| `12-ressources.png` | page publique des lignes d'écoute | ajout de l'équipe |
| `13-connexion-compte-desactive.png` | connexion d'un compte désactivé : message explicite et demande de réactivation envoyée | ajout de l'équipe |
| `14-integration-continue.png` | GitHub Actions : les exécutions de la suite de tests, toutes vertes | tests |
| `15-verification-email.png` | vérification de l'adresse e-mail après l'inscription : saisie du code à six chiffres, essais restants, renvoi ; en ligne, le code arrive par e-mail (Brevo) | ajout de l'équipe (sécurité) |

## Captures du code (`code/`)

Chaque image montre un extrait **réel** d'un fichier du projet, avec son chemin et ses numéros de
ligne (rendu façon éditeur à partir du fichier lui-même, les 17, 18 et 20 décembre 2026). Elles illustrent les
parties 3 à 7 du rapport. Le nom de l'image dit la classe ou la méthode montrée
(`compte-classe.png`, `service-generer-plan.png`…).

## Captures du Terminal (`terminal/`)

Commandes exécutées dans le Terminal de la machine de développement le 17 décembre 2026, avec
leurs sorties réelles (texte relevé dans la fenêtre du Terminal puis rendu à l'identique) :

| Fichier | Étape |
|---|---|
| `01-environnement-python.png` | activation de l'environnement virtuel, installation des dépendances, versions |
| `02-ollama-installation.png` | version d'Ollama, serveur, `ollama pull qwen3:4b`, `ollama list` |
| `03-ollama-fiche-du-modele.png` | `ollama show qwen3:4b` |
| `04-ollama-generation.png` | un appel de génération à la main et la réponse du modèle |
| `05-creer-admin.png` | aide et exécution de `flask creer-admin` |
| `06-lancement.png` | `python run.py` |
| `07-pytest.png` | `python -m pytest -q`, 208 tests réussis |
| `08-base-de-donnees.png` | tables SQLite et schéma de la table `compte` |
| `09-git.png` | branches du dépôt et derniers commits |
| `10-ollama-api-tags.png` | réponse de l'API `/api/tags` |
