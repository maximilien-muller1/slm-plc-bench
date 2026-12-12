# Pitch d'entretien : slm-plc-bench

Projet personnel, réalisé seul, en Python. Dépôt : github.com/maximilien-muller1/slm-plc-bench

## En 30 secondes

> J'ai construit un banc d'évaluation pour savoir si de petits modèles de langage, exécutés en local, peuvent écrire du code automate industriel (IEC 61131-3 Structured Text) aussi bien que des modèles cloud. Chaque programme généré est compilé puis simulé cycle par cycle contre des scénarios de test : je mesure du code qui marche, pas du code qui a l'air juste. Sur 15 tâches, le meilleur modèle local (Qwen 32B) réussit 53 % contre 89 % pour Claude Haiku. Mais une cascade « local d'abord, cloud seulement si les tests échouent » atteint 96 % en évitant la moitié des appels cloud, et je l'ai implémentée pour de vrai sous forme d'agent LangGraph qui appelle mon vérificateur par MCP.

## En 2 minutes

1. **Le problème.** Un assistant d'ingénierie basé sur un grand modèle cloud coûte cher et dépend du réseau ; les sites industriels veulent souvent du local. Quand un petit modèle suffit-il ?
2. **Ce que j'ai construit.**
   - 15 tâches d'automatisme (marche/arrêt, cuve avec hystérésis, étoile-triangle, commande bimanuelle, feu tricolore, alarme avec acquittement…).
   - Un vérificateur en chaîne : extraction, compilation, interface, puis simulation cycle par cycle avec des temporisations simulées.
   - Des tests des tests : 51 mutants (programmes plausibles mais faux) que les scénarios doivent rejeter.
   - 6 modèles : Qwen2.5-Coder 1.5B, 7B, 14B, 32B en local (Ollama, quantifiés), Claude Haiku et Sonnet par API, plus des variantes 8 bits.
   - Le vérificateur exposé comme serveur MCP, et un agent LangGraph qui génère en local, vérifie et escalade.
3. **Les résultats.**
   - Valide n'est pas correct : le 32B compile à 87 % mais n'est juste qu'à 47 %.
   - L'écart local / cloud est réel : 53 % pour le meilleur local, 89 % pour Haiku, significatif même tâche par tâche (p = 0,03).
   - La cascade 32B → Haiku avec un déclencheur comportemental : 96 % de réussite, 47 % d'appels cloud évités, coût par succès divisé par 1,8. L'agent réel donne 93 % avec la même escalade : la simulation prédisait bien la réalité.
   - Ni l'auto-correction, ni le few-shot, ni le passage en 8 bits ne changent significativement les petits modèles.
4. **Ce que j'en retiens.** Le vérificateur compte autant que le modèle : une cascade qui se contente du compilateur laisse passer 18 réponses fausses sur 45 sans alerte. Et il faut vérifier son propre juge et ses statistiques : j'y ai trouvé un faux négatif et des p-valeurs trop optimistes.

## Les chiffres à connaître par cœur

| Configuration | Réussite | À retenir |
|---|---|---|
| Qwen 1.5B | 0 % | ne connaît pas le langage (mots-clés inventés) |
| Qwen 7B | 13 % | recopie la structure de l'exemple en few-shot |
| Qwen 14B | 13 % → 33 % en few-shot | l'exemple corrige surtout le format |
| Qwen 32B | 47 % → 53 % en few-shot | 24 Go de mémoire, ~11 s par réponse |
| Qwen 32B en Q8 | 44 % | 38 Go, plus lent, pas meilleur : Q4 suffit |
| Claude Haiku | 89 % (91 % rejugé) | 0,00086 $ par tâche réussie |
| Claude Sonnet | 87 % (98 % format corrigé) | 11× plus cher par succès que Haiku |
| Cascade 32B → Haiku | 96 % | 47 % d'appels cloud évités |
| Agent LangGraph + MCP | 93 % | confirme la cascade simulée |

## Questions probables et réponses

**Pourquoi le Structured Text ?**
C'est le langage textuel standard des automates (IEC 61131-3), très présent dans l'industrie, rare sur le web : un cas difficile pour les petits modèles, et vérifiable objectivement par simulation.

**Comment savez-vous que votre vérificateur est juste ?**
Contrôle positif (les 15 références passent), contrôle négatif (les 51 mutants sont rejetés), solutions indépendantes (les modèles Claude réussissent avec leur propre code), lecture manuelle des échecs, et re-jugement de toutes les réponses après chaque correction du juge. J'ai ainsi trouvé un faux négatif : un littéral typé `DINT#1`, valide selon la norme, que mon simulateur refusait.

**Et si vos solutions de référence étaient fausses ?**
Une référence qui passe ne prouve que la cohérence avec les scénarios. La justesse vient des solutions indépendantes : Haiku et Sonnet partent de la spécification seule. Un scénario ambigu a été trouvé ainsi et corrigé. Il manque encore une relecture par un automaticien.

**Pourquoi Sonnet fait-il moins bien que Haiku ?**
Ce n'est pas une question de raisonnement : Sonnet nomme souvent sa temporisation `tOn`, ce qui entre en conflit avec le type `TON` puisque le Structured Text ne distingue pas la casse. Format corrigé, Sonnet passe à 98 %. Le classement entre les deux dépend donc d'une convention.

**Vos écarts sont-ils significatifs ?**
Pas tous. À température 0, les 3 répétitions d'une tâche donnent presque la même réponse : les compter comme 3 essais indépendants gonfle la significativité. En comptant une fois chaque tâche, le gain du few-shot sur le 14B passe de p = 0,004 à p = 0,25. Seul l'écart entre le cloud et le local reste significatif.

**Pourquoi la boucle de correction ne marche-t-elle pas ?**
Les petits modèles renvoient le même code, et le retour complet donne exactement le même score que le retour du compilateur seul : ils ignorent le retour. On ne corrige pas un manque de connaissance en pointant l'erreur.

**Pourquoi Q8 n'est-il pas meilleur que Q4 ?**
La quantification Q4_K_M garde déjà l'essentiel de la qualité. Q8 double presque la mémoire et ralentit la génération, limitée par la bande passante mémoire, sans gain mesurable ici.

**Quel modèle déploieriez-vous chez un client ?**
Sans réseau : le 32B en Q4 (24 Go) avec un vérificateur comportemental, en sachant qu'il échoue une fois sur deux. Avec réseau et des tests disponibles : la cascade 32B → Haiku. Sans tests : Haiku seul, car un déclencheur limité au compilateur laisse passer du code faux.

**Comment se situe votre travail par rapport à la recherche ?**
L'évaluation cycle par cycle rejoint CycleBench (2026, 301 tâches), à bien plus petite échelle. Ma spécificité : petits modèles locaux contre cloud, coût par tâche réussie, cascade, et mutation testing des scénarios. Mes tâches sont inédites, donc peu de risque que les modèles les aient mémorisées.

**Que feriez-vous avec plus de temps ?**
Plus de tâches relues par un automaticien ; la génération contrainte par une grammaire (beaucoup d'échecs locaux sont des erreurs de syntaxe) ; une adaptation LoRA du 7B ; un déclencheur réaliste sans tests complets, par exemple avec des tests générés automatiquement.

## Les limites à dire soi-même, avant qu'on les pointe

- 15 tâches écrites pour le projet : seuls les grands écarts sont significatifs.
- Le simulateur couvre un sous-ensemble de la norme (`METHOD`, `CASE` non gérés ; le prompt le précise).
- Le déclencheur « tests » de la cascade suppose des scénarios pour chaque demande.
- Le local est compté comme gratuit, sans le coût du matériel ni de l'énergie.
- Claude tourne à sa température par défaut (l'API refuse 0), les modèles locaux à 0.
