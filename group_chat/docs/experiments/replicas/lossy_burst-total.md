# Réplicas lado a lado — lossy_burst / total

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases idênticas.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `630e6f91eb27a343` | 15 | 0 |
| Bruno | `630e6f91eb27a343` | 15 | 0 |
| Carla | `630e6f91eb27a343` | 15 | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 | ana: loss-ana-0 · seq 1 | ana: loss-ana-0 · seq 1 | ana: loss-ana-0 · seq 1 |
| 2 | ana: loss-ana-1 · seq 2 | ana: loss-ana-1 · seq 2 | ana: loss-ana-1 · seq 2 |
| 3 | ana: loss-ana-2 · seq 3 | ana: loss-ana-2 · seq 3 | ana: loss-ana-2 · seq 3 |
| 4 | bruno: loss-bruno-0 · seq 4 | bruno: loss-bruno-0 · seq 4 | bruno: loss-bruno-0 · seq 4 |
| 5 | ana: loss-ana-3 · seq 5 | ana: loss-ana-3 · seq 5 | ana: loss-ana-3 · seq 5 |
| 6 | bruno: loss-bruno-1 · seq 6 | bruno: loss-bruno-1 · seq 6 | bruno: loss-bruno-1 · seq 6 |
| 7 | ana: loss-ana-4 · seq 7 | ana: loss-ana-4 · seq 7 | ana: loss-ana-4 · seq 7 |
| 8 | bruno: loss-bruno-2 · seq 8 | bruno: loss-bruno-2 · seq 8 | bruno: loss-bruno-2 · seq 8 |
| 9 | carla: loss-carla-0 · seq 9 | carla: loss-carla-0 · seq 9 | carla: loss-carla-0 · seq 9 |
| 10 | carla: loss-carla-1 · seq 10 | carla: loss-carla-1 · seq 10 | carla: loss-carla-1 · seq 10 |
| 11 | carla: loss-carla-2 · seq 11 | carla: loss-carla-2 · seq 11 | carla: loss-carla-2 · seq 11 |
| 12 | carla: loss-carla-3 · seq 12 | carla: loss-carla-3 · seq 12 | carla: loss-carla-3 · seq 12 |
| 13 | carla: loss-carla-4 · seq 13 | carla: loss-carla-4 · seq 13 | carla: loss-carla-4 · seq 13 |
| 14 | bruno: loss-bruno-3 · seq 14 | bruno: loss-bruno-3 · seq 14 | bruno: loss-bruno-3 · seq 14 |
| 15 | bruno: loss-bruno-4 · seq 15 | bruno: loss-bruno-4 · seq 15 | bruno: loss-bruno-4 · seq 15 |
