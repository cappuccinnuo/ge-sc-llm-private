"""Load only the pinned graph and layer definitions. Never run upstream CLIs."""
import hashlib
import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

REVISION = "262149f5e1ada1694338424fcd3a2242388efb38"
PINS = Path(__file__).with_name("upstream.sha256")


def verify(root):
    for row in PINS.read_text().splitlines():
        expected, name = row.split()
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"MVD-HG upstream mismatch at {name}")


def _module(root, name, imports):
    path = root / (name + ".py")
    spec = importlib.util.spec_from_file_location("_mvd_" + path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {**imports, spec.name: mod}):
        spec.loader.exec_module(mod)
    return mod


def graph_api(root):
    verify(root)
    node = _module(root, "bean/Node", {})
    utils = SimpleNamespace(success=lambda *args: None, CustomError=TimeoutError)
    imports = {"config": SimpleNamespace(create_data_flow_max_time=40), "utils": utils,
               "bean": ModuleType("bean"), "bean.Node": node}
    functions = {}
    for name in ("append_method_message_by_dict", "append_control_flow_information",
                 "append_data_flow_information"):
        functions[name] = getattr(_module(root, name, imports), name)
    return SimpleNamespace(Node=node.Node, tokens=_module(root, "built_vector_dataset", imports),
                           **functions)


def layers(root, task, device):
    """Use the upstream constructor. SparseTensor is only an unused type hint."""
    import torch_geometric.nn  # load before installing the temporary type annotation
    verify(root)
    name = task + "_classification"
    imports = {"config": SimpleNamespace(dropout_pro=0.1, device=device, coefficient=[0., 1., 0.])}
    if "torch_sparse" not in sys.modules:
        imports["torch_sparse"] = SimpleNamespace(SparseTensor=object)
    mod = _module(root, f"{name}/{name}_model", imports)
    sys.modules[mod.__name__] = mod  # PyG inspects the class module during construction.
    return getattr(mod, name + "_model")().to(device)
