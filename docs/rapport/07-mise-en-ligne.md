# 7. Mise en ligne : hébergement, API et clés (ajout)

Site : **https://wellmind-lab.onrender.com**. Le sujet demande une application locale ; la mise en ligne
épargne l'installation d'Ollama et d'un modèle de 2,5 Go à qui évalue le projet. Le code est le même en
local et en ligne : seules des variables d'environnement changent.

## 7.1 Architecture en ligne

| Brique | Service | Offre | Rôle |
|---|---|---|---|
| Serveur web | **Render** (Web Service, Python 3.12) | gratuite | `gunicorn "app:create_app()"` ; HTTPS ; redéploiement à chaque push sur `main` ; veille après 15 min sans visite (première page ≈ 1 min) |
| Base de données | **Neon** (PostgreSQL) | gratuite | le disque de Render est effacé à chaque déploiement : SQLite y perdrait tout |
| Modèle de langage | **Groq** (API au format OpenAI) | gratuite, sans carte | modèle open source **gpt-oss-20b** (OpenAI, Apache 2.0) ; 1 à 3 s par plan |
| E-mail | serveur **SMTP** (Brevo, 300 e-mails/jour, ou Gmail avec mot de passe d'application) | gratuite | code de vérification de l'inscription |
| Code et CI | **GitHub**, GitHub Actions | — | tests à chaque push et pull request |

Fichiers : `render.yaml` (service, commandes, variables), `Procfile` (`web: gunicorn "app:create_app()" --bind 0.0.0.0:$PORT`),
`requirements.txt` (gunicorn, psycopg).

## 7.2 Variables d'environnement et clés

Aucune clé n'est dans le dépôt : elles sont saisies dans l'onglet Environment de Render (`sync: false`
dans `render.yaml`) et transmises entre membres par canal privé.

| Variable | Valeur en ligne | Origine | Code qui la lit |
|---|---|---|---|
| `WELLMIND_SECRET_KEY` | générée par Render | `generateValue: true` | `Config.SECRET_KEY` (signature des sessions et du jeton CSRF) |
| `WELLMIND_HTTPS` | `1` | — | cookie de session `Secure` |
| `WELLMIND_DATABASE_URI` | `postgresql://…?sslmode=require` | tableau de bord Neon | `uri_base_de_donnees()` réécrit le préfixe en `postgresql+psycopg://` |
| `WELLMIND_ADMIN_EMAIL`, `_MOT_DE_PASSE`, `_NOM`, `_PRENOM` | premier administrateur | choisis par l'équipe | `creer_admin_depuis_config()` au démarrage, une seule fois |
| `LLM_API` | `openai` | — | `ServiceLLM.api` : format des requêtes |
| `OLLAMA_URL` | `https://api.groq.com/openai/v1` | — | base des routes `/models`, `/chat/completions` |
| `OLLAMA_MODELE` | `openai/gpt-oss-20b` | console.groq.com/docs/models | champ `model` |
| `OLLAMA_CLE` | clé `gsk_…` | console.groq.com/keys | `_en_tetes()` : `Authorization: Bearer` |
| `OLLAMA_DELAI_MAX` | `90` | — | délai `requests` |
| `MAIL_HOTE`, `MAIL_PORT` | `smtp-relay.brevo.com`, `587` | compte Brevo | `ServiceEmail` STARTTLS |
| `MAIL_EXPEDITEUR`, `MAIL_CLE` | adresse expéditrice (= identifiant SMTP), clé SMTP | compte Brevo | `ServiceEmail.envoyer_code()` |

En local, aucune de ces variables n'est nécessaire : SQLite, Ollama sans clé, code OTP affiché à l'écran.

## 7.3 Ce que la mise en ligne a changé dans le code

| Besoin | Modification | Test |
|---|---|---|
| PostgreSQL | `uri_base_de_donnees()` dans `config.py` ; dépendance psycopg 3 | `test_deploiement.py` : URI adaptée |
| Modèle hébergé | `ServiceLLM.cle`, `api` ; `appeler_modele()` délègue à `_appeler_ollama()` (`/api/chat`) ou `_appeler_openai()` (`/chat/completions`, `response_format json_object`, `reasoning_effort low`) ; `est_disponible()` lit `/models` ; `_interpreter()` extrait le JSON d'un texte | clé en Bearer, requête OpenAI, lecture de `/models`, extraction JSON |
| Administrateur sans terminal | `creer_admin_depuis_config()` | créé une seule fois |
| HTTPS | cookie `Secure` si `WELLMIND_HTTPS=1` | cookie sécurisé |
| CSRF | `app/csrf.py`, jeton sur chaque POST | `test_sessions.py` |
| E-mail | `ServiceEmail.depuis_config()` lit `MAIL_*` | `test_otp.py` |

17 tests dans `tests/test_deploiement.py`. Sur le diagramme de classes, `cle`, `api`, `_en_tetes()`,
`_appeler_ollama()`, `_appeler_openai()` portent le stéréotype «ajout».

## 7.4 Historique du choix du modèle en ligne

| Option | Résultat |
|---|---|
| Ollama sur Render | impossible : qwen3:4b demande ~4 Go de mémoire, l'instance gratuite en a 512 Mo |
| Ollama Cloud (`ollama.com`, format Ollama) | fonctionne techniquement, mais facturation à l'usage dès le premier appel |
| Groq, `qwen/qwen3-32b` | modèle retiré du catalogue en juillet 2026 |
| **Groq, `openai/gpt-oss-20b`** | retenu : open source, gratuit, JSON fiable, 1,6 s mesuré de bout en bout |

Le sujet impose un modèle *open source*, pas un lieu d'exécution ; en local, Qwen3-4B via Ollama reste la
configuration par défaut.

## 7.5 Procédure de déploiement

1. Compte Render relié au dépôt GitHub ; « New Web Service » lit `render.yaml`.
2. Neon : créer le projet, copier l'URI de connexion dans `WELLMIND_DATABASE_URI`.
3. Groq : créer une clé sur console.groq.com/keys → `OLLAMA_CLE`.
4. Brevo (ou Gmail) : clé SMTP → `MAIL_HOTE`, `MAIL_EXPEDITEUR`, `MAIL_CLE`.
5. Renseigner `WELLMIND_ADMIN_*`, déployer. Au premier démarrage : `db.create_all()`, `completer_schema()`,
   `creer_admin_depuis_config()`.
6. Vérifier : inscription → e-mail reçu → code → connexion → questionnaire → plan généré par gpt-oss-20b.

Révocation : une clé compromise se régénère sur la console du fournisseur et se remplace dans Render,
sans toucher au code.
