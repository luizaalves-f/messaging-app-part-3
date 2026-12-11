# Resultados dos experimentos — Parte 3

Cada trial usa 3 peers locais (Ana, Bruno, Carla), cada um com réplica SQLite.
Consistência = mesmo digest SHA-256 do estado persistido em todas as réplicas,
após ociosidade (sem ACKs pendentes nem buffer FIFO).

| Cenário | Modo | Trials | BD consistente | Memória consistente | Violações causais (média) | Tempo médio (ms) | Retransmissões (média) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concurrent | fifo | 5 | 0/5 | 0/5 | 0.0 | 111 | 0.0 |
| concurrent | total | 5 | 5/5 | 5/5 | 0.0 | 153 | 0.0 |
| causal | fifo | 5 | 0/5 | 0/5 | 1.0 | 362 | 0.0 |
| causal | total | 5 | 5/5 | 5/5 | 0.0 | 407 | 0.0 |
| lossy_burst | fifo | 5 | 0/5 | 0/5 | 0.0 | 521 | 60.4 |
| lossy_burst | total | 5 | 5/5 | 5/5 | 0.0 | 607 | 82.8 |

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

## Falha do sequenciador (ordem total)

O sequenciador cai depois que cada peer teve 2 comandos
ordenados; cada sobrevivente envia então um comando novo, observado por
2 s.
Prefixo consistente = a sequência de cada réplica é um prefixo da mais longa.

| Variante | Trials | Aplicados após a queda | Propostas pendentes (média) | Retransmissões sem resposta (média) | Sobreviventes idênticos | Prefixo consistente |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sequencer_crash_idle | 5 | 0 | 2.0 | 64.6 | 5/5 | 5/5 |
| sequencer_crash_mid_order | 5 | 0 | 2.0 | 64.0 | 0/5 | 5/5 |

- **sequencer_crash_idle:** a queda ocorre entre comandos. Nenhuma proposta nova
  é aplicada (perda de disponibilidade), e os sobreviventes seguem idênticos.
- **sequencer_crash_mid_order:** a queda ocorre durante o multicast de um ORDER,
  que chega a um sobrevivente e não ao outro. As bases deixam de ser idênticas,
  mas a atrasada é um prefixo da outra: nenhuma réplica aplica ordem diferente.

Arquivos gerados: `results.json`, `results.csv`, `summary.md`,
`sequencer_crash.json`, `sequencer_crash.csv` e, em `replicas/`, o conteúdo das
réplicas SQLite lado a lado no trial 1 de cada cenário e modo.
