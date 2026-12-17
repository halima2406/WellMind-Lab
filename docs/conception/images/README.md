# Images des diagrammes UML

Exportées depuis StarUML (`docs/conception/WellMind-Lab.mdj`). À réexporter à chaque modification du modèle.

| Fichier | Diagramme |
|---|---|
| `contexte.png` | Diagramme de contexte : les trois acteurs autour du système, les cas d'utilisation principaux, l'inclusion du cas « Générer l'explication et le plan 7 jours » confié au LLM |
| `cas-utilisation-utilisateur.png` | Cas d'utilisation de l'utilisateur, avec le LLM en acteur secondaire |
| `cas-utilisation-administrateur.png` | Cas d'utilisation de l'administrateur |
| `diagramme-de-classes.png` | Diagramme de classes (9 classes dont `Compte` abstraite, identique au code : `tests/test_conformite_uml.py`) |

Sur chaque diagramme, le stéréotype «ajout» (et la note qui l'explique) marque ce que l'équipe a
ajouté au-delà du sujet : cas d'utilisation, attributs, méthodes. Le reste modélise le cahier des charges.

Commande d'export en une fois (macOS) :

```bash
/Applications/StarUML.app/Contents/MacOS/StarUML image docs/conception/WellMind-Lab.mdj -s "@Diagram" -f png -o "docs/conception/images/<%=element.name%>.png"
```
