# Rapport WellMind-Lab

Le rapport est un **rapport technique** : il montre comment l'application a été conçue, réalisée
et vérifiée, avec les diagrammes, des captures d'écran de chaque page, des extraits courts du
code essentiel et les commandes d'installation. Il est rédigé en Markdown, **une partie par
fichier**, pour que les deux membres écrivent en parallèle sans conflit git. Le PDF final
`rapport.pdf` est assemblé à partir de ces fichiers, dans l'ordre des numéros, avec l'annexe
`choix-et-ajouts.md` à la fin (script : `docs/rapport/construire_pdf.py`).

| Fichier | Partie | Rédaction |
|---|---|---|
| `01-contexte-et-objectifs.md` | Contexte, objectifs, cahier des charges, limites de l'application | ensemble |
| `02-acteurs-et-cas-d-utilisation.md` | Acteurs, diagramme de contexte, cas d'utilisation | Halima |
| `03-classes-et-base-de-donnees.md` | Diagramme de classes, correspondance avec le code, tables | Halima |
| `04-realisation.md` | Environnement, structure Flask, installation d'Ollama et du modèle, lancement, organisation GitHub | Halima |
| `05-securite.md` | Hachage, sessions, validation des saisies, données par utilisateur | Auryl |
| `06-llm-et-limites-medicales.md` | ServiceLLM, prompt, réponse de secours, filtre médical, exemples de plans | Auryl |
| `07-tests-et-bilan.md` | Tests Pytest, intégration continue, bilan, perspectives | ensemble |
| `choix-et-ajouts.md` | Annexe A : choix de conception et ajouts au-delà du sujet, avec leurs sources | Halima |

Conventions :

- titres de niveau 2 (`##`) à l'intérieur de chaque partie, numérotés `n.1`, `n.2`… ;
- diagrammes référencés depuis `../conception/images/`, captures depuis `../captures/` ;
- extraits de code courts (la méthode qui réalise la consigne, jamais un fichier entier),
  avec le chemin du fichier en légende ;
- noms de classes et de méthodes exactement comme dans le code (`Compte.se_connecter()`).
