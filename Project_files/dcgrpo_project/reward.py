"""Reward for efficient code generation (paper eq. 3 and 4):

    R = 0.5 * compile + 1.0 * correct + 1.5 * efficiency

compile    : 1 if the code compiles, else 0
correct    : fraction of test cases passed
efficiency : computed INSIDE each group of G samples for the same problem.
             cost = total work over all tests if every test passed, else +inf.
             +inf is replaced by the largest finite cost in the group, costs are min-max
             normalised, then flipped (1 - x) so the cheapest code scores 1.
"""
import json, math, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
W_COMPILE, W_CORRECT, W_EFF = 0.5, 1.0, 1.5


def extract_code(text):
    """Take the first ```python block; if there is none, use the whole text (as the original repo does)."""
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", text, re.DOTALL)
    return (m.group(1) if m else text).strip()


def compiles(code):
    try:
        compile(code, "<candidate>", "exec")
        return True
    except BaseException:
        return False


def group_rewards(compile_ok, correct, cost):
    """Pure function. Lists of equal length for ONE group of samples of the same problem.

    cost[i] is a number if sample i passed all tests, else None (meaning +inf)."""
    finite = [c for c in cost if c is not None and math.isfinite(c)]
    eff = [0.0] * len(cost)
    if finite:
        hi, lo = max(finite), min(finite)
        if hi > lo:
            for i, c in enumerate(cost):
                c = hi if (c is None or not math.isfinite(c)) else c   # +inf -> worst finite cost
                eff[i] = 1.0 - (c - lo) / (hi - lo)
        # hi == lo: nobody can be told apart, efficiency stays 0 for everyone
    # samples that did not pass everything can never get efficiency credit
    eff = [e if (cost[i] is not None) else 0.0 for i, e in enumerate(eff)]
    return [W_COMPILE * compile_ok[i] + W_CORRECT * correct[i] + W_EFF * eff[i] for i in range(len(cost))]


def run_candidate(code, in_out_file, timer="auto", per_test_timeout=4.0, python=None):
    """Run one candidate in a fresh process. Returns dict(results, cost, timer)."""
    with open(in_out_file) as fh:
        spec = json.load(fh)
    n = len(spec["inputs"])
    if not compiles(code):
        return {"results": [-2], "cost": None, "timer": timer}
    payload = {"code": code, "inputs": spec["inputs"], "outputs": spec["outputs"],
               "fn_name": spec.get("fn_name"), "per_test_timeout": per_test_timeout, "timer": timer}
    hard_limit = per_test_timeout * n * 4 + 15          # whole-candidate kill switch (up to 4 passes)
    try:
        p = subprocess.run([python or sys.executable, os.path.join(HERE, "worker.py")],
                           input=json.dumps(payload), capture_output=True, text=True,
                           timeout=hard_limit, cwd="/tmp")
        out = json.loads(p.stdout.strip().splitlines()[-1])
        return out
    except BaseException:
        return {"results": [-1] * n, "cost": None, "timer": timer}


def score_candidates(codes, in_out_files, group_size, timer="auto", per_test_timeout=4.0, workers=3):
    """codes/in_out_files are parallel lists; consecutive blocks of group_size share a problem."""
    with ThreadPoolExecutor(max_workers=workers) as ex:
        runs = list(ex.map(lambda a: run_candidate(a[0], a[1], timer, per_test_timeout),
                           zip(codes, in_out_files)))
    rewards, infos = [], []
    for g in range(0, len(codes), group_size):
        block = runs[g:g + group_size]
        comp = [0.0 if r["results"] == [-2] else 1.0 for r in block]   # run_candidate marks compile errors as [-2]
        corr = [(sum(1 for x in r["results"] if x is True) / max(1, len(r["results"]))) for r in block]
        cost = [r["cost"] for r in block]
        rewards += group_rewards(comp, corr, cost)
        infos += [{"compile": c, "correct": k, "cost": v} for c, k, v in zip(comp, corr, cost)]
    return rewards, infos


def make_reward_func(in_outs_dir, group_size, timer="auto", per_test_timeout=4.0, workers=3):
    """Build the function TRL calls: reward_func(prompts, completions, task_id=..., **kwargs)."""
    def efficiency_reward(prompts, completions, task_id, **kwargs):
        texts = [c if isinstance(c, str) else c[0]["content"] for c in completions]
        codes = [extract_code(t) for t in texts]
        files = [os.path.join(in_outs_dir, f"{t}.json") for t in task_id]
        rewards, _ = score_candidates(codes, files, group_size, timer, per_test_timeout, workers)
        return rewards
    efficiency_reward.__name__ = "efficiency_reward"
    return efficiency_reward
