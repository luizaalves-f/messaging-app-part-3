# Réplicas lado a lado — causal / fifo

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases divergentes.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `82d79851ae08f427` | 2 | 0 |
| Bruno | `82d79851ae08f427` | 2 | 0 |
| Carla | `18517a9a5470e61e` | 2 | 1 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 ≠ | ana: Podemos apagar o banco de testes? | ana: Podemos apagar o banco de testes? | bruno: Sim, pode apagar. ↳ resposta |
| 2 ≠ | bruno: Sim, pode apagar. ↳ resposta | bruno: Sim, pode apagar. ↳ resposta | ana: Podemos apagar o banco de testes? |

Violações causais registradas:

- Carla: `bruno:7bcbee` aplicada na posição 1 antes de `ana:e6f823`, a que ela responde
