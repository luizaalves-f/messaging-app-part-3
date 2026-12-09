# Resultados dos experimentos — Parte 3

Cada trial usa 3 peers locais (Ana, Bruno, Carla), cada um com réplica SQLite.
Consistência = mesmo digest SHA-256 do estado persistido em todas as réplicas,
após ociosidade (sem ACKs pendentes nem buffer FIFO).

| Cenário | Modo | Trials | BD consistente | Memória consistente | Violações causais (média) | Tempo médio (ms) | Retransmissões (média) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concurrent | fifo | 5 | 0/5 | 0/5 | 0.0 | 144 | 0.0 |
| concurrent | total | 5 | 5/5 | 5/5 | 0.0 | 240 | 10.0 |
| causal | fifo | 5 | 0/5 | 0/5 | 1.0 | 371 | 0.0 |
| causal | total | 5 | 5/5 | 5/5 | 0.0 | 418 | 0.0 |
| lossy_burst | fifo | 5 | 0/5 | 0/5 | 0.0 | 452 | 58.6 |
| lossy_burst | total | 5 | 5/5 | 5/5 | 0.0 | 689 | 80.2 |

## Leitura

- **concurrent / fifo:** as réplicas recebem o mesmo conjunto de comandos, mas
  em ordens diferentes → digests divergem (inconsistência).
- **concurrent / total:** o sequenciador impõe uma única sequência global →
  digests idênticos na memória e no SQLite.
- **causal / fifo:** a resposta pode ser aplicada antes da pergunta em alguma
  réplica → violação causal registrada e estados finais diferentes.
- **causal / total:** a pergunta recebe `global_seq` menor que a resposta;
  todas as réplicas aplicam nessa ordem.
- **lossy_burst / total:** mesmo com ~35% de perda de DATA/ACK, a retransmissão
  + ordem total mantêm as bases idênticas após estabilizar.

Arquivos gerados: `results.json`, `results.csv`, `summary.md` e, em `replicas/`,
o conteúdo das réplicas SQLite lado a lado no trial 1 de cada cenário e modo.
