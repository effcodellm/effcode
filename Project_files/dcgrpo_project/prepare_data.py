"""Build the training/eval data from APPS.

Output folder (default ./data):
    in_outs/<problem_id>.json   test cases for every kept problem
    refs/<problem_id>.json      up to 5 human reference solutions (eval only)
    train.jsonl                 {"prompt": [chat messages], "task_id": "<id>"}
    eval.jsonl                  same format, for evaluation
    eval_ids.json, train_ids.json
"""
import argparse, json, os, random

# Appended to every prompt so the answer is easy to extract later
INSTRUCTION = ("Write a correct and efficient Python solution. "
               "Put the final code in a single ```python code block and write nothing else.")


def load_rows(local_jsonl=None):
    # Option 1: read APPS from a local JSONL file (one JSON object per line)
    if local_jsonl:
        with open(local_jsonl) as f:
            return [json.loads(l) for l in f if l.strip()]
    from datasets import load_dataset
    # Try several loading methods, since APPS's loading script often breaks
    attempts = [
        dict(path="codeparrot/apps", split="test", revision="refs/convert/parquet"),
        dict(path="codeparrot/apps", split="test"),
        dict(path="codeparrot/apps", split="test", trust_remote_code=True),
    ]
    last = None
    for kw in attempts:
        try:
            ds = load_dataset(**kw)
            print("loaded APPS with", kw)
            return [dict(r) for r in ds]  # convert to a plain list of dicts
        except Exception as e:  # remember the error and try the next way
            last = e
            print("could not load with", kw, "->", repr(e)[:200])
    # All attempts failed: tell the user to download the data manually
    raise RuntimeError(f"Could not load APPS from Hugging Face. Last error: {last}. "
                       "Download the test split yourself and pass --local_jsonl.")


def _loads(x):
    # APPS stores some fields as JSON strings: parse them
    if isinstance(x, str):
        return json.loads(x) if x.strip() else None  # empty string -> None
    return x  # already parsed (or None)


def parse_row(row, max_tests=10, max_chars=20000):
    """Return a clean problem dict, or None if the row is unusable."""
    try:
        io = _loads(row.get("input_output"))  # test cases
        # Reject rows with no tests or mismatched inputs/outputs
        if not io or not io.get("inputs") or len(io["inputs"]) != len(io.get("outputs", [])):
            return None
        n = min(max_tests, len(io["inputs"]))  # cap the number of tests
        ins, outs = io["inputs"][:n], io["outputs"][:n]
        # Reject rows whose tests are too large (slow to run)
        if sum(len(json.dumps(i)) + len(json.dumps(o)) for i, o in zip(ins, outs)) > max_chars:
            return None
        spec = {"inputs": ins, "outputs": outs}
        if io.get("fn_name"):  # function-style problem (not stdin/stdout)
            spec["fn_name"] = io["fn_name"]
        sols = _loads(row.get("solutions")) or []  # human solutions, [] if none
        return {"id": str(row["problem_id"]), "question": row["question"],
                "starter": row.get("starter_code") or "", "difficulty": row.get("difficulty", ""),
                "spec": spec, "solutions": sols}
    except Exception:
        return None  # skip any malformed row


def build_messages(p):
    q = p["question"].strip()  # problem statement
    if p["spec"].get("fn_name"):
        # Function-style: tell the model which function to implement
        extra = f"\n\nImplement the function `{p['spec']['fn_name']}`."
        if p["starter"].strip():  # include starter code if available
            extra += f" Use this starter code:\n```python\n{p['starter'].strip()}\n```"
    else:
        # Stdin/stdout style
        extra = "\n\nRead the input from standard input and print the answer to standard output."
    # Single user message in chat format
    return [{"role": "user", "content": f"{q}{extra}\n\n{INSTRUCTION}"}]


def prompt_tokens(messages, tokenizer):
    if tokenizer is None:                    # no tokenizer: rough estimate (~4 chars per token)
        return len(messages[0]["content"]) // 4
    # Exact count using the model's chat template
    return len(tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=True))


def main():
    # Command-line options
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data")                 # output folder
    ap.add_argument("--n_train", type=int, default=400)      # number of training problems
    ap.add_argument("--n_eval", type=int, default=150)       # number of eval problems
    ap.add_argument("--max_tests", type=int, default=10)     # max test cases per problem
    ap.add_argument("--max_prompt_tokens", type=int, default=700)  # drop longer prompts
    ap.add_argument("--difficulties", default="introductory,interview")  # difficulty levels to keep
    ap.add_argument("--model", default="deepseek-ai/deepseek-coder-1.3b-instruct")  # tokenizer source
    ap.add_argument("--seed", type=int, default=42)          # shuffle seed (reproducible split)
    ap.add_argument("--local_jsonl", default=None)           # optional local APPS file
    args = ap.parse_args()

    # Load the tokenizer; fall back to a rough estimate if it fails
    tok = None
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(args.model)
    except Exception as e:
        print("WARNING: no tokenizer, using a rough length estimate:", e)

    diffs = set(args.difficulties.split(","))  # allowed difficulty levels
    rows = load_rows(args.local_jsonl)
    print("rows loaded:", len(rows))
    kept = []
    for r in rows:
        if r.get("difficulty") not in diffs:  # skip other difficulties
            continue
        p = parse_row(r, args.max_tests)
        if p is None:                          # skip unusable rows
            continue
        if prompt_tokens(build_messages(p), tok) > args.max_prompt_tokens:  # skip long prompts
            continue
        kept.append(p)
    print("kept after filters:", len(kept))

    random.Random(args.seed).shuffle(kept)    # shuffle reproducibly
    eval_p = kept[:args.n_eval]                # first slice -> eval
    train_p = kept[args.n_eval:args.n_eval + args.n_train]  # next slice -> train (no overlap)
    if len(train_p) < args.n_train or len(eval_p) < args.n_eval:
        print(f"WARNING: wanted {args.n_eval}+{args.n_train}, only got {len(eval_p)}+{len(train_p)}")

    # Create output folders
    os.makedirs(os.path.join(args.out, "in_outs"), exist_ok=True)
    os.makedirs(os.path.join(args.out, "refs"), exist_ok=True)
    # Test cases for every kept problem (train + eval)
    for p in eval_p + train_p:
        with open(os.path.join(args.out, "in_outs", p["id"] + ".json"), "w") as f:
            json.dump(p["spec"], f)
    # Up to 5 human reference solutions, eval problems only (used for eff@5)
    for p in eval_p:
        with open(os.path.join(args.out, "refs", p["id"] + ".json"), "w") as f:
            json.dump(p["solutions"][:5], f)
    # Training prompts, one JSON per line
    with open(os.path.join(args.out, "train.jsonl"), "w") as f:
        for p in train_p:
            f.write(json.dumps({"prompt": build_messages(p), "task_id": p["id"]}) + "\n")
    # Eval prompts, same format
    with open(os.path.join(args.out, "eval.jsonl"), "w") as f:
        for p in eval_p:
            f.write(json.dumps({"prompt": build_messages(p), "task_id": p["id"]}) + "\n")
    # Lists of problem IDs for each split
    json.dump([p["id"] for p in train_p], open(os.path.join(args.out, "train_ids.json"), "w"))
    json.dump([p["id"] for p in eval_p], open(os.path.join(args.out, "eval_ids.json"), "w"))
    print("wrote", len(train_p), "train and", len(eval_p), "eval problems to", args.out)


if __name__ == "__main__":
    main()