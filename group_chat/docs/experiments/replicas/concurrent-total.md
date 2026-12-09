# Réplicas lado a lado — concurrent / total

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases idênticas.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `6aadd496242bb8a6` | 18 | 0 |
| Bruno | `6aadd496242bb8a6` | 18 | 0 |
| Carla | `6aadd496242bb8a6` | 18 | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 | ana: ana-0 · seq 1 | ana: ana-0 · seq 1 | ana: ana-0 · seq 1 |
| 2 | bruno: bruno-0 · seq 2 | bruno: bruno-0 · seq 2 | bruno: bruno-0 · seq 2 |
| 3 | carla: carla-0 · seq 3 | carla: carla-0 · seq 3 | carla: carla-0 · seq 3 |
| 4 | ana: ana-1 · seq 4 | ana: ana-1 · seq 4 | ana: ana-1 · seq 4 |
| 5 | carla: carla-1 · seq 5 | carla: carla-1 · seq 5 | carla: carla-1 · seq 5 |
| 6 | bruno: bruno-1 · seq 6 | bruno: bruno-1 · seq 6 | bruno: bruno-1 · seq 6 |
| 7 | ana: ana-2 · seq 7 | ana: ana-2 · seq 7 | ana: ana-2 · seq 7 |
| 8 | ana: ana-3 · seq 8 | ana: ana-3 · seq 8 | ana: ana-3 · seq 8 |
| 9 | ana: ana-4 · seq 9 | ana: ana-4 · seq 9 | ana: ana-4 · seq 9 |
| 10 | carla: carla-2 · seq 10 | carla: carla-2 · seq 10 | carla: carla-2 · seq 10 |
| 11 | bruno: bruno-2 · seq 11 | bruno: bruno-2 · seq 11 | bruno: bruno-2 · seq 11 |
| 12 | ana: ana-5 · seq 12 | ana: ana-5 · seq 12 | ana: ana-5 · seq 12 |
| 13 | bruno: bruno-3 · seq 13 | bruno: bruno-3 · seq 13 | bruno: bruno-3 · seq 13 |
| 14 | carla: carla-3 · seq 14 | carla: carla-3 · seq 14 | carla: carla-3 · seq 14 |
| 15 | bruno: bruno-4 · seq 15 | bruno: bruno-4 · seq 15 | bruno: bruno-4 · seq 15 |
| 16 | carla: carla-4 · seq 16 | carla: carla-4 · seq 16 | carla: carla-4 · seq 16 |
| 17 | carla: carla-5 · seq 17 | carla: carla-5 · seq 17 | carla: carla-5 · seq 17 |
| 18 | bruno: bruno-5 · seq 18 | bruno: bruno-5 · seq 18 | bruno: bruno-5 · seq 18 |
