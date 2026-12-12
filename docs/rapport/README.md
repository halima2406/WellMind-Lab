# Rapport WellMind-Lab

Le rapport est rédigé en Markdown, **une partie par fichier**, pour que les deux membres
puissent écrire en parallèle sans conflit git. Le PDF final `rapport.pdf` est assemblé à
partir de ces fichiers (dans l'ordre des numéros) le mercredi 16 décembre.

| Fichier | Partie | Rédaction |
|---|---|---|
| `01-contexte-et-objectifs.md` | Contexte, objectifs, cahier des charges, limites | ensemble |
| `02-acteurs-et-cas-d-utilisation.md` | Acteurs, diagramme de contexte, cas d'utilisation | Halima |
| `03-classes-et-base-de-donnees.md` | Diagramme de classes, correspondance avec le code, tables | Halima |
| `04-securite.md` | Hachage, sessions, validation des saisies, données par utilisateur | Auryl |
| `05-llm-et-limites-medicales.md` | ServiceLLM, prompt, réponse de secours, filtre médical | Auryl |
| `06-tests-et-bilan.md` | Tests Pytest, intégration continue, bilan, perspectives | ensemble |

Conventions : titres de niveau 2 (`##`) à l'intérieur de chaque partie, images des diagrammes
référencées depuis `../uml/images/`, captures d'écran dans `docs/captures/`, noms de classes et
de méthodes exactement comme dans le code (`Utilisateur.se_connecter()`).
