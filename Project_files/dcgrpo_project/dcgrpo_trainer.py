"""DC-GRPO: GRPO with dynamic clipping bounds (paper section III-B).

Per response i, with advantage A_i and sequence probability p_i:
    pi_i      = p_i        if A_i <= 0   else   1 - p_i
    delta_i   = sigmoid(|A_i|) * pi_i ** gamma
    eps_low   = eps + lam * delta_i * (-sign(A_i))
    eps_high  = eps + lam * delta_i * ( sign(A_i))
    clip the ratio to [1 - eps_low, 1 + eps_high]

How it plugs into TRL 1.15.0: TRL's loss reads self.epsilon_low / self.epsilon_high inside
torch.clamp(...). torch.clamp accepts tensor bounds, so before calling TRL's own _compute_loss we
set those two attributes to per-response (B,1) tensors. Nothing else in TRL's loss is touched.
With lam = 0 the bounds stay at eps and this is exactly ordinary GRPO.
"""
import torch

try:
    from trl import GRPOTrainer
except Exception:  # lets the math be tested on a machine without trl
    GRPOTrainer = object  # dummy base class so the file still imports


def dynamic_clip_bounds(advantages, probs, eps=0.2, lam=0.15, gamma=1.8):
    """advantages, probs: tensors of the same shape. Returns (eps_low, eps_high)."""
    # pi: p for bad attempts (A <= 0), 1 - p for good attempts (A > 0)
    pi = torch.where(advantages <= 0, probs, 1.0 - probs)
    # delta: extra freedom, bigger for larger |A| and larger pi
    delta = torch.sigmoid(advantages.abs()) * pi.clamp(min=0.0).pow(gamma)
    sgn = torch.sign(advantages)  # +1 good, -1 bad, 0 neutral
    # Good: lower bound shrinks, upper grows. Bad: the opposite.
    return eps + lam * delta * (-sgn), eps + lam * delta * sgn


def sequence_probability(per_token_logps, mask, mode="sequence"):
    """(B,T) log-probs -> (B,1) probability of each response.

    "sequence": exp(sum of token log-probs)   <- the paper's definition (tiny for long answers)
    "mean"    : exp(mean token log-prob)      <- optional variant, spread over (0,1)
    """
    # Sum log-probs over real tokens only (mask ignores padding)
    total = (per_token_logps * mask).sum(-1, keepdim=True)
    if mode == "mean":
        # Divide by length to get the average log-prob (avoid dividing by 0)
        total = total / mask.sum(-1, keepdim=True).clamp(min=1.0)
    return total.exp()  # convert log-prob back to a probability


class DCGRPOMixin:
    dc_lambda = 0.15            # strength of the dynamic clipping (0 = plain GRPO)
    dc_gamma = 1.8              # sharpness of the pi ** gamma term
    dc_prob_mode = "sequence"   # "sequence" or "mean"

    def _compute_loss(self, model, inputs):
        old = inputs.get("old_per_token_logps")  # log-probs from the old policy
        if old is None or self.dc_lambda == 0.0:
            # num_iterations == 1: new policy == old policy, ratio is exactly 1, nothing can be clipped.
            return super()._compute_loss(model, inputs)  # use TRL's normal loss

        base_low, base_high = self.epsilon_low, self.epsilon_high  # save the original bounds
        adv = inputs["advantages"]
        adv = adv.unsqueeze(1) if adv.dim() == 1 else adv  # make shape (B,1)
        mask = inputs["completion_mask"].to(old.dtype)     # 1 for real tokens, 0 for padding
        with torch.no_grad():  # bounds are constants, not part of the gradient
            p = sequence_probability(old.float(), mask.float(), self.dc_prob_mode)  # prob of each answer
            eps_low, eps_high = dynamic_clip_bounds(adv.float(), p, base_low, self.dc_lambda, self.dc_gamma)
        self._dc_log(adv, p, eps_low, eps_high)  # record stats for monitoring
        self.epsilon_low, self.epsilon_high = eps_low, eps_high  # swap in per-answer bounds
        try:
            return super()._compute_loss(model, inputs)  # TRL's loss now clips with our bounds
        finally:
            self.epsilon_low, self.epsilon_high = base_low, base_high  # always restore the originals

    def _dc_log(self, adv, p, eps_low, eps_high):
        try:
            mode = "train" if self.model.training else "eval"  # pick the right metrics bucket
            m = self._metrics[mode]
            m["dc/p_mean"].append(p.mean().item())                # average answer probability
            m["dc/eps_low_mean"].append(eps_low.mean().item())    # average lower bound
            m["dc/eps_high_mean"].append(eps_high.mean().item())  # average upper bound
            m["dc/eps_high_max"].append(eps_high.max().item())    # largest upper bound
            m["dc/eps_low_max"].append(eps_low.max().item())      # largest lower bound
        except Exception:
            pass  # logging must never break training


class DCGRPOTrainer(DCGRPOMixin, GRPOTrainer):
    """Use like GRPOTrainer. Extra attributes: dc_lambda (0 = plain GRPO), dc_gamma, dc_prob_mode."""

    def __init__(self, *args, dc_lambda=0.15, dc_gamma=1.8, dc_prob_mode="sequence", **kwargs):
        super().__init__(*args, **kwargs)  # normal GRPOTrainer setup
        # Store the DC settings (passed in from train_dcgrpo.py)
        self.dc_lambda, self.dc_gamma, self.dc_prob_mode = dc_lambda, dc_gamma, dc_prob_mode