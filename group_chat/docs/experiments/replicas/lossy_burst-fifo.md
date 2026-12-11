# Réplicas lado a lado — lossy_burst / fifo

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases divergentes.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `40cd85dc389e2c78` | 15 | 0 |
| Bruno | `0ebe70092cd406ed` | 15 | 0 |
| Carla | `85c1b40f4e235b02` | 15 | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 | ana: loss-ana-0 | ana: loss-ana-0 | ana: loss-ana-0 |
| 2 ≠ | carla: loss-carla-0 | ana: loss-ana-1 | carla: loss-carla-0 |
| 3 ≠ | carla: loss-carla-1 | bruno: loss-bruno-0 | ana: loss-ana-1 |
| 4 ≠ | carla: loss-carla-2 | ana: loss-ana-2 | bruno: loss-bruno-0 |
| 5 ≠ | carla: loss-carla-3 | ana: loss-ana-3 | ana: loss-ana-2 |
| 6 ≠ | bruno: loss-bruno-0 | ana: loss-ana-4 | ana: loss-ana-3 |
| 7 ≠ | ana: loss-ana-1 | carla: loss-carla-0 | ana: loss-ana-4 |
| 8 ≠ | ana: loss-ana-2 | carla: loss-carla-1 | bruno: loss-bruno-1 |
| 9 ≠ | ana: loss-ana-3 | carla: loss-carla-2 | bruno: loss-bruno-2 |
| 10 ≠ | ana: loss-ana-4 | carla: loss-carla-3 | bruno: loss-bruno-3 |
| 11 ≠ | carla: loss-carla-4 | bruno: loss-bruno-1 | bruno: loss-bruno-4 |
| 12 ≠ | bruno: loss-bruno-1 | bruno: loss-bruno-2 | carla: loss-carla-1 |
| 13 ≠ | bruno: loss-bruno-2 | bruno: loss-bruno-3 | carla: loss-carla-2 |
| 14 ≠ | bruno: loss-bruno-3 | bruno: loss-bruno-4 | carla: loss-carla-3 |
| 15 ≠ | bruno: loss-bruno-4 | carla: loss-carla-4 | carla: loss-carla-4 |
