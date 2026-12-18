"""Exercise Stage 2 placement with simulated CUDA runtimes, without a GPU."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from semgraph.stage2 import __main__ as cli
from semgraph.stage2 import device
from semgraph.stage2.teacher import llm


def runtime(free, name="GPU", capability=(8, 0)):
    cuda = SimpleNamespace(device_count=lambda: len(free),
                           mem_get_info=Mock(side_effect=lambda i: (free[i] * 2**30, 96 * 2**30)),
                           get_device_name=lambda i: name, get_device_capability=lambda i: capability,
                           set_device=Mock())
    return SimpleNamespace(cuda=cuda, __version__="2.8", version=SimpleNamespace(cuda="12.8"))


class Placement(unittest.TestCase):
    def test_no_model_filter(self):
        for name, arch in [("RTX 4090", (8, 9)), ("RTX 5090", (12, 0)), ("RTX PRO 6000", (12, 0)),
                           ("A100", (8, 0)), ("A800", (8, 0)), ("Other", (9, 0))]:
            torch = runtime([20], name, arch)
            with self.subTest(name=name), patch.dict(sys.modules, torch=torch, dgl=None), \
                    patch.object(device, "_probe") as probe:
                log = []
                self.assertEqual(device.resolve(log=log.append), "cuda:0")
                self.assertIn(name, log[0])
                probe.assert_called_once_with(torch, None, 0)

    def test_visible_indices_free_memory_and_ties(self):
        torch, dgl = runtime([4, 42, 42]), object()
        with patch.dict(os.environ, CUDA_VISIBLE_DEVICES="7,4,6"), patch.dict(sys.modules, torch=torch, dgl=dgl), \
                patch.object(device, "_probe") as probe:
            self.assertEqual(device.resolve(graph=True, log=Mock()), "cuda:1")
            probe.assert_called_once_with(torch, dgl, 1)
            self.assertEqual(os.environ["CUDA_VISIBLE_DEVICES"], "7,4,6")

    def test_failover_does_not_override_an_explicit_device(self):
        torch = runtime([10, 40, 24])
        with patch.dict(sys.modules, torch=torch), patch.object(device, "_probe") as probe:
            probe.side_effect = [RuntimeError("bad kernel"), None]
            log = []
            self.assertEqual(device.resolve(log=log.append), "cuda:2")
            self.assertEqual([c.args[2] for c in probe.call_args_list], [1, 2])
            self.assertIn("bad kernel", log[0])
            probe.reset_mock()
            probe.side_effect = RuntimeError("unsupported")
            with self.assertRaisesRegex(RuntimeError, "unsupported"):
                device.resolve("cuda:1")
            probe.assert_called_once_with(torch, None, 1)
            with self.assertRaisesRegex(ValueError, "outside"):
                device.resolve("cuda:3")

    def test_bad_memory_query_and_explicit_zero(self):
        torch = runtime([20, 1])
        torch.cuda.mem_get_info.side_effect = [RuntimeError("busy"), (4, 8), (5, 8)]
        with patch.dict(sys.modules, torch=torch), patch.object(device, "_probe"):
            self.assertEqual(device.resolve(log=Mock()), "cuda:1")
            self.assertEqual(device.resolve("cuda", log=Mock()), "cuda:0")

    def test_no_accidental_cpu_fallback(self):
        with patch.dict(sys.modules, torch=runtime([]), dgl=None):
            with self.assertRaisesRegex(RuntimeError, "No CUDA"):
                device.resolve()
            with self.assertRaisesRegex(ValueError, "Bad device"):
                device.resolve("cuda:-1")
        with patch.dict(sys.modules, torch=None, dgl=None):
            self.assertEqual(device.resolve("cpu", graph=True), "cpu")

    def test_missing_dgl_gives_actionable_error(self):
        with patch.dict(sys.modules, torch=runtime([12]), dgl=None):
            with self.assertRaisesRegex(RuntimeError, "STAGE2_TRAIN_PREFIX"):
                device.resolve(graph=True)

    def test_cli_only_probes_gpu_steps_and_passes_the_index(self):
        from semgraph.stage2 import extract, train
        from semgraph.stage2.teacher import cli as teacher
        with patch.object(device, "resolve", return_value="cuda:2") as select, \
                patch.object(extract, "extract_set"), patch.object(train, "run") as run, \
                patch.object(teacher, "run") as teach:
            cli.main(["extract", "--work", "w"])
            cli.main(["teacher", "prepare", "--work", "w"])
            select.assert_not_called()
            cli.main(["train", "--arms", "P0", "--work-line", "l", "--work-contract", "c", "--out", "o"])
            select.assert_called_once_with("auto", graph=True)
            self.assertEqual(run.call_args.args[9], "cuda:2")
            for step in ("generate", "ctx"):
                cli.main(["teacher", step, "--work", "c"])
                select.assert_called_with("auto", graph=False)
                self.assertEqual(teach.call_args.args[0].device, "cuda:2")

    def test_teacher_uses_one_gpu_or_explicit_cpu(self):
        cpp = SimpleNamespace(Llama=Mock(), llama_supports_gpu_offload=lambda: True, LLAMA_SPLIT_MODE_NONE=0)
        with patch.dict(sys.modules, llama_cpp=cpp):
            llm.LlamaBackend("model", device="cuda:2")
            kwargs = cpp.Llama.call_args.kwargs
            self.assertEqual((kwargs["main_gpu"], kwargs["split_mode"]), (2, 0))
            cpp.llama_supports_gpu_offload = lambda: False
            with self.assertRaisesRegex(RuntimeError, "CUDA build"):
                llm.LlamaBackend("model", device="cuda:2")
            llm.LlamaBackend("model", device="cpu")
            self.assertEqual(cpp.Llama.call_args.kwargs["n_gpu_layers"], 0)
            self.assertFalse(cpp.Llama.call_args.kwargs["offload_kqv"])
            self.assertEqual(llm.PARAMETERS["n_gpu_layers"], -1)
