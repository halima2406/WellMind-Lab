# Images des diagrammes UML

Exportées depuis StarUML (`docs/conception/WellMind-Lab.mdj`). À réexporter à chaque modification du modèle.

| Fichier | Diagramme |
|---|---|
| `contexte.png` | Diagramme de contexte : le système et ses acteurs (l'Utilisateur et l'Administrateur dépendent du système, le système dépend du LLM et du Serveur e-mail) |
| `cas-utilisation-utilisateur.png` | Cas d'utilisation de l'utilisateur, avec le LLM et le Serveur e-mail en acteurs secondaires |
| `cas-utilisation-administrateur.png` | Cas d'utilisation de l'administrateur |
| `diagramme-de-classes.png` | Diagramme de classes (11 classes dont `Compte` abstraite, identiques au code : `tests/test_conformite_uml.py`) |

Sur chaque diagramme, le stéréotype «ajout» (et la note qui l'explique) marque ce que l'équipe a
ajouté au-delà du sujet : cas d'utilisation, attributs, méthodes. Le reste modélise le cahier des charges.

La vérification de l'adresse e-mail par un code OTP à l'inscription (et seulement là) est un «ajout» :
le cas d'utilisation « Vérifier son adresse e-mail par code OTP », inclus dans « Créer un compte » ;
l'acteur secondaire « Serveur e-mail » ; les classes `CodeOTP` (code haché, expiration, tentatives) et
`ServiceEmail` (envoi par l'API Brevo ou SMTP, ou écriture dans le journal quand rien n'est configuré) ; l'attribut
`Compte.email_verifie` et les méthodes `Utilisateur.demander_code_otp(service)` et
`Utilisateur.confirmer_email(code)`. Le code suit : `app/models/code_otp.py`, `app/services/service_email.py`,
`tests/test_otp.py`.

Commande d'export en une fois (macOS) :

```bash
/Applications/StarUML.app/Contents/MacOS/StarUML image docs/conception/WellMind-Lab.mdj -s "@Diagram" -f png -o "docs/conception/images/<%=element.name%>.png"
```
