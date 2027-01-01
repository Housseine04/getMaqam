"""Writes getmaqam/crepe-tiny.onnx from the weights published with torchcrepe. Needed only to rebuild that file.

pip install torch torchcrepe==0.0.24 onnx onnxscript && python convert_crepe.py
"""

from pathlib import Path

import onnx
import torch
import torchcrepe
from torch.nn import functional


class Flat(torch.nn.Module):
    """CREPE with the sound along the last axis, where ONNX Runtime computes it twice as fast."""

    def __init__(self, crepe: torchcrepe.Crepe):
        super().__init__()
        self.crepe = crepe

    def forward(self, windows: torch.Tensor) -> torch.Tensor:
        x = windows[:, None, None, :]
        for layer in range(1, 7):
            conv, norm = getattr(self.crepe, f"conv{layer}"), getattr(self.crepe, f"conv{layer}_BN")
            x = functional.pad(x, (254, 254) if layer == 1 else (31, 32))
            x = functional.conv2d(x, conv.weight.transpose(2, 3), conv.bias, stride=(1, conv.stride[0]))
            x = functional.max_pool2d(norm(functional.relu(x)), (1, 2))
        return torch.sigmoid(self.crepe.classifier(x.permute(0, 3, 1, 2).flatten(1)))


torchcrepe.load.model("cpu", "tiny")
network = torchcrepe.infer.model.eval()
example = torch.randn(2, 1024)
assert torch.allclose(Flat(network)(example), network(example), atol=1e-6)

model = torch.onnx.export(
    Flat(network),
    (example,),
    input_names=["windows"],
    output_names=["certainty"],
    dynamic_shapes=({0: "batch"},),
    dynamo=True,
).model_proto

# The exporter records the paths of this computer
graph = model.graph
for part in (model, graph, *graph.node, *graph.input, *graph.output, *graph.value_info, *graph.initializer):
    del part.metadata_props[:]
    part.ClearField("doc_string")

onnx.checker.check_model(model, full_check=True)
onnx.save(model, Path(__file__).parent / "getmaqam/crepe-tiny.onnx")
