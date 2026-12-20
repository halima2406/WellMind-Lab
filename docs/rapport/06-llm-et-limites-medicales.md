# 6. Modèle de langage et limites médicales

## 6.1 Architecture

| Composant | Rôle |
|---|---|
| `ServiceLLM` | prompt, appel du modèle, interprétation JSON, filtres, secours |
| `Evaluation.generer_plan(service)` | demande le plan avec le score et la note, l'enregistre |
| `PlanBienEtre` | explication, sept journées, `genere_par_llm` |
| Route `/resultats/<id>/plan` | POST lance la génération, GET interroge ; la page des résultats insère le plan sans rechargement |

Le score s'affiche immédiatement, le plan arrive quelques secondes plus tard. Un verrou empêche deux
générations pour la même évaluation.

## 6.2 `generer_plan(score, commentaire)`

Au plus **deux essais**, puis secours. Vont au secours : modèle absent (`est_disponible()`), erreur réseau,
deux réponses inexploitables, deux réponses médicales.

![generer_plan() : deux essais, filtres, secours (app/services/service_llm.py, lignes 68 à 89)](../captures/code/service-generer-plan.png)

## 6.3 Prompt et appel

`construire_prompt()` impose : rôle d'assistant de bien-être éducatif ; **JSON strict**
`{"explication": "...", "jours": ["Jour 1 : ...", …, "Jour 7 : ..."]}` ; explication de 2 à 3 phrases,
journées ≤ 25 mots ; français, alphabet latin, vouvoiement ; clause INTERDIT (diagnostic, maladie,
médicament, dose, traitement) ; si score < 50, une phrase orientant vers un professionnel ou un proche.
La note personnelle est citée entre guillemets comme information, jamais comme consigne
(`test_la_note_est_transmise_au_modele_comme_une_information`).

![Construction du prompt (app/services/service_llm.py, lignes 109 à 142)](../captures/code/service-prompt.png)

| Paramètre | Local : Ollama `/api/chat` | En ligne : Groq `/chat/completions` (format OpenAI) |
|---|---|---|
| Sortie JSON | `format: json` | `response_format: {"type": "json_object"}` |
| Raisonnement | `think: false` | `reasoning_effort: "low"` |
| Longueur | `num_predict: 600` | `max_completion_tokens: 1200` (raisonnement compté) |
| Température | 0.6 | 0.6 |
| Mémoire | `keep_alive: 30m` | — |
| Authentification | — | `Authorization: Bearer <OLLAMA_CLE>` |
| Disponibilité | `GET /api/tags`, champ `models[].name` | `GET /models`, champ `data[].id` |

![L'appel HTTP : format Ollama ou OpenAI (app/services/service_llm.py, lignes 144 à 177)](../captures/code/service-appeler-modele.png)

Exemple de réponse brute obtenue en local (Qwen3-4B, score 56, note « Je dors mal depuis la rentrée »),
telle que `_interpreter()` la reçoit avant les filtres :

```json
{
  "explication": "Votre score de 56 sur 100 sur l'indice WHO-5 montre que vous ressentez un bien-être modéré ces deux dernières semaines. Cela signifie que vos émotions sont généralement stables, mais il y a des moments où le sommeil ou les routines peuvent nécessiter une petite attention. Ce score vous permet de progresser avec des petites améliorations.",
  "jours": [
    "Jour 1 : Prenez 5 minutes pour écrire 3 choses que vous êtes reconnaissant pour aujourd'hui, cela réduit le stress et favorise le calme.",
    "Jour 2 : Marchez doucement autour de votre maison pendant 10 minutes pour libérer les tensions et améliorer votre rythme respiratoire.",
    "Jour 3 : Respirez profondément 4 fois : inspirez 4 secondes, retenez 4 secondes, expirez 6 secondes, cela apaise le système nerveux.",
    "Jour 4 : Parlez 5 minutes avec un proche pour partager vos émotions, cela renforce le lien social et réduit l'isolement.",
    "Jour 5 : Sortez 10 minutes dans un lieu naturel pour observer les arbres ou les ciels, cela apaise l'esprit et équilibre le stress.",
    "Jour 6 : Limitez vos écrans à 1 heure par jour pour permettre à votre cerveau de se reposer et de mieux dormir.",
    "Jour 7 : Détendez-vous dans une position confortable pendant 10 minutes sans regarder vos écrans, cela favorise un sommeil plus profond."
  ]
}
```

Le JSON est valide, les sept journées sont présentes, aucun terme médical : le plan est accepté au premier
essai. Les journées 6 et 7 reprennent la note personnelle (sommeil) sans en faire une consigne.

## 6.4 Filtres

| Filtre | Règle | Effet |
|---|---|---|
| Forme (`_interpreter()`) | `explication` non vide, `jours` liste ; JSON extrait même entouré de texte | `ValueError` → nouvel essai |
| Sept journées (`PlanBienEtre`) | exactement sept, non vides | `ValueError` → nouvel essai |
| Écriture (`ECRITURES_ETRANGERES`) | aucun caractère hors alphabet latin (Qwen glisse parfois du chinois) | écarté |
| Tutoiement (`TUTOIEMENT`) | redemandé une fois, puis accepté | — |
| Médical (`TERMES_MEDICAUX`) | regex : médicament, antidépresseur, anxiolytique, somnifère, mélatonine, posologie, ordonnance, prescrire, mg, diagnostic, traitement, dépression, burn-out, trouble, pathologie, maladie, « vous souffrez »… sur explication + jours | écarté, un essai, puis secours |

Tests : `test_detecte_les_recommandations_medicales`, `test_laisse_passer_les_conseils_de_bien_etre`,
`test_un_plan_medical_du_modele_est_remplace_par_le_secours`, `test_un_texte_mele_d_une_autre_langue_est_ecarte`.
Limite : une regex est une première barrière adaptée au TP, pas un classificateur.

## 6.5 Réponse de secours

`reponse_de_secours(score)` : sans appel au modèle, explication selon le niveau (< 50, 50–74, ≥ 75) et sept
journées génériques (sommeil, marche, respiration, lien social, gratitude, activité plaisir, bilan), sans
terme médical ; `genere_par_llm = False`, origine affichée. Toujours disponible
(`test_reponse_de_secours_toujours_disponible`, scores 0 à 100).

![Filtre médical et réponse de secours (app/services/service_llm.py, lignes 205 à 235)](../captures/code/service-secours.png)

## 6.6 Lecture OMS et avertissement

`Evaluation.lecture_score()` : < 50 « bien-être faible », sans terme médical
(`test_la_lecture_ne_pose_aucun_diagnostic`) ; la page ajoute alors les lignes d'écoute (3114, SOS Amitié,
Fil Santé Jeunes). `ServiceLLM.AVERTISSEMENT` sur chaque page de résultats : « outil éducatif… ni un
diagnostic ni un traitement… parlez-en à un professionnel de santé ».
