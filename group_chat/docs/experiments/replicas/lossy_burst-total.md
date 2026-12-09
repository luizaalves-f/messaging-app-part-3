# Réplicas lado a lado — lossy_burst / total

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases idênticas.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `af3c8d61e71cfecc` | 15 | 0 |
| Bruno | `af3c8d61e71cfecc` | 15 | 0 |
| Carla | `af3c8d61e71cfecc` | 15 | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 | bruno: loss-bruno-0 · seq 1 | bruno: loss-bruno-0 · seq 1 | bruno: loss-bruno-0 · seq 1 |
| 2 | carla: loss-carla-0 · seq 2 | carla: loss-carla-0 · seq 2 | carla: loss-carla-0 · seq 2 |
| 3 | carla: loss-carla-1 · seq 3 | carla: loss-carla-1 · seq 3 | carla: loss-carla-1 · seq 3 |
| 4 | carla: loss-carla-2 · seq 4 | carla: loss-carla-2 · seq 4 | carla: loss-carla-2 · seq 4 |
| 5 | carla: loss-carla-3 · seq 5 | carla: loss-carla-3 · seq 5 | carla: loss-carla-3 · seq 5 |
| 6 | carla: loss-carla-4 · seq 6 | carla: loss-carla-4 · seq 6 | carla: loss-carla-4 · seq 6 |
| 7 | ana: loss-ana-0 · seq 7 | ana: loss-ana-0 · seq 7 | ana: loss-ana-0 · seq 7 |
| 8 | ana: loss-ana-1 · seq 8 | ana: loss-ana-1 · seq 8 | ana: loss-ana-1 · seq 8 |
| 9 | ana: loss-ana-2 · seq 9 | ana: loss-ana-2 · seq 9 | ana: loss-ana-2 · seq 9 |
| 10 | ana: loss-ana-3 · seq 10 | ana: loss-ana-3 · seq 10 | ana: loss-ana-3 · seq 10 |
| 11 | ana: loss-ana-4 · seq 11 | ana: loss-ana-4 · seq 11 | ana: loss-ana-4 · seq 11 |
| 12 | bruno: loss-bruno-1 · seq 12 | bruno: loss-bruno-1 · seq 12 | bruno: loss-bruno-1 · seq 12 |
| 13 | bruno: loss-bruno-2 · seq 13 | bruno: loss-bruno-2 · seq 13 | bruno: loss-bruno-2 · seq 13 |
| 14 | bruno: loss-bruno-3 · seq 14 | bruno: loss-bruno-3 · seq 14 | bruno: loss-bruno-3 · seq 14 |
| 15 | bruno: loss-bruno-4 · seq 15 | bruno: loss-bruno-4 · seq 15 | bruno: loss-bruno-4 · seq 15 |
