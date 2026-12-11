"""Parte 3 — experimento FIFO × ordem total com peers remotos (por exemplo, na AWS).

Os peers já estão rodando, cada um na sua máquina, e são controlados só pela API HTTP
(`/command` e `/state`). Como o modo e o epoch são fixos durante a vida de um peer, as
rodadas não reiniciam as réplicas: cada rodada é um lote de mensagens enviadas ao mesmo
tempo pelos peers, e o experimento compara a ordem em que cada réplica aplicou aquele
lote. No fim da sessão compara os digests das bases inteiras.

Para comparar os dois modos, rode uma sessão com os peers em `fifo` e outra em `total`
(trocando `mode` e `epoch` na configuração e reiniciando os peers).
"""

from __future__ import annotations

import csv
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

from .http_api import request_json


@dataclass
class RemoteTrialResult:
    mode: str
    trial: int
    same_order: bool
    elapsed_ms: float
    retransmitted: int
    authors_per_replica: dict  # sequência de autores do lote, por réplica


class RemoteExperiment:
    def __init__(self, config, timeout=30.0, http_timeout=5.0, poll_interval=0.1):
        self.config = config
        self.urls = {m.id: f"http://{m.host}:{m.http_port}" for m in config.members}
        self.timeout = timeout
        self.http_timeout = http_timeout
        self.poll_interval = poll_interval
        self.pool = ThreadPoolExecutor(max_workers=len(self.urls))

    def close(self):
        self.pool.shutdown(wait=True)

    def states(self):
        """Lê o /state de todos os peers em paralelo."""
        futures = {peer: self.pool.submit(request_json, f"{url}/state",
                                          timeout=self.http_timeout)
                   for peer, url in self.urls.items()}
        return {peer: future.result() for peer, future in futures.items()}

    def check_session(self):
        """Confirma que todos os peers estão na mesma sessão e no mesmo modo."""
        states = self.states()
        modes = {s["mode"] for s in states.values()}
        epochs = {s["epoch"] for s in states.values()}
        if len(modes) != 1 or len(epochs) != 1:
            raise ValueError(f"Peers em sessões diferentes: modos={sorted(modes)}, "
                             f"epochs={sorted(epochs)}. Reinicie todos com a mesma configuração.")
        if not all(s["idle"] for s in states.values()):
            raise ValueError("Há mensagens em trânsito; espere os peers ficarem ociosos.")
        return modes.pop(), states

    def _burst(self, peer, trial, messages_per_peer):
        ids = []
        for i in range(messages_per_peer):
            response = request_json(
                f"{self.urls[peer]}/command",
                {"kind": "send", "text": f"lote-{trial}-{peer}-{i}", "reply_to": None},
                timeout=self.http_timeout)
            ids.append(response["id"])
        return ids

    def run_trial(self, mode, trial, messages_per_peer):
        before = self.states()
        started = time.perf_counter()
        bursts = [self.pool.submit(self._burst, peer, trial, messages_per_peer)
                  for peer in self.urls]
        trial_ids = {command_id for burst in bursts for command_id in burst.result()}

        deadline = time.monotonic() + self.timeout
        while True:
            states = self.states()
            if all(trial_ids <= set(s["event_ids"]) and s["idle"] for s in states.values()):
                break
            if time.monotonic() > deadline:
                raise TimeoutError(f"Lote {trial} não foi aplicado por todos os peers "
                                   f"em {self.timeout:.0f} s.")
            time.sleep(self.poll_interval)
        elapsed = (time.perf_counter() - started) * 1000

        orders = {peer: [i for i in s["event_ids"] if i in trial_ids]
                  for peer, s in states.items()}
        return RemoteTrialResult(
            mode=mode, trial=trial,
            same_order=len({tuple(order) for order in orders.values()}) == 1,
            elapsed_ms=round(elapsed, 1),
            retransmitted=sum(s["network"].get("retransmitted", 0)
                              - before[p]["network"].get("retransmitted", 0)
                              for p, s in states.items()),
            authors_per_replica={peer: " ".join(i.split(":", 1)[0] for i in order)
                                 for peer, order in orders.items()},
        )


def run_remote_experiment(config, output_dir, trials=20, messages_per_peer=6, pause=0.5):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    experiment = RemoteExperiment(config)
    try:
        mode, _ = experiment.check_session()
        print(f"Parte 3 · experimento remoto ({mode}) → {output}", flush=True)
        results = []
        for trial in range(1, trials + 1):
            print(f"  [{mode}] lote {trial}/{trials}…", flush=True)
            results.append(experiment.run_trial(mode, trial, messages_per_peer))
            time.sleep(pause)  # separa os lotes para que não se sobreponham
        final = experiment.states()
    finally:
        experiment.close()

    final_digests = {
        "database": {peer: s["database"]["digest"] for peer, s in final.items()},
        "memory": {peer: s["digest"] for peer, s in final.items()},
    }
    rows = [asdict(r) for r in results]
    (output / f"remote-{mode}.json").write_text(json.dumps(
        {"mode": mode, "epoch": next(iter(final.values()))["epoch"],
         "members": [{"id": m.id, "name": m.name} for m in config.members],
         "messages_per_peer": messages_per_peer, "trials": rows,
         "final_digests": final_digests}, ensure_ascii=False, indent=2), encoding="utf-8")
    with (output / f"remote-{mode}.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "authors_per_replica": " | ".join(
                f"{peer}: {authors}" for peer, authors in row["authors_per_replica"].items())})

    summary = _summarize(mode, results, final_digests, messages_per_peer, len(config.members))
    (output / f"remote-{mode}.md").write_text(summary, encoding="utf-8")
    return summary


def _summarize(mode, results, final_digests, messages_per_peer, peers):
    same = sum(1 for r in results if r.same_order)
    database_identical = len(set(final_digests["database"].values())) == 1
    lines = [
        f"# Experimento remoto — modo {mode}",
        "",
        f"{len(results)} lotes de {messages_per_peer * peers} mensagens "
        f"({messages_per_peer} por peer, enviadas ao mesmo tempo), sem atrasos artificiais.",
        "",
        "| Modo | Lotes | Lotes na mesma ordem em todas as réplicas | Tempo médio por lote (ms) "
        "| Retransmissões (média) | Bases idênticas ao fim |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
        f"| {mode} | {len(results)} | {same}/{len(results)} | "
        f"{statistics.mean(r.elapsed_ms for r in results):.0f} | "
        f"{statistics.mean(r.retransmitted for r in results):.1f} | "
        f"{'sim' if database_identical else 'não'} |",
        "",
        "Digests finais das bases SQLite:",
        "",
    ]
    lines += [f"- {peer}: `{digest[:16]}`" for peer, digest in final_digests["database"].items()]
    lines += ["", "O tempo por lote inclui a latência HTTP entre quem roda o experimento e os peers.", ""]
    return "\n".join(lines)
