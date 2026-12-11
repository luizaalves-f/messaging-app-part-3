# Réplicas lado a lado — concurrent / fifo

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases divergentes.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `e506bdcecea19f8d` | 18 | 0 |
| Bruno | `b10467943da87610` | 18 | 0 |
| Carla | `e3ae45b393a7f42a` | 18 | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 ≠ | ana: ana-0 | ana: ana-0 | carla: carla-0 |
| 2 ≠ | ana: ana-1 | carla: carla-0 | carla: carla-1 |
| 3 ≠ | ana: ana-2 | bruno: bruno-0 | carla: carla-2 |
| 4 ≠ | ana: ana-3 | ana: ana-1 | bruno: bruno-0 |
| 5 ≠ | ana: ana-4 | bruno: bruno-1 | ana: ana-0 |
| 6 ≠ | ana: ana-5 | ana: ana-2 | carla: carla-3 |
| 7 ≠ | carla: carla-0 | bruno: bruno-2 | carla: carla-4 |
| 8 ≠ | carla: carla-1 | carla: carla-1 | ana: ana-1 |
| 9 ≠ | carla: carla-2 | ana: ana-3 | ana: ana-2 |
| 10 ≠ | carla: carla-3 | bruno: bruno-3 | bruno: bruno-1 |
| 11 ≠ | carla: carla-4 | bruno: bruno-4 | ana: ana-3 |
| 12 ≠ | carla: carla-5 | carla: carla-2 | carla: carla-5 |
| 13 ≠ | bruno: bruno-0 | bruno: bruno-5 | bruno: bruno-2 |
| 14 ≠ | bruno: bruno-1 | ana: ana-4 | ana: ana-4 |
| 15 ≠ | bruno: bruno-2 | carla: carla-3 | bruno: bruno-3 |
| 16 ≠ | bruno: bruno-3 | carla: carla-4 | ana: ana-5 |
| 17 ≠ | bruno: bruno-4 | ana: ana-5 | bruno: bruno-4 |
| 18 ≠ | bruno: bruno-5 | carla: carla-5 | bruno: bruno-5 |
