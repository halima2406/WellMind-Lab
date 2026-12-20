# 7. Version en ligne : hébergement, API et clés (ajout)

## 7.1 Pourquoi une version en ligne

La version locale (partie 4) exige Python, Ollama et un modèle de 2,5 Go. Pour épargner ces installations
au correcteur, la même application est servie à l'adresse **https://wellmind-lab.onrender.com**, avec un
compte de démonstration créé au démarrage et l'inscription libre. Rien n'a été dupliqué : un seul code,
un seul dépôt, et des variables d'environnement qui désignent la base, le modèle et le serveur e-mail.

## 7.2 Architecture en ligne

| Brique | Service | Offre | Rôle |
|---|---|---|---|
| Serveur web | **Render** (Web Service, Python 3.12) | gratuite | `gunicorn "app:create_app()"` ; HTTPS ; redéploiement automatique à chaque push sur `main` ; veille après 15 min sans visite (première page ≈ 1 min) |
| Base de données | **Neon** (PostgreSQL) | gratuite | le disque de Render est effacé à chaque déploiement : SQLite y perdrait les comptes |
| Modèle de langage | **Groq** (API au format OpenAI) | gratuite, sans carte bancaire | modèle open source **gpt-oss-20b** (OpenAI, licence Apache 2.0) ; 1 à 3 s par plan |
| E-mail | **Brevo** : API HTTP, repli SMTP | gratuite (300 e-mails/jour) | code de vérification de l'inscription |
| Code et CI | **GitHub**, GitHub Actions | — | tests à chaque push et pull request |

Fichiers du dépôt : `render.yaml` (service, commandes de build et de démarrage, variables), `Procfile`
(`web: gunicorn "app:create_app()" --bind 0.0.0.0:$PORT`), `requirements.txt` (gunicorn, psycopg).

**HTTPS.** Render fournit et renouvelle le certificat TLS du domaine `onrender.com` et redirige tout appel
HTTP vers HTTPS : mots de passe, codes OTP et cookies de session ne circulent jamais en clair. Côté
application, `WELLMIND_HTTPS=1` active `SESSION_COOKIE_SECURE`, le navigateur n'envoie donc le cookie que
sur une connexion chiffrée (`test_deploiement.py`). Les appels sortants, Groq, Brevo et Neon, sont eux aussi
en HTTPS (ou TLS pour PostgreSQL).

## 7.3 Variables d'environnement et clés

Aucune clé n'est écrite dans le dépôt : `render.yaml` les déclare avec `sync: false`, elles sont saisies dans
l'onglet Environment de Render et transmises entre les membres par un canal privé. Une clé compromise se
régénère sur la console du fournisseur et se remplace dans Render, sans toucher au code.

| Variable | Valeur en ligne | Origine | Code qui la lit |
|---|---|---|---|
| `WELLMIND_SECRET_KEY` | générée par Render | `generateValue: true` | `Config.SECRET_KEY` : signature des sessions et du jeton CSRF |
| `WELLMIND_HTTPS` | `1` | — | cookie de session `Secure` |
| `WELLMIND_DATABASE_URI` | `postgresql://…?sslmode=require` | tableau de bord Neon | `uri_base_de_donnees()` réécrit le préfixe en `postgresql+psycopg://` |
| `WELLMIND_ADMIN_EMAIL`, `_MOT_DE_PASSE`, `_NOM`, `_PRENOM` | premier administrateur | choisis par l'équipe | `creer_admin_depuis_config()` au démarrage, une seule fois |
| `WELLMIND_DEMO_EMAIL`, `_MOT_DE_PASSE`, `_NOM`, `_PRENOM` | compte utilisateur de démonstration | choisis par l'équipe | `creer_demo_depuis_config()` au démarrage, une seule fois |
| `LLM_API` | `openai` | — | `ServiceLLM.api` : format des requêtes |
| `OLLAMA_URL` | `https://api.groq.com/openai/v1` | — | base des routes `/models` et `/chat/completions` |
| `OLLAMA_MODELE` | `openai/gpt-oss-20b` | console.groq.com/docs/models | champ `model` |
| `OLLAMA_CLE` | clé `gsk_…` | console.groq.com/keys | `_en_tetes()` : `Authorization: Bearer` |
| `OLLAMA_DELAI_MAX` | `90` | — | délai `requests` |
| `MAIL_CLE` | clé API Brevo (sert aussi de clé SMTP) | compte Brevo | `ServiceEmail.cle` : en-tête `api-key` ou mot de passe SMTP |
| `MAIL_EXPEDITEUR` | adresse « De : » validée chez Brevo | compte Brevo | `ServiceEmail.expediteur` |
| `MAIL_HOTE`, `MAIL_PORT`, `MAIL_UTILISATEUR` | `smtp-relay.brevo.com`, `587` ou `465`, identifiant SMTP | compte Brevo | repli SMTP de `ServiceEmail` |

En local, aucune de ces variables n'est nécessaire.

![Attributs du service, configuration et en-tête d'authentification (app/services/service_llm.py, lignes 49 à 65)](../captures/code/service-en-tetes.png)

## 7.4 Le modèle de langage en ligne

Ollama ne peut pas tourner sur Render : qwen3:4b demande environ 4 Go de mémoire, l'instance gratuite en
offre 512 Mo. Le sujet impose un modèle *open source*, pas un lieu d'exécution ; en ligne, `ServiceLLM`
interroge donc un modèle open source hébergé.

| Option étudiée | Résultat |
|---|---|
| Ollama Cloud (`ollama.com`, format Ollama) | fonctionne, mais facturation à l'usage dès le premier appel |
| Groq, `qwen/qwen3-32b` | modèle retiré du catalogue |
| **Groq, `openai/gpt-oss-20b`** | retenu : open source, gratuit, JSON fiable, 1,6 s mesuré de bout en bout |

`ServiceLLM` parle les deux formats : `appeler_modele()` délègue à `_appeler_ollama()` (`/api/chat`,
`format: json`, `think: false`) ou `_appeler_openai()` (`/chat/completions`, `response_format json_object`,
`reasoning_effort low`, `max_completion_tokens`) ; `est_disponible()` lit `/api/tags` ou `/models` ;
`_interpreter()` extrait l'objet JSON même entouré de texte. Prompt, filtres et secours sont identiques
dans les deux versions (partie 6).

## 7.5 L'e-mail de vérification en ligne

Les hébergeurs gratuits bloquent souvent les ports SMTP sortants. `ServiceEmail` envoie donc d'abord par
l'**API HTTP de Brevo** (`POST https://api.brevo.com/v3/smtp/email`, en-tête `api-key`, JSON `sender`, `to`,
`subject`, `textContent`), puis se replie sur **SMTP** si l'API échoue et qu'un hôte est renseigné
(STARTTLS sur 587, SSL sur 465, identifiant `MAIL_UTILISATEUR` ou l'expéditeur). `est_configure()` est vrai
dès qu'une clé et une adresse expéditrice existent ; sinon le code est journalisé et affiché à l'écran,
comme en local. Un échec d'envoi ne bloque jamais l'inscription : la page propose « Renvoyer un code ».

![ServiceEmail : attributs, configuration, condition d'envoi (app/services/service_email.py, lignes 14 à 36)](../captures/code/service-email.png)

![envoyer_code() : API Brevo d'abord, repli SMTP, sinon journal (app/services/service_email.py, lignes 76 à 92)](../captures/code/service-email-envoi.png)

## 7.6 Ce que la version en ligne a changé dans le code

| Besoin | Modification | Test |
|---|---|---|
| PostgreSQL | `uri_base_de_donnees()` dans `config.py` ; dépendance psycopg 3 | `test_deploiement.py` : URI adaptée |
| Modèle hébergé | `ServiceLLM.cle`, `api`, `_en_tetes()`, `_appeler_openai()`, lecture de `/models`, extraction du JSON | clé en Bearer, requête OpenAI, `/models`, JSON extrait |
| Administrateur et démo sans terminal | `creer_admin_depuis_config()`, `creer_demo_depuis_config()` | créés une seule fois |
| HTTPS | cookie `Secure` si `WELLMIND_HTTPS=1` | cookie sécurisé |
| CSRF | `app/csrf.py`, jeton sur chaque POST | `test_sessions.py` |
| E-mail | `ServiceEmail` : API Brevo, repli SMTP 587/465, `MAIL_UTILISATEUR` | `test_otp.py` |

17 tests dans `tests/test_deploiement.py`. Sur le diagramme de classes, `cle`, `api`, `_en_tetes()`,
`_appeler_ollama()`, `_appeler_openai()`, `utilisateur`, `BREVO_API_URL`, `_corps()`, `_envoyer_api()` et
`_envoyer_smtp()` portent le stéréotype «ajout».

## 7.7 Procédure de déploiement

1. Compte Render relié au dépôt GitHub ; « New Web Service » lit `render.yaml`.
2. Neon : créer le projet, copier l'URI de connexion dans `WELLMIND_DATABASE_URI`.
3. Groq : créer une clé sur console.groq.com/keys → `OLLAMA_CLE`.
4. Brevo : valider l'adresse expéditrice, créer une clé API → `MAIL_CLE`, `MAIL_EXPEDITEUR` (et, pour le
   repli, `MAIL_HOTE`, `MAIL_PORT`, `MAIL_UTILISATEUR`).
5. Renseigner `WELLMIND_ADMIN_*` et `WELLMIND_DEMO_*`, déployer. Au premier démarrage : `db.create_all()`,
   `completer_schema()`, `creer_admin_depuis_config()`, `creer_demo_depuis_config()`.
6. Vérifier le parcours complet : inscription → e-mail reçu → code → connexion → questionnaire → plan
   généré par gpt-oss-20b → historique ; puis connexion administrateur → gestion des comptes.

Limites de l'offre gratuite : mise en veille après quinze minutes, 512 Mo de mémoire, 300 e-mails par jour.
