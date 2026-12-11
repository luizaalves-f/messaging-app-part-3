# Réplicas lado a lado — concurrent / total

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases idênticas.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `e2bd64eb5f374577` | 18 | 0 |
| Bruno | `e2bd64eb5f374577` | 18 | 0 |
| Carla | `e2bd64eb5f374577` | 18 | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 | ana: ana-0 · seq 1 | ana: ana-0 · seq 1 | ana: ana-0 · seq 1 |
| 2 | ana: ana-1 · seq 2 | ana: ana-1 · seq 2 | ana: ana-1 · seq 2 |
| 3 | ana: ana-2 · seq 3 | ana: ana-2 · seq 3 | ana: ana-2 · seq 3 |
| 4 | bruno: bruno-0 · seq 4 | bruno: bruno-0 · seq 4 | bruno: bruno-0 · seq 4 |
| 5 | carla: carla-0 · seq 5 | carla: carla-0 · seq 5 | carla: carla-0 · seq 5 |
| 6 | ana: ana-3 · seq 6 | ana: ana-3 · seq 6 | ana: ana-3 · seq 6 |
| 7 | carla: carla-1 · seq 7 | carla: carla-1 · seq 7 | carla: carla-1 · seq 7 |
| 8 | bruno: bruno-1 · seq 8 | bruno: bruno-1 · seq 8 | bruno: bruno-1 · seq 8 |
| 9 | ana: ana-4 · seq 9 | ana: ana-4 · seq 9 | ana: ana-4 · seq 9 |
| 10 | carla: carla-2 · seq 10 | carla: carla-2 · seq 10 | carla: carla-2 · seq 10 |
| 11 | carla: carla-3 · seq 11 | carla: carla-3 · seq 11 | carla: carla-3 · seq 11 |
| 12 | bruno: bruno-2 · seq 12 | bruno: bruno-2 · seq 12 | bruno: bruno-2 · seq 12 |
| 13 | carla: carla-4 · seq 13 | carla: carla-4 · seq 13 | carla: carla-4 · seq 13 |
| 14 | ana: ana-5 · seq 14 | ana: ana-5 · seq 14 | ana: ana-5 · seq 14 |
| 15 | bruno: bruno-3 · seq 15 | bruno: bruno-3 · seq 15 | bruno: bruno-3 · seq 15 |
| 16 | bruno: bruno-4 · seq 16 | bruno: bruno-4 · seq 16 | bruno: bruno-4 · seq 16 |
| 17 | carla: carla-5 · seq 17 | carla: carla-5 · seq 17 | carla: carla-5 · seq 17 |
| 18 | bruno: bruno-5 · seq 18 | bruno: bruno-5 · seq 18 | bruno: bruno-5 · seq 18 |
