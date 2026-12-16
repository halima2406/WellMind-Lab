# Images des diagrammes UML

Exportées depuis StarUML (`docs/uml/WellMind-Lab.mdj`). À réexporter à chaque modification du modèle.

| Fichier | Diagramme |
|---|---|
| `contexte.png` | Diagramme de contexte : les trois acteurs autour du système |
| `cas-utilisation-utilisateur.png` | Cas d'utilisation de l'utilisateur, avec le LLM en acteur secondaire |
| `cas-utilisation-administrateur.png` | Cas d'utilisation de l'administrateur |
| `diagramme-de-classes.png` | Diagramme de classes (8 classes) |

Commande d'export en une fois (macOS) :

```bash
/Applications/StarUML.app/Contents/MacOS/StarUML image docs/uml/WellMind-Lab.mdj -s "@Diagram" -f png -o "docs/uml/images/<%=element.name%>.png"
```
