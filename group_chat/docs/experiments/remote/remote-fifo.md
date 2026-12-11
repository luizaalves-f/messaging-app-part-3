# Experimento remoto — modo fifo

20 lotes de 18 mensagens (6 por peer, enviadas ao mesmo tempo), sem atrasos artificiais.

| Modo | Lotes | Lotes na mesma ordem em todas as réplicas | Tempo médio por lote (ms) | Retransmissões (média) | Bases idênticas ao fim |
| --- | ---: | ---: | ---: | ---: | --- |
| fifo | 20 | 0/20 | 3860 | 0.0 | não |

Digests finais das bases SQLite:

- ana: `636c2765594d4286`
- bruno: `55181f6eaf2bf232`
- carla: `9581dc7ba5548309`

O tempo por lote inclui a latência HTTP entre quem roda o experimento e os peers.
