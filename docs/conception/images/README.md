# Images des diagrammes UML

Exportées depuis StarUML (`docs/conception/WellMind-Lab.mdj`). À réexporter à chaque modification du modèle.

| Fichier | Diagramme |
|---|---|
| `contexte.png` | Diagramme de contexte : le système et ses acteurs (l'Utilisateur et l'Administrateur dépendent du système, le système dépend du LLM et, «prévu», du Serveur e-mail) |
| `cas-utilisation-utilisateur.png` | Cas d'utilisation de l'utilisateur, avec le LLM et le Serveur e-mail («prévu») en acteurs secondaires |
| `cas-utilisation-administrateur.png` | Cas d'utilisation de l'administrateur |
| `diagramme-de-classes.png` | Diagramme de classes (9 classes dont `Compte` abstraite, identiques au code : `tests/test_conformite_uml.py` ; plus 2 classes «prévu», voir ci-dessous) |

Sur chaque diagramme, le stéréotype «ajout» (et la note qui l'explique) marque ce que l'équipe a
ajouté au-delà du sujet : cas d'utilisation, attributs, méthodes. Le reste modélise le cahier des charges.

Le stéréotype «prévu» marque ce qui est **conçu mais pas encore codé** : la vérification de l'adresse
e-mail par un code OTP à l'inscription (et seulement là). Sur les diagrammes : le cas d'utilisation
« Vérifier son adresse e-mail par code OTP », inclus dans « Créer un compte » ; l'acteur secondaire
« Serveur e-mail » ; les classes `CodeOTP` (code haché, expiration, tentatives) et `ServiceEmail`
(envoi SMTP, ou écriture dans le journal quand aucun serveur n'est configuré) ; l'attribut
`Compte.email_verifie` et la méthode `Utilisateur.confirmer_email(code)`. Le test de conformité exclut
ces éléments de la comparaison avec le code et vérifie que la liste n'en contient pas d'autres ; quand
le code arrive, ils passent en «ajout».

Commande d'export en une fois (macOS) :

```bash
/Applications/StarUML.app/Contents/MacOS/StarUML image docs/conception/WellMind-Lab.mdj -s "@Diagram" -f png -o "docs/conception/images/<%=element.name%>.png"
```
