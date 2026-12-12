# Pitch d'entretien : slm-plc-bench

Projet personnel, réalisé seul, en Python. Dépôt : github.com/maximilien-muller1/slm-plc-bench

## En 30 secondes

> J'ai construit un banc d'évaluation pour savoir si de petits modèles de langage, exécutés en local, peuvent écrire du code automate industriel (IEC 61131-3 Structured Text) aussi bien que des modèles cloud. Chaque programme généré est compilé et simulé cycle par cycle contre des scénarios de test, donc je mesure du code qui marche, pas du code qui a l'air juste. Résultat principal : les petits modèles produisent du code qui compile mais qui est souvent faux, l'auto-correction ne les aide pas, et la meilleure configuration est une cascade 32B local puis Claude Haiku, qui évite 60 % des appels cloud sans perte de qualité.

## En 2 minutes

1. **Le problème.** Un assistant d'ingénierie basé sur un grand modèle cloud coûte cher et dépend du réseau ; les sites industriels veulent souvent du local. Quand un petit modèle suffit-il ?
2. **Ce que j'ai construit.**
   - 5 tâches d'automatisme (marche/arrêt avec contact fermé, cuve avec hystérésis, compteur avec détection de front, surveillance moteur avec temporisation et défaut mémorisé, clignotant).
   - Un vérificateur en chaîne : extraction, compilation, interface, puis simulation avec des temporisations simulées.
   - Des tests des tests : 17 mutants (programmes plausibles mais faux) que les scénarios doivent rejeter.
   - 6 modèles : Qwen2.5-Coder 1.5B, 7B, 14B, 32B en local (Ollama, quantifiés), Claude Haiku et Sonnet par API.
3. **Les résultats.**
   - Valide n'est pas correct : le 7B compile à 100 %, mais n'est juste qu'à 20 %.
   - La boucle de correction n'apporte rien aux petits modèles : ils renvoient le même code. Leurs erreurs viennent d'un manque de connaissance du langage (mots-clés inventés).
   - La taille compte : 0 → 20 → 40 → 60 % de 1.5B à 32B.
   - Un exemple résolu dans le prompt (few-shot) fait passer le 32B de 60 à 80 % et supprime les erreurs de format du 14B, mais fait tomber le 7B de 20 à 0 % : un changement de prompt se mesure modèle par modèle.
   - Haiku seul : 87 % pour moins de 0,001 $ par tâche réussie. Cascade 32B → Haiku : toutes les tâches réussies, 60 % d'appels cloud évités, coût par succès divisé par 2,4, latence multipliée par 3.
4. **Ce que j'en retiens.** Le vérificateur compte autant que le modèle : une cascade dont le déclencheur se limite à la compilation laisse passer jusqu'à 12 réponses fausses sur 15 sans alerte.

## Les chiffres à connaître par cœur

| Configuration | Réussite | À retenir |
|---|---|---|
| Qwen 1.5B | 0 % | ne connaît pas le langage |
| Qwen 7B | 20 % (100 % valide) | valide mais faux |
| Qwen 14B | 20 %, 40 % format corrigé | oublie `END_FUNCTION_BLOCK` |
| Qwen 32B | 60 % | 19 Go de mémoire, ~9 s |
| Qwen 32B few-shot | 80 % | proche de Haiku, non significatif (p = 0,51 contre zero-shot) |
| Qwen 7B few-shot | 0 % | l'exemple le dégrade (20 → 0 %) |
| Claude Haiku | 87 % | 0,00074 $ par succès |
| Claude Sonnet | 80 % | 12× plus cher par succès que Haiku |
| 7B best-of-5 | 33 % | +13 points, latence ×7, non significatif |
| Cascade 32B → Haiku | 100 % | 60 % d'appels cloud évités, coût par succès ÷2,4 |
| Cascade 32B few-shot → Haiku | 87 % (= Haiku seul) | 80 % d'appels cloud évités, coût par succès ÷3,7 |

## Questions probables et réponses

**Pourquoi le Structured Text ?**
C'est le langage textuel standard des automates (IEC 61131-3), très présent dans l'industrie, peu présent sur le web : c'est donc un cas difficile pour les petits modèles, et il se vérifie objectivement par simulation.

**Comment savez-vous que votre vérificateur est juste ?**
Quatre contrôles : les références passent (contrôle positif), les 17 mutants sont rejetés (contrôle négatif), les grands modèles réussissent avec du code écrit indépendamment, et j'ai lu les échecs à la main. J'ai ainsi trouvé et corrigé un scénario ambigu.

**Et si vos solutions de référence étaient fausses ?**
Une référence qui passe ne prouve que la cohérence avec les scénarios. La justesse vient des solutions indépendantes (Haiku et Sonnet partent de la spécification seule) et de la comparaison avec les schémas classiques d'automatisme. Une relecture par un automaticien serait le contrôle suivant.

**Pourquoi la boucle de correction ne marche-t-elle pas ?**
Les petits modèles renvoient le même code dans 100 % des boucles ratées (1.5B), et le retour complet donne exactement le même score que le retour compilateur seul : le contenu du retour est ignoré. On ne corrige pas un manque de connaissance en pointant l'erreur.

**Le best-of-N améliore le 7B de 20 à 33 %, c'est un vrai gain ?**
C'est 5 succès contre 3 sur 15, avec un test exact de McNemar à p = 0,5 : je ne le présenterais pas comme un gain démontré. Il faudrait plus de tâches.

**Le few-shot (un exemple dans le prompt) aide-t-il ?**
Ça dépend du modèle. Il corrige le format (le 14B passe de 40 à 100 % de code valide) et fait monter le 32B de 60 à 80 %, mais il fait tomber le 7B de 20 à 0 %. Aucun de ces écarts n'est significatif sur 15 essais. Leçon : un réglage de prompt se mesure pour chaque modèle, on ne peut pas supposer qu'il aide.

**Pourquoi des répétitions à température 0 ?**
La température 0 n'est pas déterministe (j'ai observé des réponses différentes). Mais les répétitions se ressemblent beaucoup, donc l'effectif réel est plus proche de 5 que de 15 et mes intervalles de confiance sont optimistes. La solution est d'ajouter des tâches, pas des répétitions.

**Pourquoi la cascade avec le 32B few-shot réussit-elle moins bien (87 %) que celle avec le 32B zero-shot (100 %), alors que le 32B few-shot est meilleur seul ?**
Parce qu'une cascade profite de la complémentarité. Le 32B few-shot rate le clignotant, justement la tâche où Haiku est fragile : quand il escalade, Haiku échoue aussi. Le 32B zero-shot est moins bon seul, mais il rate d'autres tâches que Haiku, donc chacun rattrape l'autre. Il faut choisir ses modèles pour des erreurs différentes, pas seulement pour leur score.

**Quel modèle déploieriez-vous chez un client ?**
Ça dépend des contraintes. Sans réseau : au minimum le 32B (20 Go de mémoire), avec un vérificateur comportemental. Avec réseau : une cascade 32B → Haiku si des tests existent ; sinon Haiku seul, car un déclencheur limité à la compilation laisse passer du code faux.

**Que feriez-vous avec plus de temps ?**
Passer de 5 à 20 tâches pour que les comparaisons deviennent significatives ; essayer la génération contrainte par grammaire (le 14B perd la moitié de ses réponses sur une erreur de format) ; une adaptation légère (LoRA) du 7B sur du Structured Text ; une version agent avec LangGraph et des outils MCP.

## Les limites à dire soi-même, avant qu'on les pointe

- 5 tâches seulement : seuls les grands écarts sont significatifs.
- Le simulateur couvre un sous-ensemble de la norme (`METHOD` et `CASE`, par exemple, ne sont pas gérés).
- Le déclencheur « tests » de la cascade suppose des scénarios pour chaque demande, ce qui est rare en pratique.
- Le local est compté comme gratuit, sans le coût du matériel ni de l'énergie.
- L'API Claude impose sa température par défaut, alors que les modèles locaux tournent à 0.
