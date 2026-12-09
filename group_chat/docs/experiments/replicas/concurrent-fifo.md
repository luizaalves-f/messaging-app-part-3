# Réplicas lado a lado — concurrent / fifo

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases divergentes.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `38bb4d578070d00a` | 18 | 0 |
| Bruno | `0f47918644b5e965` | 18 | 0 |
| Carla | `22af6777e7bfec19` | 18 | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 ≠ | bruno: bruno-0 | ana: ana-0 | carla: carla-0 |
| 2 ≠ | carla: carla-0 | ana: ana-1 | carla: carla-1 |
| 3 ≠ | ana: ana-0 | bruno: bruno-0 | carla: carla-2 |
| 4 ≠ | carla: carla-1 | carla: carla-0 | carla: carla-3 |
| 5 ≠ | ana: ana-1 | ana: ana-2 | bruno: bruno-0 |
| 6 ≠ | bruno: bruno-1 | bruno: bruno-1 | ana: ana-0 |
| 7 ≠ | carla: carla-2 | carla: carla-1 | carla: carla-4 |
| 8 ≠ | ana: ana-2 | ana: ana-3 | ana: ana-1 |
| 9 ≠ | carla: carla-3 | carla: carla-2 | bruno: bruno-1 |
| 10 ≠ | bruno: bruno-2 | bruno: bruno-2 | carla: carla-5 |
| 11 ≠ | ana: ana-3 | carla: carla-3 | ana: ana-2 |
| 12 ≠ | bruno: bruno-3 | ana: ana-4 | bruno: bruno-2 |
| 13 ≠ | carla: carla-4 | bruno: bruno-3 | ana: ana-3 |
| 14 ≠ | bruno: bruno-4 | carla: carla-4 | bruno: bruno-3 |
| 15 ≠ | ana: ana-4 | ana: ana-5 | ana: ana-4 |
| 16 ≠ | bruno: bruno-5 | bruno: bruno-4 | bruno: bruno-4 |
| 17 ≠ | carla: carla-5 | carla: carla-5 | bruno: bruno-5 |
| 18 ≠ | ana: ana-5 | bruno: bruno-5 | ana: ana-5 |
