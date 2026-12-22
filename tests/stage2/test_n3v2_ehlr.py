"""Check pairwise AP changes against the scorer, including ties."""
from types import SimpleNamespace

import numpy as np
import pytest

from semgraph.stage2 import metrics
from semgraph.stage2.n3v2 import ehlr


def _recompute(scores, labels, i, j):
    swapped = scores.copy()
    swapped[i], swapped[j] = scores[j], scores[i]
    return abs(metrics.average_precision(labels, swapped) - metrics.average_precision(labels, scores))


@pytest.mark.parametrize("tied", [True, False])
def test_all_swaps_match_scorer(tied):
    rng = np.random.default_rng(13)
    for n in range(2, 14):
        scores = rng.integers(0, 4, n) if tied else rng.normal(size=n)
        labels = rng.integers(0, 2, n)
        labels[:2] = [1, 0]
        ii, jj, w = ehlr.delta_ap(scores, labels)
        assert len(set(zip(ii, jj))) == len(w) == labels.sum() * (n - labels.sum())
        assert np.all(labels[ii] == 1) and np.all(labels[jj] == 0)
        expected = [_recompute(scores, labels, i, j) for i, j in zip(ii, jj)]
        np.testing.assert_allclose(w, expected, atol=1e-12)


def test_tied_swaps_have_zero_weight():
    ii, jj, w = ehlr.delta_ap(np.array([1., 1., 0., 0.]), np.array([1, 0, 0, 1]))
    assert dict(zip(zip(ii, jj), w)) == {(0, 1): 0, (0, 2): 0, (3, 1): .5, (3, 2): 0}
    assert ehlr.delta_ap(np.zeros(2), np.array([1, 0]))[2].tolist() == [0.]
    assert not len(ehlr.delta_ap(np.zeros(2), np.ones(2))[2])


def test_batched_loss_and_gradient_match_per_file_reference():
    torch = pytest.importorskip("torch")
    labels = np.array([1, 0, 0, 1, 1, 0, 0, 1])
    scores = torch.tensor([1., 1., 0., 0., -1., 3., 2., 2.], requires_grad=True)
    store = SimpleNamespace(file_index={"a": 0, "b": 1, "c": 2}, node_file=np.repeat([0, 1, 2], [4, 2, 2]),
                            task_node=np.ones(len(scores), bool), label=labels)

    def outputs(model, chunk):
        pos = torch.tensor([0, 4, 1, 5, 2, 3] if "a" in chunk else [6, 7])
        return pos, scores[pos], None, None

    session = SimpleNamespace(data=store, batch_outputs=outputs)
    loss, value = ehlr.heldout_loss(session, torch.nn.Identity(), ["a", "b", "c"], "line", batch=2)
    # File c is entirely tied. Files a and b each have one nonzero-weight pair.
    expected = torch.nn.functional.softplus(scores[[1, 5]] - scores[[3, 4]]).mean()
    assert value == pytest.approx(expected.item())
    torch.testing.assert_close(torch.autograd.grad(loss, scores)[0], torch.autograd.grad(expected, scores)[0])
