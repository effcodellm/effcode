"""pass@k and eff@k for a model (base, or base + LoRA adapter).

pass@k : a problem is solved if at least one of k samples passes every test.
eff@k  : a problem counts if at least one of k samples passes every test AND its measured cost is
         below the mean cost of the human reference solutions that also pass every test.
Both are (count / number of problems).

Usage:
  python evaluate.py --data data --out results_base.json
  python evaluate.py --data data --adapter runs/dcgrpo/checkpoint-200 --out results_dcgrpo.json
  python evaluate.py --compare results_base.json results_dcgrpo.json
"""
import argparse, json, os, random, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reward


def reference_cost(task_id, data_dir, timer, per_test_timeout):
    """Mean cost of human solutions that pass every test (None if none do)."""
    refs_file = os.path.join(data_dir, "refs", task_id + ".json")
    if not os.path.exists(refs_file):
        return None
    with open(refs_file) as f:
        sols = json.load(f)
    costs = []
    for s in sols:
        r = reward.run_candidate(s, os.path.join(data_dir, "in_outs", task_id + ".json"), timer, per_test_timeout)
        if r["results"] and all(x is True for x in r["results"]) and r["cost"] is not None:
            costs.append(r["cost"])
    return statistics.mean(costs) if costs else None


def judge_problem(samples, ref_cost):
    """samples: list of run_candidate dicts. Returns (solved, efficient)."""
    solved = efficient = False
    for r in samples:
        ok = bool(r["results"]) and all(x is True for x in r["results"])
        if ok:
            solved = True
            if ref_cost is not None and r["cost"] is not None and r["cost"] < ref_cost:
                efficient = True
    return solved, efficient


def summarize(per_problem, seed=0, n_boot=2000):
    n = len(per_problem)
    s = [p["solved"] for p in per_problem]
    e = [p["efficient"] for p in per_problem]
    rng = random.Random(seed)

    def ci(vals):
        stats = []
        for _ in range(n_boot):
            stats.append(sum(vals[rng.randrange(n)] for _ in range(n)) / n)
        stats.sort()
        return stats[int(0.025 * n_boot)], stats[int(0.975 * n_boot)]
    return {"n_problems": n, "pass_count": sum(s), "eff_count": sum(e),
            "pass_at_k": sum(s) / n, "eff_at_k": sum(e) / n,
            "pass_ci95": ci(s), "eff_ci95": ci(e)}


def compare(a_path, b_path):
    A, B = json.load(open(a_path)), json.load(open(b_path))
    pa = {p["task_id"]: p for p in A["per_problem"]}
    pb = {p["task_id"]: p for p in B["per_problem"]}
    ids = sorted(set(pa) & set(pb))
    print(f"{'':16}{'A: ' + os.path.basename(a_path):>28}{'B: ' + os.path.basename(b_path):>28}")
    for key, name in (("pass_count", "pass@k count"), ("eff_count", "eff@k count")):
        print(f"{name:16}{A['summary'][key]:>28}{B['summary'][key]:>28}")
    for key, name in (("solved", "pass"), ("efficient", "eff")):
        b_only = sum(1 for i in ids if pb[i][key] and not pa[i][key])
        a_only = sum(1 for i in ids if pa[i][key] and not pb[i][key])
        print(f"{name}: B better on {b_only} problems, A better on {a_only}, over {len(ids)} shared problems")
    print("timers used:", A.get("timer"), B.get("timer"), "(cost numbers are only comparable if equal)")


def generate(model, tok, messages_list, k, max_new_tokens, temperature, batch_size):
    import torch
    outs = []
    for i in range(0, len(messages_list), batch_size):
        chunk = messages_list[i:i + batch_size]
        texts = [tok.apply_chat_template(m, add_generation_prompt=True, tokenize=False) for m in chunk]
        enc = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        with torch.no_grad():
            gen = model.generate(**enc, do_sample=True, temperature=temperature, top_p=1.0,
                                 max_new_tokens=max_new_tokens, num_return_sequences=k,
                                 pad_token_id=tok.pad_token_id)
        gen = gen[:, enc["input_ids"].shape[1]:]
        dec = tok.batch_decode(gen, skip_special_tokens=True)
        for j in range(len(chunk)):
            outs.append(dec[j * k:(j + 1) * k])
        print(f"generated {len(outs)}/{len(messages_list)} problems", flush=True)
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", nargs=2)
    ap.add_argument("--data", default="data")
    ap.add_argument("--model", default="deepseek-ai/deepseek-coder-1.3b-instruct")
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--out", default="results.json")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--max_new_tokens", type=int, default=384)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--batch_size", type=int, default=4)
    ap.add_argument("--timer", default="auto")
    ap.add_argument("--per_test_timeout", type=float, default=4.0)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--limit", type=int, default=None, help="evaluate only the first N problems")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    if args.compare:
        return compare(*args.compare)

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(args.seed)
    tok = AutoTokenizer.from_pretrained(args.model)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float16 if dev == "cuda" else torch.float32).to(dev)
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    rows = [json.loads(l) for l in open(os.path.join(args.data, "eval.jsonl"))]
    if args.limit:
        rows = rows[:args.limit]
    gens = generate(model, tok, [r["prompt"] for r in rows], args.k, args.max_new_tokens,
                    args.temperature, args.batch_size)
    del model
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    from concurrent.futures import ThreadPoolExecutor
    def work(item):
        row, texts = item
        tid = row["task_id"]
        spec = os.path.join(args.data, "in_outs", tid + ".json")
        samples = [reward.run_candidate(reward.extract_code(t), spec, args.timer, args.per_test_timeout) for t in texts]
        ref = reference_cost(tid, args.data, args.timer, args.per_test_timeout)
        solved, eff = judge_problem(samples, ref)
        return {"task_id": tid, "solved": solved, "efficient": eff, "ref_cost": ref, "timer": samples[0]["timer"],
                "sample_costs": [s["cost"] for s in samples],
                "sample_pass": [bool(s["results"]) and all(x is True for x in s["results"]) for s in samples]}
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        per_problem = list(ex.map(work, zip(rows, gens)))
    result = {"summary": summarize(per_problem), "per_problem": per_problem,
              "args": vars(args), "timer": sorted({p["timer"] for p in per_problem})}
    json.dump(result, open(args.out, "w"), indent=1)
    print(json.dumps(result["summary"], indent=1))


if __name__ == "__main__":
    main()
