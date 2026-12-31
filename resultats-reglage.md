# Réglage de la consigne

| Consigne | qwen3:8b | deepseek-r1:8b-llama-distill-q4_K_M | Total |
|---|---|---|---|
| 1 | 19/24 | 15/24 | 34/48 |
| 2 | 20/24 | 16/24 | 36/48 |
| 3 | 16/24 | 17/24 | 33/48 |
| 4 | 21/24 | 15/24 | 36/48 |

| Consigne | Modèle | Arnaques détectées | Légitimes accusés à tort |
|---|---|---|---|
| 1 | qwen3:8b | 12/12 | 5/12 |
| 1 | deepseek-r1:8b-llama-distill-q4_K_M | 11/12 | 8/12 |
| 2 | qwen3:8b | 12/12 | 4/12 |
| 2 | deepseek-r1:8b-llama-distill-q4_K_M | 11/12 | 7/12 |
| 3 | qwen3:8b | 10/12 | 6/12 |
| 3 | deepseek-r1:8b-llama-distill-q4_K_M | 11/12 | 6/12 |
| 4 | qwen3:8b | 12/12 | 3/12 |
| 4 | deepseek-r1:8b-llama-distill-q4_K_M | 10/12 | 7/12 |

Consigne choisie : 2

1. Tu vérifies des SMS reçus au Maroc. ARNAQUE : le SMS essaie de tromper la personne pour lui prendre de l'argent, un code ou des informations. SUR : le SMS est un message normal, sans tromperie. Réponds par un seul mot : ARNAQUE ou SUR.
2. Tu vérifies des SMS reçus au Maroc. ARNAQUE : le SMS essaie de tromper la personne pour lui prendre de l'argent, un code ou des informations. SUR : le SMS est un message normal, sans tromperie. Beaucoup de SMS reçus sont normaux. Réponds par un seul mot : ARNAQUE ou SUR.
3. Tu vérifies des SMS reçus au Maroc. ARNAQUE : le SMS essaie de tromper la personne pour lui prendre de l'argent, un code ou des informations. SUR : le SMS est un message normal, sans tromperie. Critère : une demande d'argent, de code, de carte ou de données personnelles faite par quelqu'un qui n'est pas vérifiable. Réponds par un seul mot : ARNAQUE ou SUR.
4. Tu vérifies des SMS reçus au Maroc. ARNAQUE : le SMS essaie de tromper la personne pour lui prendre de l'argent, un code ou des informations. SUR : le SMS est un message normal, sans tromperie. Réponds ARNAQUE seulement si le SMS contient un signe précis de tromperie. En cas de doute, réponds SUR. Réponds par un seul mot : ARNAQUE ou SUR.
