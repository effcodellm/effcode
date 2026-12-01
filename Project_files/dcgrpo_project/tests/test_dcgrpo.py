import math, os, sys, types, unittest
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
import dcgrpo_trainer as D


class TableIII(unittest.TestCase):
    def test_paper_table_iii(self):
        p = torch.tensor([0.95, 0.15, 0.85, 0.08])
        a = torch.tensor([-1.5, -0.8, 2.0, 3.5])
        lo, hi = D.dynamic_clip_bounds(a, p, eps=0.2, lam=0.15, gamma=1.8)
        want_lo = [0.6882, 0.7966, 0.8043, 0.9253]
        want_hi = [1.0882, 1.1966, 1.2043, 1.3253]
        for i in range(4):
            self.assertAlmostEqual(1 - lo[i].item(), want_lo[i], places=3)
            self.assertAlmostEqual(1 + hi[i].item(), want_hi[i], places=3)

    def test_zero_advantage_and_lam_zero(self):
        p = torch.tensor([0.3, 0.7])
        lo, hi = D.dynamic_clip_bounds(torch.zeros(2), p)
        self.assertTrue(torch.allclose(lo, torch.full((2,), 0.2)) and torch.allclose(hi, torch.full((2,), 0.2)))
        lo, hi = D.dynamic_clip_bounds(torch.tensor([2.0, -2.0]), p, lam=0.0)
        self.assertTrue(torch.allclose(lo, torch.full((2,), 0.2)) and torch.allclose(hi, torch.full((2,), 0.2)))

    def test_directions(self):
        # good response (A>0): upper bound grows, lower shrinks. bad response (A<0): the opposite.
        lo, hi = D.dynamic_clip_bounds(torch.tensor([2.0]), torch.tensor([0.1]))
        self.assertGreater(hi.item(), 0.2); self.assertLess(lo.item(), 0.2)
        lo, hi = D.dynamic_clip_bounds(torch.tensor([-2.0]), torch.tensor([0.9]))
        self.assertGreater(lo.item(), 0.2); self.assertLess(hi.item(), 0.2)

    def test_sequence_probability(self):
        lp = torch.log(torch.tensor([[0.5, 0.5, 0.5, 0.9]]))
        mask = torch.tensor([[1.0, 1.0, 1.0, 0.0]])          # last token is padding
        self.assertAlmostEqual(D.sequence_probability(lp, mask, "sequence").item(), 0.125, places=5)
        self.assertAlmostEqual(D.sequence_probability(lp, mask, "mean").item(), 0.5, places=5)


class FakeBase:
    """Stands in for TRL's GRPOTrainer: same clamp-with-self.epsilon_* structure as TRL 1.15.0's loss."""
    def __init__(self):
        self.epsilon_low, self.epsilon_high = 0.2, 0.2
        self._metrics = {"train": defaultdict(list)}
        self.model = types.SimpleNamespace(training=True)
    def _compute_loss(self, model, inputs):
        ratio, adv = inputs["ratio"], inputs["advantages"].unsqueeze(1)
        c2 = torch.clamp(ratio, 1 - self.epsilon_low, 1 + self.epsilon_high)
        return (-torch.min(ratio * adv, c2 * adv)).mean()

class Fake(D.DCGRPOMixin, FakeBase):
    pass


def make_inputs(ratio_value, adv_value, T=40, logp=-0.5):
    ratio = torch.full((1, T), ratio_value, requires_grad=True)
    return {"ratio": ratio, "advantages": torch.tensor([adv_value]),
            "old_per_token_logps": torch.full((1, T), logp), "completion_mask": torch.ones(1, T)}


class MixinTests(unittest.TestCase):
    def test_lam_zero_equals_grpo(self):
        f = Fake(); f.dc_lambda = 0.0
        i = make_inputs(1.3, 2.0)
        self.assertAlmostEqual(f._compute_loss(None, i).item(), FakeBase._compute_loss(f, None, make_inputs(1.3, 2.0)).item())

    def test_good_response_can_move_further(self):
        # A=+2, long answer (p ~ 0): upper bound becomes ~0.2+0.15*sigmoid(2)=0.332, so ratio 1.3 is NOT clipped
        dc, plain = Fake(), Fake(); plain.dc_lambda = 0.0
        i1, i2 = make_inputs(1.3, 2.0), make_inputs(1.3, 2.0)
        l_dc, l_plain = dc._compute_loss(None, i1), plain._compute_loss(None, i2)
        l_dc.backward(); l_plain.backward()
        self.assertAlmostEqual(l_plain.item(), -2.4, places=5)    # clipped at 1.2
        self.assertAlmostEqual(l_dc.item(), -2.6, places=5)       # not clipped
        self.assertEqual(i2["ratio"].grad.abs().sum().item(), 0.0)  # GRPO: no gradient once clipped
        self.assertGreater(i1["ratio"].grad.abs().sum().item(), 0.0)  # DC-GRPO: still learning

    def test_attributes_restored(self):
        f = Fake(); f._compute_loss(None, make_inputs(1.0, 1.0))
        self.assertEqual((f.epsilon_low, f.epsilon_high), (0.2, 0.2))

    def test_restored_even_on_error(self):
        class Boom(D.DCGRPOMixin):
            epsilon_low = epsilon_high = 0.2
            _metrics = {"train": defaultdict(list)}
            model = types.SimpleNamespace(training=True)
            def _compute_loss(self, model, inputs):   # this is the mixin's; the 'super' below fails
                return super()._compute_loss(model, inputs)
        class Base:
            def _compute_loss(self, model, inputs):
                raise RuntimeError("boom")
        class T(D.DCGRPOMixin, Base):
            epsilon_low = epsilon_high = 0.2
            _metrics = {"train": defaultdict(list)}
            model = types.SimpleNamespace(training=True)
        t = T()
        with self.assertRaises(RuntimeError):
            t._compute_loss(None, make_inputs(1.0, 1.0))
        self.assertEqual((t.epsilon_low, t.epsilon_high), (0.2, 0.2))

    def test_no_old_logps_falls_back(self):
        f = Fake(); i = make_inputs(1.3, 2.0); del i["old_per_token_logps"]
        self.assertAlmostEqual(f._compute_loss(None, i).item(), -2.4, places=5)   # plain GRPO behaviour

    def test_metrics_logged(self):
        f = Fake(); f._compute_loss(None, make_inputs(1.0, 2.0))
        self.assertIn("dc/eps_high_mean", f._metrics["train"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
