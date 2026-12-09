# Réplicas lado a lado — lossy_burst / fifo

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases divergentes.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `5ee146697b2c4c82` | 15 | 0 |
| Bruno | `e92711c0681ae80c` | 15 | 0 |
| Carla | `cef46ac68e40f053` | 15 | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 | ana: loss-ana-0 | ana: loss-ana-0 | ana: loss-ana-0 |
| 2 ≠ | carla: loss-carla-0 | carla: loss-carla-0 | bruno: loss-bruno-0 |
| 3 ≠ | carla: loss-carla-1 | bruno: loss-bruno-0 | ana: loss-ana-1 |
| 4 ≠ | bruno: loss-bruno-0 | carla: loss-carla-1 | ana: loss-ana-2 |
| 5 ≠ | bruno: loss-bruno-1 | carla: loss-carla-2 | ana: loss-ana-3 |
| 6 ≠ | bruno: loss-bruno-2 | carla: loss-carla-3 | ana: loss-ana-4 |
| 7 ≠ | bruno: loss-bruno-3 | carla: loss-carla-4 | bruno: loss-bruno-1 |
| 8 ≠ | bruno: loss-bruno-4 | bruno: loss-bruno-1 | bruno: loss-bruno-2 |
| 9 ≠ | ana: loss-ana-1 | bruno: loss-bruno-2 | bruno: loss-bruno-3 |
| 10 ≠ | ana: loss-ana-2 | bruno: loss-bruno-3 | bruno: loss-bruno-4 |
| 11 ≠ | ana: loss-ana-3 | ana: loss-ana-1 | carla: loss-carla-0 |
| 12 ≠ | ana: loss-ana-4 | bruno: loss-bruno-4 | carla: loss-carla-1 |
| 13 ≠ | carla: loss-carla-2 | ana: loss-ana-2 | carla: loss-carla-2 |
| 14 ≠ | carla: loss-carla-3 | ana: loss-ana-3 | carla: loss-carla-3 |
| 15 ≠ | carla: loss-carla-4 | ana: loss-ana-4 | carla: loss-carla-4 |
