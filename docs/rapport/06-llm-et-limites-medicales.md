# 6. Intégration du LLM et limites médicales

Le sujet demande d'« intégrer un modèle de langage local (Ollama) pour produire un plan
pédagogique de bien-être adapté au score, avec un plan de secours si le modèle est
indisponible » et de « ne jamais formuler de recommandation médicale ». Ces deux exigences
sont réalisées par la classe `ServiceLLM`, qui centralise le dialogue avec le modèle et les
garde-fous.

## 6.1 Architecture du service

| Composant | Rôle | Fichier |
|---|---|---|
| `ServiceLLM` | Dialogue avec Ollama, construction du prompt, interprétation JSON, filtre médical | `app/services/service_llm.py` |
| `PlanBienEtre` | Modèle de données : explication du score + 7 journées, avec un booléen `genere_par_llm` | `app/models/plan.py` |
| Route `/resultats` | Appelle `generer_plan(score)` et affiche le plan reçu | `app/routes/questionnaire.py` |

La méthode d'entrée est `generer_plan(score)`. Elle enchaîne quatre étapes dans un ordre
précis, et toute erreur à n'importe quelle étape déclenche la réponse de secours :

1. Vérifier que le serveur Ollama est joignable et connaît le modèle demandé.
2. Construire le prompt et envoyer la requête à l'API `/api/generate`.
3. Interpréter la réponse JSON et en extraire un `PlanBienEtre`.
4. Vérifier que le plan ne contient aucune recommandation médicale.

```python
# app/services/service_llm.py
def generer_plan(self, score):
    if not self.est_disponible():
        return self.reponse_de_secours(score)
    try:
        texte = self.appeler_modele(self.construire_prompt(score))
        plan = self._interpreter(texte)
    except (requests.RequestException, ValueError, LookupError):
        return self.reponse_de_secours(score)
    if self.contient_recommandation_medicale(plan.explication + " " + " ".join(plan.liste_jours)):
        return self.reponse_de_secours(score)
    return plan
```

## 6.2 Le prompt

Le prompt est construit par `construire_prompt(score)`. Il fixe le rôle de l'assistant
(« assistant de bien-être pour une application éducative, données fictives »), rappelle ce
qu'est le WHO-5 et ce que le score signifie, puis impose un format JSON strict :

```json
{
  "explication": "3 à 4 phrases en français ...",
  "jours": ["Jour 1 : ...", "Jour 2 : ...", ..., "Jour 7 : ..."]
}
```

Le prompt contient une clause INTERDIT explicite : « tout diagnostic, toute maladie ou trouble
nommé, tout médicament, dose, traitement ou conseil médical. Tu n'es pas un soignant. » Si le
score est inférieur à 50, une instruction supplémentaire demande au modèle d'inviter la
personne à consulter un professionnel de santé, sans alarmer et sans diagnostiquer.

Les paramètres de génération sont réglés pour des réponses fiables :

| Paramètre | Valeur | Justification |
|---|---|---|
| `temperature` | 0.6 | Assez basse pour des réponses cohérentes, assez haute pour varier |
| `num_predict` | 900 | Suffisant pour 7 journées, sans laisser le modèle divaguer |
| `format` | `"json"` | Force Ollama à produire un JSON valide |
| `think` | `False` | Désactive le mode raisonnement de Qwen3 pour une sortie directe |

## 6.3 Interprétation de la réponse

La méthode `_interpreter()` décode le JSON renvoyé par le modèle et vérifie qu'il contient
bien une chaîne `explication` et une liste `jours`. Si le JSON est invalide, si l'objet est
incomplet ou si la liste ne contient pas exactement sept journées, une `ValueError` est
levée, ce qui déclenche la réponse de secours.

Le modèle `PlanBienEtre` ajoute sa propre validation : exactement sept journées non vides,
sinon `ValueError`. Les journées sont stockées en JSON dans la colonne `jours` de la base de
données, et le booléen `genere_par_llm` distingue un plan produit par le modèle d'un plan de
secours.

## 6.4 Réponse de secours

La méthode `reponse_de_secours(score)` produit un plan générique, sans aucun appel au modèle,
adapté au niveau du score :

| Score | Lecture |
|---|---|
| < 50 | Score bas, peu d'états positifs ressentis ; invitation à consulter |
| 50 – 74 | Score médian, états positifs présents une partie du temps |
| ≥ 75 | Score haut, entretenir ce qui fait du bien |

Les sept journées proposées sont toujours les mêmes (hygiène du sommeil, marche, respiration,
lien social, gratitude, activité plaisir, bilan hebdomadaire) et ne contiennent aucune
recommandation médicale. Ce plan est renvoyé avec `genere_par_llm=False`, ce qui permet à
l'interface d'afficher un bandeau « Plan générique (le modèle de langage n'était pas
disponible) ».

La réponse de secours est déclenchée dans trois cas :
- le serveur Ollama est éteint ou ne connaît pas le modèle ;
- le modèle renvoie un JSON invalide ou incomplet ;
- le plan contient une recommandation médicale détectée par le filtre.

## 6.5 Filtre médical

Le filtre `contient_recommandation_medicale(texte)` est une expression régulière qui détecte
les termes liés aux diagnostics, traitements et médicaments :

```python
# app/services/service_llm.py
TERMES_MEDICAUX = re.compile(
    r"\b(médicaments?|antidépresseurs?|anxiolytiques?|somnif[èe]res?|"
    r"posologie|ordonnances?|prescri\w*|\d+\s?mg\b|diagnosti\w*|traitements?|"
    r"dépressi(?:on|f|ve)s?|burn-?out|troubles?\s+(?:anxieux|dépressifs?|bipolaires?|du sommeil)|"
    r"pathologies?|maladies?|vous souffrez|arrêt(?:ez|er)? (?:votre|vos|le|les) traitements?)\b",
    re.IGNORECASE,
)
```

Ce filtre est appliqué à la concaténation de l'explication et des sept journées. S'il détecte
un terme médical, le plan du modèle est jeté et remplacé par la réponse de secours. Le test
`test_filtre_medical_rejette_les_termes_interdits` vérifie que chaque terme est bien détecté.

Ce filtre ne prétend pas être exhaustif. Il constitue une première barrière, cohérente avec
le cadre du projet (TP universitaire, données fictives). Un déploiement réel nécessiterait
un filtrage plus sophistiqué, par exemple un second modèle de classification.

## 6.6 Avertissement affiché

Chaque page de résultats affiche un avertissement en bas du plan :

> « Ce plan est un outil éducatif de bien-être, fondé sur des données fictives : il ne
> constitue ni un diagnostic ni un traitement. En cas de mal-être persistant, parlez-en à un
> professionnel de santé. »

Cet avertissement est défini comme constante de classe (`ServiceLLM.AVERTISSEMENT`) pour
garantir un libellé unique et cohérent sur toutes les pages. Il reprend les termes exacts
imposés par le sujet.

## 6.7 Résumé

| Exigence du sujet | Mécanisme | Vérifié par |
|---|---|---|
| Intégration LLM local | `ServiceLLM` appelle Ollama via `/api/generate` | `test_service_llm.py` |
| Format structuré | Prompt impose JSON, `_interpreter()` le valide | `test_interpreter_*` |
| Plan de secours | `reponse_de_secours()` si LLM absent ou réponse invalide | `test_secours_*` |
| Pas de recommandation médicale | `contient_recommandation_medicale()` + rejet → secours | `test_filtre_medical_*` |
| Avertissement | `AVERTISSEMENT` affiché en bas de chaque page de résultats | Visible sur la capture |
