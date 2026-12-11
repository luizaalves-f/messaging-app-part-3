"""Parte 3 — experimentos que medem consistência entre réplicas de base de dados.

Compara FIFO (só por remetente) com ordem total (sequenciador) sob concorrência,
atrasos e perda de pacotes. Cada peer grava em SQLite; a evidência é o digest
do estado persistido, não apenas a memória do processo.
"""

from __future__ import annotations

import csv
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import socket
import uuid

from .config import Config, Member
from .node import ChatNode


def _config(mode="total", loss=0.0, count=3):
    sockets = []
    ports = []
    try:
        for _ in range(count):
            pair = []
            for kind in (socket.SOCK_DGRAM, socket.SOCK_STREAM):
                sock = socket.socket(socket.AF_INET, kind)
                sock.bind(("127.0.0.1", 0))
                sockets.append(sock)
                pair.append(sock.getsockname()[1])
            ports.append(pair)
        return Config(uuid.uuid4().hex, mode, tuple(
            Member(name, name.title(), "127.0.0.1", *ports[i])
            for i, name in enumerate(("ana", "bruno", "carla")[:count])), loss, 0.05)
    finally:
        for sock in sockets:
            sock.close()


def _wait_for(predicate, timeout=20):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.015)
    raise TimeoutError("Condição do experimento não atingida antes do timeout")


@dataclass
class TrialResult:
    scenario: str
    mode: str
    trial: int
    consistent_memory: bool
    consistent_database: bool
    memory_db_aligned: bool
    causal_violations: int
    events: int
    elapsed_ms: float
    retransmitted: int
    digests_memory: list
    digests_database: list
    notes: str = ""


SCENARIOS = ("concurrent", "causal", "lossy_burst")


def _close_nodes(nodes):
    for node in nodes:
        node.close()


def _states(nodes):
    return [n.snapshot() for n in nodes]


def _consistency(states):
    mem = {s["digest"] for s in states}
    db = {s["database"]["digest"] for s in states}
    aligned = all(s["digest"] == s["database"]["digest"] for s in states)
    return {
        "consistent_memory": len(mem) == 1,
        "consistent_database": len(db) == 1,
        "memory_db_aligned": aligned,
        "digests_memory": sorted(mem),
        "digests_database": sorted(db),
        "causal_violations": sum(len(s["causal_violations"]) for s in states),
        "events": states[0]["events"] and len(states[0]["events"]) or 0,
        "retransmitted": sum(s["network"].get("retransmitted", 0) for s in states),
        "states": states,
    }


def _short_id(command_id):
    author, _, suffix = command_id.partition(":")
    return f"{author}:{suffix[:6]}"


def _message_cell(message):
    if message is None:
        return "—"
    text = "(apagada)" if message["deleted"] else message["text"].replace("|", "\\|")
    cell = f"{message['author']}: {text}"
    if message["edited"]:
        cell += " (editada)"
    if message["reply_to"]:
        cell += " ↳ resposta"
    if message["global_seq"] is not None:
        cell += f" · seq {message['global_seq']}"
    return cell


def _replicas_markdown(scenario, mode, states):
    """Tabela das réplicas lado a lado, lida do SQLite de cada peer (não da memória)."""
    databases = [s["database"] for s in states]
    identical = len({db["digest"] for db in databases}) == 1
    lines = [
        f"# Réplicas lado a lado — {scenario} / {mode}",
        "",
        "Conteúdo da tabela `messages` de cada arquivo SQLite ao fim do trial 1, na ordem",
        "em que cada réplica aplicou os comandos. Linhas marcadas com ≠ diferem entre réplicas.",
        "",
        "**Bases idênticas.**" if identical else "**Bases divergentes.**",
        "",
        "| Réplica | Digest SHA-256 (BD) | Mensagens | Violações causais |",
        "| --- | --- | ---: | ---: |",
    ]
    for state, db in zip(states, databases):
        lines.append(f"| {state['name']} | `{db['digest'][:16]}` | "
                     f"{db['counts']['messages']} | {db['counts']['causal_violations']} |")
    lines += ["", "| # | " + " | ".join(s["name"] for s in states) + " |",
              "| ---: | " + " | ".join("---" for _ in states) + " |"]
    for row in range(max(len(db["messages"]) for db in databases)):
        cells = [_message_cell(db["messages"][row] if row < len(db["messages"]) else None)
                 for db in databases]
        marker = "" if len(set(cells)) == 1 else " ≠"
        lines.append(f"| {row + 1}{marker} | " + " | ".join(cells) + " |")
    violations = [(s["name"], v) for s, db in zip(states, databases)
                  for v in db["causal_violations"]]
    if violations:
        lines += ["", "Violações causais registradas:", ""]
        lines += [f"- {name}: `{_short_id(v['message_id'])}` aplicada na posição "
                  f"{v['position']} antes de `{_short_id(v['missing'])}`, a que ela responde"
                  for name, v in violations]
    lines.append("")
    return "\n".join(lines)


def run_concurrent(mode, messages_per_peer=6, loss=0.0):
    """Vários autores enviam ao mesmo tempo; a ordem relativa pode divergir em FIFO."""
    cfg = _config(mode=mode, loss=loss)
    nodes = [ChatNode(cfg, m.id) for m in cfg.members]
    try:
        for node in nodes:
            node.transport.configure_network(
                delays={"ana": 40, "bruno": 80, "carla": 20})
        started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=len(nodes)) as pool:
            def burst(node):
                for i in range(messages_per_peer):
                    node.submit({"text": f"{node.peer_id}-{i}"})
            list(pool.map(burst, nodes))
        expected = messages_per_peer * len(nodes)
        _wait_for(lambda: all(len(n.snapshot()["events"]) == expected and n.snapshot()["idle"]
                              for n in nodes), timeout=20)
        elapsed = (time.perf_counter() - started) * 1000
        stats = _consistency(_states(nodes))
        stats["elapsed_ms"] = elapsed
        stats["notes"] = f"{expected} writes concorrentes"
        return stats
    finally:
        _close_nodes(nodes)


def run_causal(mode, loss=0.0):
    """Resposta pode cruzar a pergunta em FIFO; ordem total preserva o contexto."""
    cfg = _config(mode=mode, loss=loss)
    a, b, c = [ChatNode(cfg, m.id) for m in cfg.members]
    nodes = [a, b, c]
    try:
        a.transport.configure_network(delays={"carla": 350})
        started = time.perf_counter()
        question = a.submit({"text": "Podemos apagar o banco de testes?"})
        _wait_for(lambda: question["id"] in b.snapshot()["event_ids"], timeout=10)
        reply = b.submit({"text": "Sim, pode apagar.", "reply_to": question["id"]})
        _wait_for(lambda: all(len(n.snapshot()["events"]) == 2 and n.snapshot()["idle"]
                              for n in nodes), timeout=15)
        elapsed = (time.perf_counter() - started) * 1000
        stats = _consistency(_states(nodes))
        # Em FIFO, Carla costuma ver a resposta antes da pergunta.
        carla_order = c.snapshot()["event_ids"]
        note = f"ordem_carla={carla_order}"
        if mode == "fifo" and carla_order and carla_order[0] == reply["id"]:
            note += "; resposta_antes_da_pergunta"
        stats["elapsed_ms"] = elapsed
        stats["notes"] = note
        return stats
    finally:
        _close_nodes(nodes)


def run_lossy_burst(mode, messages_per_peer=5, loss=0.35):
    """Rajada sob perda alta de DATA/ACK — ordem total deve continuar convergindo."""
    cfg = _config(mode=mode, loss=loss)
    nodes = [ChatNode(cfg, m.id) for m in cfg.members]
    try:
        for node in nodes:
            node.transport.configure_network(
                delays={"ana": 25, "bruno": 55, "carla": 15})
        started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=len(nodes)) as pool:
            def burst(node):
                for i in range(messages_per_peer):
                    node.submit({"text": f"loss-{node.peer_id}-{i}"})
            list(pool.map(burst, nodes))
        expected = messages_per_peer * len(nodes)
        _wait_for(lambda: all(len(n.snapshot()["events"]) == expected and n.snapshot()["idle"]
                              for n in nodes), timeout=25)
        elapsed = (time.perf_counter() - started) * 1000
        stats = _consistency(_states(nodes))
        stats["elapsed_ms"] = elapsed
        stats["notes"] = f"loss={loss}; {expected} writes"
        return stats
    finally:
        _close_nodes(nodes)


RUNNERS = {
    "concurrent": lambda mode: run_concurrent(mode, loss=0.0),
    "causal": lambda mode: run_causal(mode, loss=0.0),
    "lossy_burst": lambda mode: run_lossy_burst(mode),
}


CRASH_VARIANTS = ("sequencer_crash_idle", "sequencer_crash_mid_order")
CRASH_WINDOW = 2.0  # segundos de observação após a queda do sequenciador
CRASH_MESSAGES_PER_PEER = 2  # comandos ordenados por peer antes da queda


@dataclass
class CrashTrialResult:
    variant: str
    trial: int
    events_per_replica: dict
    applied_after_crash: int
    pending_after_crash: int
    unanswered_retransmissions: int
    identical_survivors: bool
    prefix_consistent: bool
    notes: str = ""


def _is_prefix_consistent(sequences):
    """Cada réplica aplicou um prefixo da mesma sequência: atrasada, nunca em outra ordem."""
    longest = max(sequences, key=len)
    return all(seq == longest[:len(seq)] for seq in sequences)


def run_sequencer_crash(variant, messages_per_peer=CRASH_MESSAGES_PER_PEER):
    """Derruba o sequenciador e observa os sobreviventes (só existe em ordem total).

    idle: a queda ocorre entre comandos.
    mid_order: a queda ocorre durante o multicast de um ORDER, que chega a um
    sobrevivente e não ao outro.
    """
    cfg = _config(mode="total")
    nodes = [ChatNode(cfg, m.id) for m in cfg.members]
    sequencer = next(n for n in nodes if n.peer_id == cfg.sequencer)
    survivors = [n for n in nodes if n is not sequencer]
    closed = set()
    try:
        for node in nodes:
            for i in range(messages_per_peer):
                node.submit({"text": f"antes-{node.peer_id}-{i}"})
        initial = messages_per_peer * len(nodes)
        _wait_for(lambda: all(len(n.snapshot()["events"]) == initial and n.snapshot()["idle"]
                              for n in nodes), timeout=20)

        if variant == "sequencer_crash_mid_order":
            # O ORDER para o último sobrevivente sai atrasado; o sequenciador cai assim
            # que o primeiro sobrevivente aplica o comando, antes do envio atrasado.
            proposer, lagging = survivors
            sequencer.transport.configure_network(delays={lagging.peer_id: 300})
            proposer.submit({"text": f"durante-{proposer.peer_id}"})
            _wait_for(lambda: len(proposer.snapshot()["events"]) == initial + 1, timeout=10)

        sequencer_state = sequencer.snapshot()
        sequencer.close()
        closed.add(sequencer.peer_id)
        at_crash = {n.peer_id: n.snapshot() for n in survivors}

        for node in survivors:
            node.submit({"text": f"depois-{node.peer_id}"})
        time.sleep(CRASH_WINDOW)

        after = {n.peer_id: n.snapshot() for n in survivors}
        final = {sequencer.peer_id: sequencer_state, **after}
        sequences = [s["database"]["event_ids"] for s in final.values()]
        survivor_digests = {s["database"]["digest"] for s in after.values()}
        return {
            "events_per_replica": {peer: len(s["database"]["event_ids"])
                                   for peer, s in final.items()},
            "applied_after_crash": sum(len(after[p]["events"]) - len(at_crash[p]["events"])
                                       for p in after),
            "pending_after_crash": sum(len(s["pending"]) for s in after.values()),
            "unanswered_retransmissions": sum(
                after[p]["network"].get("retransmitted", 0)
                - at_crash[p]["network"].get("retransmitted", 0) for p in after),
            "identical_survivors": len(survivor_digests) == 1,
            "prefix_consistent": _is_prefix_consistent(sequences),
            "notes": f"sequenciador={cfg.sequencer}; janela={CRASH_WINDOW}s",
        }
    finally:
        _close_nodes(n for n in nodes if n.peer_id not in closed)


def run_experiments(output_dir, trials=5, modes=("fifo", "total")):
    output = Path(output_dir)
    replicas_dir = output / "replicas"
    replicas_dir.mkdir(parents=True, exist_ok=True)
    results = []
    print(f"Parte 3 · experimentos de consistência → {output}", flush=True)
    for scenario in SCENARIOS:
        for mode in modes:
            for trial in range(1, trials + 1):
                print(f"  [{scenario}/{mode}] trial {trial}/{trials}…", flush=True)
                stats = RUNNERS[scenario](mode)
                if trial == 1:
                    (replicas_dir / f"{scenario}-{mode}.md").write_text(
                        _replicas_markdown(scenario, mode, stats["states"]), encoding="utf-8")
                results.append(TrialResult(
                    scenario=scenario, mode=mode, trial=trial,
                    consistent_memory=stats["consistent_memory"],
                    consistent_database=stats["consistent_database"],
                    memory_db_aligned=stats["memory_db_aligned"],
                    causal_violations=stats["causal_violations"],
                    events=stats["events"],
                    elapsed_ms=round(stats["elapsed_ms"], 1),
                    retransmitted=stats["retransmitted"],
                    digests_memory=stats["digests_memory"],
                    digests_database=stats["digests_database"],
                    notes=stats["notes"],
                ))

    crash_results = []
    for variant in CRASH_VARIANTS:
        for trial in range(1, trials + 1):
            print(f"  [{variant}/total] trial {trial}/{trials}…", flush=True)
            crash_results.append(CrashTrialResult(
                variant=variant, trial=trial, **run_sequencer_crash(variant)))

    rows = [asdict(r) for r in results]
    (output / "results.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    with (output / "results.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=[
            "scenario", "mode", "trial", "consistent_memory", "consistent_database",
            "memory_db_aligned", "causal_violations", "events", "elapsed_ms",
            "retransmitted", "notes"])
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in writer.fieldnames})

    crash_rows = [asdict(r) for r in crash_results]
    (output / "sequencer_crash.json").write_text(
        json.dumps(crash_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    with (output / "sequencer_crash.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(crash_rows[0]))
        writer.writeheader()
        for row in crash_rows:
            writer.writerow({**row, "events_per_replica": " ".join(
                f"{peer}={count}" for peer, count in row["events_per_replica"].items())})

    summary = _summarize(results, crash_results)
    (output / "summary.md").write_text(summary, encoding="utf-8")
    return summary


def _summarize(results: list[TrialResult], crash_results: list[CrashTrialResult]) -> str:
    lines = [
        "# Resultados dos experimentos — Parte 3",
        "",
        "Cada trial usa 3 peers locais (Ana, Bruno, Carla), cada um com réplica SQLite.",
        "Consistência = mesmo digest SHA-256 do estado persistido em todas as réplicas,",
        "após ociosidade (sem ACKs pendentes nem buffer FIFO).",
        "",
        "| Cenário | Modo | Trials | BD consistente | Memória consistente | Violações causais (média) | Tempo médio (ms) | Retransmissões (média) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for scenario in SCENARIOS:
        for mode in ("fifo", "total"):
            subset = [r for r in results if r.scenario == scenario and r.mode == mode]
            if not subset:
                continue
            db_ok = sum(1 for r in subset if r.consistent_database)
            mem_ok = sum(1 for r in subset if r.consistent_memory)
            lines.append(
                f"| {scenario} | {mode} | {len(subset)} | "
                f"{db_ok}/{len(subset)} | {mem_ok}/{len(subset)} | "
                f"{statistics.mean(r.causal_violations for r in subset):.1f} | "
                f"{statistics.mean(r.elapsed_ms for r in subset):.0f} | "
                f"{statistics.mean(r.retransmitted for r in subset):.1f} |")
    lines.extend([
        "",
        "## Leitura",
        "",
        "- **concurrent / fifo:** as réplicas recebem o mesmo conjunto de comandos, mas",
        "  em ordens diferentes → digests divergem (inconsistência).",
        "- **concurrent / total:** o sequenciador impõe uma única sequência global →",
        "  digests idênticos na memória e no SQLite.",
        "- **causal / fifo:** a resposta pode ser aplicada antes da pergunta em alguma",
        "  réplica → violação causal registrada e estados finais diferentes.",
        "- **causal / total:** a pergunta recebe `global_seq` menor que a resposta;",
        "  todas as réplicas aplicam nessa ordem.",
        "- **lossy_burst / total:** mesmo com ~35% de perda de DATA/ACK, a retransmissão",
        "  + ordem total mantêm as bases idênticas após estabilizar.",
        "",
        "## Falha do sequenciador (ordem total)",
        "",
        f"O sequenciador cai depois que cada peer teve {CRASH_MESSAGES_PER_PEER} comandos",
        "ordenados; cada sobrevivente envia então um comando novo, observado por",
        f"{CRASH_WINDOW:.0f} s.",
        "Prefixo consistente = a sequência de cada réplica é um prefixo da mais longa.",
        "",
        "| Variante | Trials | Aplicados após a queda | Propostas pendentes (média) | Retransmissões sem resposta (média) | Sobreviventes idênticos | Prefixo consistente |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for variant in CRASH_VARIANTS:
        subset = [r for r in crash_results if r.variant == variant]
        if not subset:
            continue
        identical = sum(1 for r in subset if r.identical_survivors)
        prefix = sum(1 for r in subset if r.prefix_consistent)
        lines.append(
            f"| {variant} | {len(subset)} | "
            f"{sum(r.applied_after_crash for r in subset)} | "
            f"{statistics.mean(r.pending_after_crash for r in subset):.1f} | "
            f"{statistics.mean(r.unanswered_retransmissions for r in subset):.1f} | "
            f"{identical}/{len(subset)} | {prefix}/{len(subset)} |")
    lines.extend([
        "",
        "- **sequencer_crash_idle:** a queda ocorre entre comandos. Nenhuma proposta nova",
        "  é aplicada (perda de disponibilidade), e os sobreviventes seguem idênticos.",
        "- **sequencer_crash_mid_order:** a queda ocorre durante o multicast de um ORDER,",
        "  que chega a um sobrevivente e não ao outro. As bases deixam de ser idênticas,",
        "  mas a atrasada é um prefixo da outra: nenhuma réplica aplica ordem diferente.",
        "",
        "Arquivos gerados: `results.json`, `results.csv`, `summary.md`,",
        "`sequencer_crash.json`, `sequencer_crash.csv` e, em `replicas/`, o conteúdo das",
        "réplicas SQLite lado a lado no trial 1 de cada cenário e modo.",
        "",
    ])
    return "\n".join(lines)
