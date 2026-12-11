import contextlib
import dataclasses
import io
import json
import tempfile
import threading
import unittest
from pathlib import Path

from group_chat.http_api import peer_server
from group_chat.node import ChatNode
from group_chat.remote_experiment import RemoteExperiment, run_remote_experiment
from group_chat.tests.helpers import config


class RemoteExperimentTests(unittest.TestCase):
    """O modo remoto fala com os peers só por HTTP, como faria com instâncias na nuvem."""

    def _start_peers(self, cfg, node_configs=None):
        nodes = []
        for member in cfg.members:
            node = ChatNode((node_configs or {}).get(member.id, cfg), member.id)
            self.addCleanup(node.close)
            server = peer_server(node)
            thread = threading.Thread(target=server.serve_forever,
                                      kwargs={"poll_interval": 0.05}, daemon=True)
            thread.start()
            # Cleanups rodam em ordem inversa: o servidor para antes de o peer fechar.
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            nodes.append(node)
        return nodes

    def _run(self, cfg, trials=3, messages=3):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with contextlib.redirect_stdout(io.StringIO()):
            run_remote_experiment(cfg, tmp.name, trials=trials, messages_per_peer=messages,
                                  pause=0.05)
        output = Path(tmp.name)
        for suffix in ("json", "csv", "md"):
            self.assertTrue((output / f"remote-{cfg.mode}.{suffix}").exists())
        return json.loads((output / f"remote-{cfg.mode}.json").read_text(encoding="utf-8"))

    def test_total_order_applies_every_batch_in_same_order(self):
        cfg = config("total")
        self._start_peers(cfg)
        result = self._run(cfg)
        self.assertEqual(result["mode"], "total")
        self.assertEqual(len(result["trials"]), 3)
        self.assertTrue(all(t["same_order"] for t in result["trials"]))
        for trial in result["trials"]:
            # 3 peers × 3 mensagens, na mesma sequência de autores em todas as réplicas.
            sequences = set(trial["authors_per_replica"].values())
            self.assertEqual(len(sequences), 1)
            self.assertEqual(len(sequences.pop().split()), 9)
        self.assertEqual(len(set(result["final_digests"]["database"].values())), 1)

    def test_fifo_batches_diverge_between_replicas(self):
        cfg = config("fifo")
        nodes = self._start_peers(cfg)
        # Atrasar só o envio aos outros garante que cada réplica aplique primeiro as
        # próprias mensagens: a intercalação do lote passa a diferir entre réplicas.
        for node in nodes:
            node.transport.configure_network(
                delays={m.id: 40 for m in cfg.members if m.id != node.peer_id})
        result = self._run(cfg)
        self.assertEqual(result["mode"], "fifo")
        self.assertFalse(any(t["same_order"] for t in result["trials"]))
        self.assertGreater(len(set(result["final_digests"]["database"].values())), 1)

    def test_rejects_peers_from_different_sessions(self):
        cfg = config("total")
        other = dataclasses.replace(cfg, epoch="outra-sessao")
        self._start_peers(cfg, node_configs={"carla": other})
        experiment = RemoteExperiment(cfg)
        self.addCleanup(experiment.close)
        with self.assertRaisesRegex(ValueError, "sessões diferentes"):
            experiment.check_session()


if __name__ == "__main__":
    unittest.main()
