# 1. Contexte, objectifs et cahier des charges

## 1.1 Contexte

Ce projet est le TP2 de l'unité « Système de santé » du Master 1 de l'Université Marie et Louis
Pasteur. Il consiste à concevoir puis réaliser une application web de suivi du bien-être, en
équipe de deux, en appliquant la démarche vue en cours : modélisation UML d'abord, programmation
orientée objet ensuite, tests et livraison sur un dépôt GitHub.

L'application s'appelle **WellMind-Lab**. Elle repose sur le questionnaire **WHO-5** de
l'Organisation mondiale de la santé : cinq questions sur les deux dernières semaines, chacune notée
de 0 (jamais) à 5 (tout le temps), dont la somme multipliée par quatre donne un score de bien-être
sur 100. C'est l'un des questionnaires de bien-être les plus courts et les plus utilisés au monde.

## 1.2 Cahier des charges

Le sujet (`docs/sujet/TP2-miniprojet.pdf`) impose les exigences suivantes. Chacune est reprise
dans le tableau de correspondance `docs/correspondance.md`, qui indique le cas d'utilisation, la
méthode, le test et la page qui la réalisent.

| Domaine | Exigence |
|---|---|
| Modélisation | diagramme de cas d'utilisation et diagramme de classes, réalisés avant le code |
| Application | application web en Python, programmation orientée objet, framework Flask |
| Pages | inscription, connexion, questionnaire, résultats, historique |
| Données | base de données relationnelle : utilisateurs, réponses, scores |
| Sécurité | mots de passe hachés, sessions, validation des saisies, protection des données de chaque utilisateur |
| Questionnaire | WHO-5 officiel, score = 4 × somme des réponses, lecture de l'OMS |
| Modèle de langage | LLM open source exécuté localement (Qwen3-4B via Ollama) qui explique le score et propose un plan de bien-être sur sept jours |
| Secours | réponse de secours si le modèle est indisponible |
| Limite médicale | aucune recommandation médicale : ni diagnostic, ni traitement, ni médicament |
| Qualité | tests Pytest |
| Livrables | code sur GitHub, documentation UML, rapport |

## 1.3 Objectifs que nous nous sommes fixés

Au-delà du respect du sujet, l'équipe s'est donné trois objectifs :

1. **Un diagramme de classes identique au code.** Chaque classe, attribut et méthode du diagramme
   porte le même nom en Python. Un script de comparaison le vérifie à chaque ajout.
2. **Une application réellement utilisable**, avec une interface soignée et des fonctions utiles à
   la personne qui l'utilise : suivi du plan, note personnelle, courbe d'évolution, rappel. Ces
   ajouts, tous au-delà du sujet, sont justifiés en partie 7 et en annexe A.
3. **Une sécurité et des limites médicales vérifiées par des tests**, et non seulement affirmées.

## 1.4 Limites de l'application

WellMind-Lab est une application **éducative**. Elle est utilisée avec des **données fictives**.
Elle n'établit **aucun diagnostic**, ne propose **aucun traitement** et ne remplace en rien un
professionnel de santé. Cet avertissement figure sur chaque page, et plusieurs garde-fous
techniques (partie 6) empêchent le modèle de langage de franchir cette limite. Lorsque le score
est faible, l'application oriente vers des lignes d'écoute réelles et vers un professionnel.

## 1.5 Équipe et organisation

| Membre | Parties réalisées |
|---|---|
| Halima Lena Camara | modélisation UML, structure Flask, authentification, questionnaire et score, service LLM, interface, améliorations, parties 1 à 4 et 7 du rapport |
| Joseph Auryl Akakpo | administration (gestion des comptes), commande de création d'administrateur, parties 5 et 6 du rapport |

Le travail a suivi l'ordre du sujet : modélisation validée contre le cahier des charges, puis
code écrit classe par classe en suivant le diagramme, chaque fonctionnalité accompagnée de ses
tests et développée sur sa propre branche GitHub, fusionnée par pull request (partie 4.7).

## 1.6 Plan du rapport

- **Partie 2** : acteurs et cas d'utilisation.
- **Partie 3** : diagramme de classes et base de données.
- **Partie 4** : réalisation : choix techniques, structure Flask, installation pas à pas de
  l'environnement et du modèle de langage, lancement, l'application page par page, organisation du dépôt.
- **Partie 5** : sécurité.
- **Partie 6** : modèle de langage et limites médicales.
- **Partie 7** : tests, bilan et perspectives.
- **Annexe A** : choix de conception et ajouts au-delà du sujet, avec leurs sources.
