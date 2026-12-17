# WellMind-Lab · Rapport technique

Rapport du TP2 « Système de santé » (Master 1, Université Marie et Louis Pasteur) : comment
l'application a été conçue, réalisée et vérifiée.

**➜ Le rapport complet : [`rapport.pdf`](rapport.pdf)**

| Dossier | Contenu |
|---|---|
| `rapport/` | les sources du rapport, une partie par fichier Markdown, et le script `construire_pdf.py` qui assemble le PDF |
| `captures/` | les captures d'écran de l'application utilisées dans le rapport |
| `conception/images/` | les images des diagrammes UML (le modèle StarUML est sur la branche [`conception`](https://github.com/halima2406/WellMind-Lab/tree/conception)) |
| `sujet/` | l'énoncé du TP |
| `correspondance.md` | pour chaque exigence du sujet : le cas d'utilisation, la méthode, le test et la page qui la réalisent |

Le code source est sur la branche [`main`](https://github.com/halima2406/WellMind-Lab/tree/main).

## Plan du rapport, exigence par exigence du cahier des charges

| Exigence du cahier des charges | Partie du rapport |
|---|---|
| Définir les acteurs et les cas d'utilisation, diagramme de cas d'utilisation | **2.** Acteurs et cas d'utilisation |
| Diagramme de classes avec attributs, méthodes et relations | **3.** Diagramme de classes et base de données |
| Application web en Python, programmation orientée objet, interface graphique | **4.** Réalisation (structure Flask, une classe du diagramme = une classe Python, captures des pages) |
| Pages d'inscription, de connexion, de questionnaire, de résultats et d'historique | **4.** Réalisation, captures 01 à 08 |
| Base de données relationnelle : utilisateurs, réponses, scores | **3.2** Tables et relations |
| Sécurité : mots de passe hachés, sessions, validation des saisies, données de chaque utilisateur | **5.** Sécurité |
| Questionnaire WHO-5 officiel, score = 4 × somme des cinq réponses | **3.** classes `Questionnaire`, `Question`, `Evaluation` ; **4.** page du questionnaire |
| LLM qui explique le score et génère un plan pédagogique sur sept jours | **6.** Modèle de langage |
| Réponse de secours si le LLM est indisponible, aucune recommandation médicale | **6.5** Filtre médical, **6.6** Réponse de secours |
| Tests Pytest | **7.** Tests, intégration continue et bilan |
| Contexte, objectifs, limites de l'application | **1.** Contexte et objectifs |
| Ce que l'équipe a ajouté au-delà du sujet, et pourquoi | **7.4** et **Annexe A** |

## Reconstruire le PDF

Depuis la racine de la branche `main`, avec Google Chrome installé :

```
pip install markdown pygments
python docs/rapport/construire_pdf.py
```

Équipe : Halima Lena Camara, Joseph Auryl Akakpo.
