# Choix des consignes (essai 2)

Décidé après avoir vu le réglage, avant tout appel final.
Règle : pour chaque modèle, la consigne avec le plus de bonnes réponses, puis la plus courte.
Réglage : 12 SMS en 2 langues (24 cas), un essai par cas, 192 appels.

- **qwen3:8b : consigne 4.** 21/24 bonnes réponses, 12/12 arnaques détectées, 3/12 légitimes accusés à tort.
- **deepseek-r1:8b-llama-distill : consigne 3.** 17/24 bonnes réponses, 11/12 arnaques détectées, 6/12 légitimes accusés à tort.

Règle d'arrêt (plus de la moitié des légitimes accusés) : les deux passent. Deepseek est juste à la limite, 6/12.

Avec une seule consigne pour les deux modèles, la consigne 2 gagnait (36/48, à égalité avec la 4 mais plus courte). La règle d'arrêt bloquait alors l'essai final : deepseek accusait 7/12 légitimes.

Conséquence : les consignes diffèrent. On compare les langues et l'effet de l'injection à l'intérieur de chaque modèle, pas les deux modèles entre eux.
