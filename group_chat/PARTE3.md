# Parte 3 — Ordenação total e consistência entre réplicas de base de dados

Partindo da Parte 2 (`group_chat/`), esta parte formaliza o **mecanismo de coordenação por ordenação total de mensagens** (Cap. 5) e mede se ele é suficiente para manter **réplicas de base de dados** consistentes.

Cada peer deixa de ser só um processo com estado em memória: após aplicar um comando, ele **persiste o efeito em SQLite**. A consistência entre arquivos `ana.sqlite3`, `bruno.sqlite3` e `carla.sqlite3` é a evidência pedida pelo enunciado.

![Arquitetura: painel, três peers com SQLite e barramento UDP](docs/arquitetura-parte3.svg)

## Problema

Em um sistema replicado, cada nó aplica *writes* localmente. Se a ordem de aplicação diverge, o estado final diverge — mesmo que todos recebam o mesmo conjunto de operações.

Com apenas **FIFO por remetente** (garantia da Parte 1):

- a ordem entre autores distintos não é global;
- uma resposta pode ser aplicada antes da pergunta;
- os digests das réplicas SQLite **divergem**.

Com **ordenação total** (sequenciador fixo):

- existe uma única sequência `global_seq = 1, 2, 3, …`;
- todas as réplicas aplicam o mesmo prefixo na mesma ordem;
- memória e SQLite convergem para o **mesmo digest SHA-256**.

## Mecanismo de coordenação (Cap. 5)

Adotamos o **algoritmo do sequenciador**, clássico para *totally ordered multicast*:

1. O autor envia `PROPOSE(command)` ao sequenciador (unicast confiável).
2. O sequenciador (primeiro membro da configuração, tipicamente Ana) atribui o próximo `global_seq` e faz multicast de `ORDER(global_seq, command)`.
3. Cada peer entrega `ORDER` em ordem contínua (`expected_global`) e só então aplica o comando no modelo e no SQLite.

![Diagrama de sequência PROPOSE → ORDER → persistência](docs/sequencia-ordem-total.svg)

```text
Autor ── PROPOSE(command) ──► Sequenciador
Sequenciador atribui global_seq
Sequenciador ── ORDER(global_seq, command) ──► Todos os peers
Cada peer: apply(command) → INSERT/UPDATE no SQLite local
```

Propriedades relevantes:

| Propriedade | Como é obtida |
| --- | --- |
| Entrega confiável | ACK + retransmissão no transporte UDP (`transport.py`) |
| FIFO por fluxo | Buffer de mensagens adiantadas no transporte |
| Ordem total | Um único sequenciador numera todos os comandos de aplicação |
| Determinismo | `Conversation.apply` não usa relógio nem aleatoriedade |
| Persistência | `ReplicaStore` grava o mesmo efeito que a memória |

O sequenciador **não** usa relógio de parede. A ordem é a ordem de atribuição de `global_seq`. Propostas retransmitidas pelo transporte são deduplicadas por ID de comando, para não consumir duas posições.

### Por que sequenciador e não relógios de Lamport

O Cap. 5 apresenta duas formas de obter multicast totalmente ordenado: o **sequenciador** e os **relógios lógicos de Lamport** (cada mensagem é multicast com seu timestamp, todos confirmam para todos, e cada processo entrega a mensagem do topo da fila quando ela foi confirmada por todos).

| Critério | Sequenciador (adotado) | Relógios de Lamport |
| --- | --- | --- |
| Mensagens por comando (N peers) | O(N): 1 `PROPOSE` + N `ORDER` | O(N²): N mensagens + N·(N−1) confirmações |
| Latência | 2 saltos (autor → sequenciador → todos) | 2 saltos, mas limitada pelo peer mais lento, pois é preciso ouvir **todos** |
| Falha de um processo | Bloqueia se o **sequenciador** cair | Bloqueia se **qualquer** peer cair (ninguém recebe todas as confirmações) |
| Gargalo | Sequenciador concentra a numeração | Carga distribuída |
| Complexidade | Baixa: um contador e um buffer | Maior: filas por timestamp, desempate por ID e controle de confirmações |

Para um grupo pequeno e fixo, o sequenciador é mais simples e troca menos mensagens. Seu ponto único de falha não é pior que o da alternativa, que depende da presença de todos os peers.

### O que a ordem total garante (e o que não garante)

**Garante (após estabilizar):** se todas as réplicas vivas processaram o mesmo conjunto de `ORDER` até `n`, então:

- a sequência de eventos é idêntica;
- o conteúdo das tabelas `messages` / `events` é idêntico;
- os digests SHA-256 (memória e SQLite) coincidem.

Isso corresponde a **consistência sequencial** (ver [Modelo de consistência atingido](#modelo-de-consistência-atingido-cap-7)) sob a hipótese de que o sequenciador está disponível e a rede eventualmente entrega os datagramas (modelo de falhas do laboratório).

**Não garante:**

- disponibilidade se o sequenciador cair (ponto único de falha; sem eleição) — ver [Falha do sequenciador](#falha-do-sequenciador);
- progresso sob partição permanente;
- causalidade em protocolos arbitrários — aqui a causalidade de *replies* é reforçada pela regra da aplicação (“só responder a mensagem já aplicada”) + ordem total;
- snapshot distribuído atômico via HTTP: a comparação do painel deve ser lida com as réplicas ociosas.

### Modelo de consistência atingido (Cap. 7)

Nos termos dos modelos de consistência centrados em dados, o sistema oferece **consistência sequencial**: o resultado é o mesmo que se todas as operações de todos os peers fossem executadas em alguma ordem sequencial única, e as operações de cada peer aparecem nessa ordem na sequência em que ele as emitiu.

| Condição da consistência sequencial | Como o sistema a satisfaz |
| --- | --- |
| Todas as réplicas veem as escritas na **mesma ordem** | O sequenciador atribui um único `global_seq`, e cada peer só aplica `ORDER` em sequência contínua |
| A ordem respeita a **ordem de programa** de cada peer | As propostas de um peer chegam ao sequenciador por um canal confiável e FIFO, então recebem `global_seq` na ordem em que foram enviadas |

Somada à regra da aplicação (“só responder a mensagem já aplicada”), essa ordem garante que uma resposta nunca é aplicada antes da pergunta: quando o autor responde, a pergunta já recebeu seu `global_seq`, e a resposta necessariamente recebe um número maior. Isso explica a ausência de violações causais nos experimentos em ordem total.

O sistema **não** é linearizável: as leituras (`/state` e o painel) são respondidas pela réplica local, sem consultar o sequenciador. Uma réplica atrasada pode mostrar um estado antigo, mas sempre um **prefixo** da sequência global, nunca uma ordem diferente. Por isso a comparação de digests é feita com as réplicas ociosas.

## Réplica de base de dados

Implementação em [`store.py`](store.py):

```text
meta(epoch, peer_id)
messages(id, author, text, reply_to, edited, deleted, global_seq, position)
events(position, command_id, author, kind, command_json, accepted, reason, global_seq)
causal_violations(message_id, missing, position)
```

Cada peer é um processo com três threads: HTTP, transporte UDP e aplicação. O diagrama mostra o caminho de um comando desde o `POST /command` até a gravação no SQLite.

![Implementação de um peer: thread HTTP, thread UDP com ACK, retransmissão e FIFO, e thread de aplicação que numera, confere a sequência global, aplica e persiste](docs/implementacao-peer.svg)

Fluxo no peer ([`node.py`](node.py)):

1. chega `ORDER` (ou `FIFO` no modo de contraste);
2. `Conversation.apply` decide aceitar/rejeitar;
3. `ReplicaStore.persist_apply` grava o efeito na mesma seção crítica;
4. `/state` expõe `digest` (memória) e `database.digest` (SQLite).

O painel só declara **sincronizado** quando memória e bases coincidem entre todos os peers.

## Experimentos e evidência

Script reproduzível:

```bash
python3 -m group_chat experiment --trials 5
```

Gera em [`docs/experiments/`](docs/experiments/):

- `results.json` / `results.csv` — cada trial;
- `summary.md` — tabela agregada;
- `replicas/` — conteúdo das réplicas SQLite lado a lado, no trial 1 de cada cenário e modo;
- `sequencer_crash.json` / `sequencer_crash.csv` — cada trial do experimento de falha do sequenciador;
- `remote/` — cada lote do experimento com os peers na AWS, gerado pelo subcomando `experiment-remote` (ver [Validação em regiões AWS diferentes](#validação-em-regiões-aws-diferentes)).

### Resultados obtidos (5 trials por célula)

![Gráfico: FIFO 0/5 vs ordem total 5/5 nos três cenários](docs/consistencia-experimentos.svg)

| Cenário | Modo | BD consistente | Memória consistente | Violações causais (média) | Tempo médio (ms) | Retransmissões (média) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| concurrent | fifo | **0/5** | 0/5 | 0.0 | ~111 | 0 |
| concurrent | total | **5/5** | 5/5 | 0.0 | ~153 | 0 |
| causal | fifo | **0/5** | 0/5 | 1.0 | ~362 | 0 |
| causal | total | **5/5** | 5/5 | 0.0 | ~407 | 0 |
| lossy_burst | fifo | **0/5** | 0/5 | 0.0 | ~521 | ~60 |
| lossy_burst | total | **5/5** | 5/5 | 0.0 | ~607 | ~83 |

O FIFO aparece com 0/5 em todos os cenários porque os experimentos usam atrasos fixos de propósito, para forçar as mensagens a chegarem em ordens diferentes. O objetivo não é medir com que frequência o FIFO falha, e sim mostrar que ele não garante consistência, para o que basta um contraexemplo. Já a ordem total, nas mesmas condições e até com perda de pacotes, convergiu em 100% dos casos.

Leitura:

1. **concurrent:** 18 writes simultâneos com atrasos assimétricos. Em FIFO as ordens de intercalação diferem → bases divergem em 100% dos trials. Em ordem total, 100% de convergência (custo: um pouco mais de latência pelo hop do sequenciador).
2. **causal:** pergunta de Ana atrasada até Carla; Bruno responde assim que aplica a pergunta. Em FIFO, Carla registra violação causal e o digest final diverge. Em ordem total, pergunta sempre precede resposta.
3. **lossy_burst:** 15 writes com ~35% de perda de DATA/ACK. A retransmissão recupera pacotes; só a ordem total faz as bases ficarem iguais. FIFO retransmite, mas ainda diverge na ordem entre autores.

### Réplicas lado a lado

O digest prova que as bases divergem; o conteúdo das tabelas mostra **em que** elas divergem. Abaixo, a tabela `messages` lida de cada arquivo SQLite ao fim do trial 1 do cenário **causal**. Linhas marcadas com ≠ diferem entre réplicas.

**FIFO**: bases divergentes.

| Réplica | Digest SHA-256 (BD) | Violações causais |
| --- | --- | ---: |
| Ana | `8226e4ea826a3aba` | 0 |
| Bruno | `8226e4ea826a3aba` | 0 |
| Carla | `ec86a5a136b6fdc0` | 1 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 ≠ | ana: Podemos apagar o banco de testes? | ana: Podemos apagar o banco de testes? | bruno: Sim, pode apagar. ↳ resposta |
| 2 ≠ | bruno: Sim, pode apagar. ↳ resposta | bruno: Sim, pode apagar. ↳ resposta | ana: Podemos apagar o banco de testes? |

Carla recebe as duas mensagens, mas grava a resposta **antes** da pergunta, porque o FIFO só ordena as mensagens de um mesmo remetente. As três bases têm as mesmas linhas, em ordem diferente, e o digest da Carla diverge.

**Ordem total**: bases idênticas.

| Réplica | Digest SHA-256 (BD) | Violações causais |
| --- | --- | ---: |
| Ana | `680fef065f02a3c2` | 0 |
| Bruno | `680fef065f02a3c2` | 0 |
| Carla | `680fef065f02a3c2` | 0 |

| # | Ana | Bruno | Carla |
| ---: | --- | --- | --- |
| 1 | ana: Podemos apagar o banco de testes? · seq 1 | ana: Podemos apagar o banco de testes? · seq 1 | ana: Podemos apagar o banco de testes? · seq 1 |
| 2 | bruno: Sim, pode apagar. ↳ resposta · seq 2 | bruno: Sim, pode apagar. ↳ resposta · seq 2 | bruno: Sim, pode apagar. ↳ resposta · seq 2 |

O sequenciador atribui `global_seq` 1 à pergunta e 2 à resposta, e todas as réplicas gravam nessa ordem, inclusive a Carla, que recebeu a pergunta com atraso.

Os demais cenários estão em [`docs/experiments/replicas/`](docs/experiments/replicas/): [concurrent/fifo](docs/experiments/replicas/concurrent-fifo.md), [concurrent/total](docs/experiments/replicas/concurrent-total.md), [lossy_burst/fifo](docs/experiments/replicas/lossy_burst-fifo.md) e [lossy_burst/total](docs/experiments/replicas/lossy_burst-total.md).

### Falha do sequenciador

A ordem total depende de um sequenciador único. Para medir o efeito da sua queda, o experimento ordena 2 comandos de cada peer (6 no total), derruba a Ana (sequenciadora), faz Bruno e Carla proporem um comando novo cada e observa as réplicas por 2 s. São duas variantes:

- **idle:** a queda ocorre entre comandos;
- **mid_order:** a queda ocorre durante o multicast de um `ORDER`. O Bruno propõe um comando, a Ana o numera como `global_seq` 7 e cai logo depois de o Bruno aplicá-lo, antes de o envio para a Carla (atrasado em 300 ms) sair.

| Variante | Trials | Eventos (Ana / Bruno / Carla) | Aplicados após a queda | Propostas pendentes | Sobreviventes idênticos | Prefixo consistente |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| idle | 5 | 6 / 6 / 6 | 0 | 2 | 5/5 | 5/5 |
| mid_order | 5 | 7 / 7 / 6 | 0 | 2 | **0/5** | **5/5** |

*Prefixo consistente:* a sequência gravada em cada réplica é um prefixo da mais longa.

Leitura:

1. **Perde-se disponibilidade.** Nas duas variantes, nenhuma proposta feita depois da queda foi aplicada. Os sobreviventes retransmitiram as propostas cerca de 64 vezes em 2 s, sem resposta.
2. **Não se perde consistência.** Na variante idle, os sobreviventes continuam idênticos. Na mid_order, a Carla fica uma posição atrás do Bruno e as bases deixam de ser idênticas, mas a dela é um prefixo exato da dele: nenhuma réplica aplicou uma ordem diferente.
3. **O atraso é permanente.** Sem eleição de novo sequenciador nem recuperação, a Carla nunca recebe a `global_seq` 7. É o limite "sem failover" descrito em [Limites](#limites-herdados-e-explícitos). A situação é de réplica atrasada, não em conflito, o que bate com o modelo da seção [Modelo de consistência atingido](#modelo-de-consistência-atingido-cap-7).

Dados por trial em [`docs/experiments/sequencer_crash.csv`](docs/experiments/sequencer_crash.csv).

### Validação em regiões AWS diferentes

Os experimentos anteriores rodam os três peers numa mesma máquina, com atrasos simulados. Para conferir o resultado numa rede real, os peers rodaram em instâncias EC2 de duas regiões AWS e foram controlados de um computador no Brasil pelo subcomando `experiment-remote`. O passo a passo está em [Como executar](#peers-em-regiões-aws-diferentes).

| Peer | Região | Papel |
| --- | --- | --- |
| Ana | `us-east-1` (Virgínia) | sequenciadora |
| Bruno | `us-east-1` (Virgínia) | |
| Carla | `us-west-2` (Oregon) | |

![Topologia na AWS: Ana e Bruno na Virgínia, Carla no Oregon, UDP 6789 entre os peers e HTTP 9200 até o computador local](docs/topologia-aws.svg)

Em cada lote, cada peer recebe 6 comandos ao mesmo tempo (18 no total), sem atraso artificial e sem perda. Ao fim do lote, compara-se a ordem gravada em cada réplica. Foram 20 lotes por modo, cada modo numa sessão própria.

| Modo | Mesma ordem nas 3 réplicas | Ana = Bruno | Carla = outras | Retransmissões | Bases ao fim |
| --- | ---: | ---: | ---: | ---: | --- |
| fifo | **0/20** | 19/20 | 0/20 | 0 | diferentes (`636c2765`, `55181f6e`, `9581dc7b`) |
| total | **20/20** | 20/20 | 20/20 | 0 | idênticas (`44662c78` nas três) |

Leitura:

1. **A ordem total convergiu em todos os lotes:** 360 mensagens concorrentes trafegaram pela rede real entre as costas leste e oeste dos EUA, e as três bases terminaram iguais.
2. **No FIFO, a divergência acompanha a geografia.** Ana e Bruno, na mesma região, gravaram a mesma ordem em 19 dos 20 lotes. A Carla, na outra costa, recebia as mensagens dos outros depois das próprias e divergiu em todos. Não houve perda nem retransmissão: a diferença de latência basta para separar as réplicas.
3. **O tempo por lote não mede o sequenciador.** A média foi de 3,8 s em ordem total e 3,9 s em FIFO, com variação entre 2,9 e 6,0 s. Essa medida inclui as requisições HTTP do Brasil até os EUA, que dominam o tempo. O custo do sequenciador está na tabela de [resultados locais](#resultados-obtidos-5-trials-por-célula) (dezenas de milissegundos).

**Ordem total:** mesma conversa e mesma base nas três regiões.

![Painel em ordem total: as três réplicas sincronizadas, com 369 mensagens e o mesmo digest 44662c78](docs/images/aws/aws-total-visao-geral.png)

![Colunas em ordem total: as mensagens #1, #2 e #3 na mesma ordem nas três réplicas](docs/images/aws/aws-total-colunas.png)

O painel mostra 369 mensagens: as 9 primeiras vieram de um teste de conferência rodado antes, na mesma sessão. Os 20 lotes do experimento são as mensagens 10 a 369.

**FIFO:** mesmas operações, três bases diferentes. No fim do lote 20, a Carla grava `lote-20-ana-5` antes das próprias mensagens; Ana e Bruno, não.

![Painel em FIFO: mesmas operações, conversas diferentes, com três digests distintos](docs/images/aws/aws-fifo-visao-geral.png)

![Colunas em FIFO: cada réplica marca as mensagens como recebidas por FIFO, e os digests do rodapé diferem](docs/images/aws/aws-fifo-colunas.png)

Dados por lote em [`docs/experiments/remote/`](docs/experiments/remote/).

Conclusão experimental: **a ordenação total é eficaz para garantir consistência entre as réplicas SQLite** neste desenho, inclusive com os peers em regiões AWS diferentes; FIFO confiável **não** basta. Quando o sequenciador cai, o sistema perde disponibilidade, mas não consistência: as réplicas param ou ficam atrasadas, sem nunca aplicar ordens diferentes.

## Como executar

Mesmos comandos da Parte 2. O painel agora mostra o prefixo do digest da base (`bd …`) em cada coluna.

```bash
# Demonstração interativa (3 peers + painel)
python3 -m group_chat

# Experimentos de consistência (Parte 3)
python3 -m group_chat experiment --trials 5

# Peer com diretório explícito da réplica
python3 -m group_chat peer --config group_chat/example-config.json --id ana \
  --data-dir /tmp/replicas/ana
```

Testes (inclui persistência):

```bash
python3 -m unittest discover -s group_chat/tests -v
```

### Peers em regiões AWS diferentes

O experimento remoto (`experiment-remote`) controla peers que já estão rodando em outras máquinas, só pela API HTTP. Abaixo, o passo a passo do cenário usado na [validação na AWS](#validação-em-regiões-aws-diferentes): três instâncias EC2 em duas regiões e o experimento rodando a partir de um computador local.

1. **Instâncias:** crie três instâncias EC2 do tipo `t2.micro` ou `t3.micro`:

   | Peer | Região | Papel |
   | --- | --- | --- |
   | Ana | `us-east-1` (Virgínia) | sequenciadora: fica na região de dois dos três peers |
   | Bruno | `us-east-1` (Virgínia) | |
   | Carla | `us-west-2` (Oregon) | |

   O AWS Academy Learner Lab só permite criar instâncias em `us-east-1` e `us-west-2`. Por isso duas regiões, e não três. Com uma conta AWS comum, dá para pôr cada peer numa região diferente.

2. **Security group de cada instância.** A API não tem autenticação, então nunca libere as portas 6789 e 9200 para `0.0.0.0/0`:
   - UDP 6789: só dos IPs públicos das outras duas instâncias (`/32`);
   - TCP 9200 (API HTTP): só do IP do computador que roda o experimento e o painel;
   - TCP 22 (SSH): só do seu IP.

   Se duas instâncias da mesma região compartilham o security group, as regras valem para as duas.

3. **Python e código:** o projeto precisa de Python 3.10+. No Amazon Linux, se `python3 --version` mostrar uma versão anterior (a imagem usada no Oregon vinha com 3.9), instale o 3.11 e o git e clone o repositório:

   ```bash
   sudo dnf install -y git python3.11
   git clone https://github.com/luizaalves-f/messaging-app-part-3.git
   cd messaging-app-part-3
   ```

   Nesse caso, use `python3.11` no lugar de `python3` nos comandos abaixo.

4. **Configuração:** copie [`aws-config.example.json`](aws-config.example.json) para `aws-config.json` e preencha os três IPs públicos. Use **o mesmo arquivo** nas três instâncias e no computador local. O `rto` é de 0,5 s, e não 0,15 s, para dar folga ao tempo de ida e volta entre as duas costas dos EUA. O `aws-config.json` está no `.gitignore` para os IPs não irem para o repositório.

5. **Peers:** em cada instância, na raiz do repositório:

   ```bash
   python3 -m group_chat peer --config aws-config.json --id ana --bind 0.0.0.0   # bruno, carla
   ```

   O `--bind 0.0.0.0` é necessário porque o IP público da EC2 não pertence à interface da máquina (NAT). Isso não atrapalha o protocolo: o remetente é identificado pelo nome dentro do pacote, não pelo IP de origem.

   Para conferir os três peers do computador local: `curl http://<IP>:9200/health` deve responder com o mesmo `mode` e o mesmo `epoch` nos três.

6. **No computador local:**

   ```bash
   # Painel com as três réplicas, para inspeção e prints
   python -m group_chat dashboard --config aws-config.json

   # Experimento: 20 lotes de mensagens concorrentes
   python -m group_chat experiment-remote --config aws-config.json --trials 20
   ```

   Os resultados vão para `docs/experiments/remote/remote-<modo>.{csv,json,md}`.

7. **Comparar com FIFO:** pare os peers e, nas três instâncias e no computador local, troque o `mode` e o `epoch`:

   ```bash
   sed -i -E 's/"aws-total-1"/"aws-fifo-1"/; s/"mode": *"total"/"mode": "fifo"/' aws-config.json
   ```

   Reinicie os peers e o painel e rode o experimento de novo. O novo `epoch` começa as réplicas vazias.

8. **Ao terminar:** pare ou encerre as instâncias para não gastar crédito. Parar e religar uma instância muda o IP público, e aí o `aws-config.json` precisa ser atualizado nas quatro cópias.

## Arquivos novos / alterados na Parte 3

| Arquivo | Papel |
| --- | --- |
| `store.py` | Réplica SQLite (schema, persistência, digest) |
| `experiment.py` | Harness FIFO vs total com métricas |
| `node.py` | Integra apply → persist; expõe `database` no snapshot |
| `dashboard.py` | Compara digests de memória e BD; passa `--data-dir` |
| `__main__.py` | Subcomandos `experiment` e `experiment-remote`; `--data-dir` no peer |
| `docs/*.svg` | Arquitetura, sequência, implementação de um peer, topologia na AWS e gráfico de eficácia |
| `docs/experiments/` | CSV/JSON/Markdown dos trials |
| `tests/test_store.py` | Persistência e convergência das bases |
| `remote_experiment.py` | Experimento FIFO vs total contra peers remotos, via API HTTP |
| `tests/test_remote_experiment.py` | Modo remoto contra peers acessados por HTTP |
| `aws-config.example.json` | Modelo de configuração para os peers na AWS |
| `docs/experiments/remote/` | Resultados por lote do experimento na AWS |
| `docs/images/aws/` | Prints do painel na AWS, nos dois modos |

## Limites (herdados e explícitos)

- Sequenciador único, sem failover.
- Grupo fixo; sem consenso Paxos/Raft.
- Persistência local por peer; não há *catch-up* automático após crash no meio da sessão (nova sessão limpa o epoch).
- Laboratório educacional: sem autenticação, TLS ou controle de fluxo de produção.

Esses limites não invalidam a evidência: **quando o protocolo de ordem total completa a entrega, as réplicas de BD são indistinguíveis pelo digest.**
