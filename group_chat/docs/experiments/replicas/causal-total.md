# Réplicas lado a lado — causal / total

Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem
em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.

**Bases idênticas.**

| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |
| --- | --- | ---: | ---: |
| Ana | `971e564a538fc561` | 2 | 0 |
| Bruno | `971e564a538fc561` | 2 | 0 |
| Carla | `971e564a538fc561` | 2 | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 | ana: Podemos apagar o banco de testes? · seq 1 | ana: Podemos apagar o banco de testes? · seq 1 | ana: Podemos apagar o banco de testes? · seq 1 |
| 2 | bruno: Sim, pode apagar. ↳ resposta · seq 2 | bruno: Sim, pode apagar. ↳ resposta · seq 2 | bruno: Sim, pode apagar. ↳ resposta · seq 2 |
