# Experimento remoto — modo total

20 lotes de 18 mensagens (6 por peer, enviadas ao mesmo tempo), sem atrasos artificiais.

| Modo | Lotes | Lotes na mesma ordem em todas as réplicas | Tempo médio por lote (ms) | Retransmissões (média) | Bases idênticas ao fim |
| --- | ---: | ---: | ---: | ---: | --- |
| total | 20 | 20/20 | 3781 | 0.0 | sim |

Digests finais das bases SQLite:

- ana: `44662c78fcd455f3`
- bruno: `44662c78fcd455f3`
- carla: `44662c78fcd455f3`

O tempo por lote inclui a latência HTTP entre quem roda o experimento e os peers.
