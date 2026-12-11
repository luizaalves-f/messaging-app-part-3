# messaging-app
Aplicação de troca de mensagens para o trabalho final de Sistemas Distribuídos.

## Parte 1
a) Substituir sockets por RPC nas interações cliente-servidor e comparar em termos de vantagens e desvantagens.

[MPComm](MPComm/) foi clonado do repositório original do professor Fábio, disponível em:
https://github.com/professorfabio/MPComm/tree/main
e foi mantido intacto em `MPComm/` para comparação.

A partir da implementação do professor, foi implementada a letra a) da parte 1 do Trabalho Final, trocando a comunicação por sockets por RPC em [rpc_communication/](rpc_communication/).
A explicação das vantagens e desvantagens está documentada em [rpc_communication/COMPARACAO_RPC.md](rpc_communication/COMPARACAO_RPC.md).

b) Implementar tratamento para perda de mensagens e ordenação FIFO na comunicação multicast (mantendo o uso de sockets).

Implementada em [reliable_multicast/](reliable_multicast/), a partir do `MPComm/` original (sockets UDP/TCP, sem RPC). A lógica fica em [reliableMulticast.py](reliable_multicast/reliableMulticast.py), na classe `ReliableFifoMulticast`:

- **Perda de mensagens:** cada `DATA` enviado a um peer é guardado até chegar o `ACK` desse peer, e é reenviado a cada `RETRANSMIT_TIMEOUT` (0,2 s) enquanto não chegar. O receptor responde `ACK` a toda mensagem recebida, inclusive duplicadas (o `ACK` também pode se perder).
- **Ordem FIFO:** cada remetente numera suas mensagens (0, 1, 2, ...). O receptor guarda, por remetente, o próximo número esperado: mensagens adiantadas ficam num buffer até as anteriores chegarem, e duplicadas são descartadas. A entrega ao log só acontece em ordem.
- **Handshake e fim:** o `READY` virou `HS`/`HSACK` com retransmissão, e o aviso de fim virou uma mensagem `DATA` normal (com carga `None`), então também é confiável. O peer só termina quando recebeu o fim de todos e todas as suas mensagens foram confirmadas. Depois disso ele continua respondendo `ACK` por `LINGER_TIME` (2 s), para o caso de o último `ACK` ter se perdido.
- **Rodadas:** todo pacote leva o número da rodada, para que pacotes atrasados de uma execução anterior não contaminem a seguinte.
- **comparisonServer:** além da métrica original, verifica em cada log se as mensagens de cada remetente são exatamente `0..nMsgs-1` em ordem (sem perda, duplicação ou inversão) e passou a ler o log em loop, sem o limite de 32768 bytes do `recv`.
- **Simulação de perda:** `LOSS_RATE` em `constMP.py` descarta essa fração dos pacotes recebidos (por exemplo `0.3`), para demonstrar o mecanismo mesmo na mesma região da nuvem.

A métrica original de mensagens fora de ordem continua podendo ser maior que zero: FIFO só garante a ordem de cada remetente, não a mesma ordem entre todos os peers (isso exigiria ordenação total).

Para executar, use a mesma ordem da seção abaixo, com `GroupMngr.py`, `peerCommunicator.py` e `comparisonServer.py` de `reliable_multicast/`.

### Como executar
Requisitos: Python 3 e `pip install requests` nas instâncias dos peers.

1. Edite o `constMP.py` com o IP público da instância do servidor e o número de peers (`N`).
2. Siga a ordem descrita na seção "Como executar" de [COMPARACAO_RPC.md](rpc_communication/COMPARACAO_RPC.md).


## Parte 2 — Mesma Conversa

Chat de grupo replicado com **processos independentes e multicast confiável sobre UDP**.
Permite comparar FIFO por remetente com ordem total por sequenciador, responder,
editar e apagar mensagens e reproduzir conflitos de ordenação com atrasos e perda de pacotes.
O painel mostra as três conversas, métricas da rede e logs exportáveis.

**Por que a ordem é crítica:** cada participante mantém sua própria cópia da conversa e aplica
as mensagens na ordem em que chegam. Com apenas FIFO, como na parte 1, uma resposta pode
aparecer antes da pergunta e cada participante pode ver uma conversa diferente. Com ordem
total, todas as cópias aplicam as mensagens na mesma sequência e mostram a mesma conversa.

![Com FIFO, Carla recebe a resposta antes da pergunta e a sua conversa diverge das demais](group_chat/docs/conversa-fifo.png)

Requisito desta parte: **Python 3.10+**, sem dependências externas. Na raiz:

```bash
python3 -m group_chat
```

No Windows, use `python` no lugar de `python3`. Abra **http://127.0.0.1:8080**. Para encerrar o painel e os peers, use `Ctrl+C`.

Veja [a documentação da parte 2](group_chat/README.md) para os cenários de apresentação,
arquitetura, garantias, limites, testes e execução em máquinas distintas.
As implementações da parte 1 acima permanecem preservadas.

## Parte 3 — Ordenação total e consistência das réplicas de BD

Partindo da Parte 2, a coordenação por **ordenação total de mensagens** (algoritmo do
sequenciador, Cap. 5) passa a alimentar **réplicas SQLite** em cada peer. O objetivo é
verificar, com experimentos reproduzíveis, se essa ordenação garante a mesma base de dados
em Ana, Bruno e Carla.

![Arquitetura Parte 3: peers com SQLite e sequenciador](group_chat/docs/arquitetura-parte3.svg)

Dentro de cada peer, três threads levam o comando do `POST /command` até a réplica SQLite:

![Implementação de um peer: thread HTTP, thread UDP e thread de aplicação que aplica e persiste](group_chat/docs/implementacao-peer.svg)

```bash
# Demonstração (já persiste cada comando na réplica local)
python3 -m group_chat

# Experimentos FIFO vs ordem total (gera CSV/JSON/Markdown)
python3 -m group_chat experiment --trials 5

# Testes automatizados
python3 -m unittest discover -s group_chat/tests -v
```

No Windows, use `python` no lugar de `python3`.

### Garantia de consistência

**O que a ordem total garante.** O sequenciador (Ana) atribui a cada comando um número
global (`global_seq`), e cada peer só aplica os comandos nessa sequência, sem pular nenhum.
Assim, todas as réplicas aplicam as mesmas escritas na mesma ordem e, depois de processar o
mesmo prefixo da sequência, ficam com bases SQLite idênticas, com o mesmo digest SHA-256.
Nos termos do Cap. 7, o sistema oferece **consistência sequencial**. Somada à regra de só
responder a mensagens já aplicadas, ela também impede que uma resposta seja gravada antes da
pergunta.

**O que não garante:**

- **Não é linearizável.** As leituras são respondidas pela réplica local. Uma réplica
  atrasada pode mostrar um estado antigo, mas sempre um prefixo da sequência global, nunca
  uma ordem diferente.
- **Disponibilidade se o sequenciador cair.** O sistema para de aceitar comandos, mas não
  perde consistência: no experimento de falha, uma réplica ficou no máximo uma posição atrás
  da outra, sem nunca aplicar uma ordem diferente.
- **Recuperação automática.** Não há eleição de novo sequenciador nem *catch-up* de réplica
  atrasada.

Detalhes em [O que a ordem total garante](group_chat/PARTE3.md#o-que-a-ordem-total-garante-e-o-que-não-garante),
[Modelo de consistência atingido](group_chat/PARTE3.md#modelo-de-consistência-atingido-cap-7)
e [Falha do sequenciador](group_chat/PARTE3.md#falha-do-sequenciador).

**Evidência experimental.** Nos experimentos locais (5 trials por cenário), em **FIFO**
nenhum trial terminou com as bases iguais (**0/5**) nos três cenários; em **ordem total**,
todos terminaram (**5/5**), inclusive sob ~35% de perda de pacotes.

![Eficácia: FIFO 0% vs ordem total 100% de trials consistentes](group_chat/docs/consistencia-experimentos.svg)

O resultado se repetiu numa rede real, com os peers em instâncias EC2 de duas regiões AWS
(Ana e Bruno em `us-east-1`, Carla em `us-west-2`). Em 20 lotes de mensagens concorrentes, a
ordem total manteve a mesma ordem nas três réplicas em **20/20**, e as bases terminaram
idênticas. Em FIFO, nenhum lote ficou com a mesma ordem nas três (**0/20**), e as bases
terminaram diferentes.

| Ordem total: mesma conversa e mesma base (`bd 44662c78` nas três) | FIFO: mesmas operações, três bases diferentes |
| --- | --- |
| ![Painel na AWS em ordem total, com as três réplicas sincronizadas](group_chat/docs/images/aws/aws-total-visao-geral.png) | ![Painel na AWS em FIFO, com três digests diferentes](group_chat/docs/images/aws/aws-fifo-visao-geral.png) |

Detalhes, topologia e mais prints em
[Validação em regiões AWS diferentes](group_chat/PARTE3.md#validação-em-regiões-aws-diferentes).

Documentação completa (mecanismo, diagramas, garantias de consistência e tabelas dos
experimentos): **[group_chat/PARTE3.md](group_chat/PARTE3.md)**.
Resultados brutos em [group_chat/docs/experiments/](group_chat/docs/experiments/).
