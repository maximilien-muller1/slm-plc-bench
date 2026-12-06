# Étape 4 — Première expérience : petits modèles locaux vs grands modèles cloud

## Ce qu'on a construit
- `llm.py` : une seule fonction `call_model` pour TOUS les modèles. Ollama (local) et l'API Claude
  parlent le même format (API compatible OpenAI) : seuls l'adresse, la clé et le nom changent.
  Chaque appel mesure tokens, latence, coût en $ et `finish_reason` ("length" = réponse coupée).
- `models.py` : la liste des modèles comparés, une ligne chacun, avec leurs prix.
- `prompts.py` : le même prompt pour tous (règles du sous-ensemble + spécification + interface).
- `experiment.py` + `scripts/run_experiment.py` : modèle × tâche × répétition, jugé par le
  vérificateur, une ligne JSON par essai dans `results/` (réponse brute incluse).
- La clé d'API reste dans le terminal (`read -s`, puis `export`), jamais dans un fichier.

## Résultats (5 tâches × 3 répétitions, 5 décembre 2026)

| Modèle | Où | Valide | Réussi | Latence médiane | Coût total | Coût / succès |
| --- | --- | --- | --- | --- | --- | --- |
| qwen-1.5b | Mac | 20 % | 0 % | 0,8 s | 0 $ | n/a |
| qwen-7b | Mac | 100 % | 20 % | 2,2 s | 0 $ | 0 $ |
| claude-haiku | API | 93 % | 87 % | 3,6 s | 0,0096 $ | 0,0007 $ |
| claude-sonnet | API | 80 % | 80 % | 2,4 s | 0,10 $ | 0,0087 $ |

## Ce que ça montre
- Énorme écart local / cloud en un seul essai.
- qwen-7b : 100 % valide mais 20 % juste = le cas dangereux (code qui a l'air bon mais faux).
  Exemple : il lit le bouton d'arrêt comme un contact ouvert (`ELSIF Stop THEN Motor := FALSE`)
  → le moteur ne tourne jamais. C'est exactement mon mutant `stop_normally_open` : mes mutants
  imitent de vraies erreurs de modèles. Il déclare aussi des R_TRIG qu'il n'utilise jamais.
- qwen-1.5b : ne sait pas écrire du Structured Text valide (80 % d'erreurs de syntaxe).
- Haiku vs Sonnet : 13 contre 12 succès sur 15 = pas significatif. Haiku ~12× moins cher par succès.

## L'analyse d'erreurs (le plus important pour l'entretien)
Le premier essai donnait 40 % à Haiku. En lisant chaque échec, 4 causes différentes :

| Cause | Ce qui s'est passé | Correction |
| --- | --- | --- |
| Protocole | Réponse coupée à 2 000 tokens (`max_tokens`) | Limite à 4 000, `finish_reason` enregistré, colonne Truncated |
| Juge | Mon scénario exigeait que le moteur redémarre au relâchement de l'arrêt d'urgence si Start était encore appuyé. Non spécifié, et moins sûr. Haiku démarrait sur front montant (plus sûr) | Le scénario ne teste plus que ce que dit la spécification |
| Convention | Haiku oubliait `END_FUNCTION_BLOCK` : dans CODESYS, l'éditeur l'ajoute tout seul, donc beaucoup de code en ligne s'en passe | Règle ajoutée au prompt, pour tous les modèles → Haiku passe de 40 % à 100 % |
| Modèle | Sonnet nomme un timer `tOn` alors que `TON` est un type : le Structured Text est insensible à la casse (réflexe Python/C) | Gardé comme vraie erreur ; message du simulateur rendu explicite |

Règle de méthode : avant d'interpréter un résultat, se demander « est-ce le modèle qui se trompe,
ou mon juge / mon protocole ? ». Si un modèle échoue parce que la consigne était floue, on
corrige la consigne (pour tous). Si c'est une vraie règle du langage, c'est un échec.

Différence clé : `END_FUNCTION_BLOCK` = convention d'outil (consigne à préciser) ;
`tOn` / `TON` = règle du langage (vrai échec).

## Limites à dire honnêtement
- 5 tâches : trop peu pour départager les bons modèles (Haiku et Sonnet proches du plafond).
- Qwen à température 0 : réponses quasi identiques d'une répétition à l'autre → ses 15 essais
  valent environ 5 essais indépendants.
- L'API Claude (couche compatible OpenAI) refuse une température < 1 pour ces modèles :
  Claude tourne à sa température par défaut → asymétrie avec Qwen.
- Le vérificateur est un simulateur d'un sous-ensemble d'IEC 61131-3, pas un compilateur industriel.

## Questions d'entretien probables
1. « Vos petits modèles font 0 et 20 %, ils ne servent à rien ? »
   En un seul essai, oui. Toute la question du projet est de savoir si la vérification
   automatique + la boucle de correction + la cascade vers un grand modèle les rendent utiles,
   et à quel coût. C'est l'étape suivante.
2. « Comment savez-vous que vos résultats sont fiables ? »
   Analyse d'erreurs systématique avant l'expérience finale : 4 causes distinguées
   (modèle, juge, protocole, convention), corrigées de façon équitable pour tous les modèles.
3. « Pourquoi Haiku plutôt que Sonnet ? »
   Pas de différence significative sur ces tâches, et 12× moins cher par succès. Mais 5 tâches
   ne suffisent pas pour conclure : il faut des tâches plus difficiles.
