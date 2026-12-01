import json, os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import prepare_data, evaluate, reward


def fake_rows(n):
    rows = []
    for i in range(n):
        fn = (i % 3 == 0)
        io = {"inputs": [[1, 2], [3, 4]] if fn else ["1 2\n", "3 4\n"], "outputs": [3, 7] if fn else ["3\n", "7\n"]}
        if fn:
            io["fn_name"] = "add"
        rows.append({"problem_id": 1000 + i, "question": f"Add two numbers (problem {i}).",
                     "starter_code": "class Solution:\n    def add(self, a, b):\n        pass" if fn else "",
                     "difficulty": ["introductory", "interview", "competition"][i % 3 if i % 3 != 0 else 0] if False else
                                   ("introductory" if i % 4 == 0 else "interview" if i % 4 == 1 else "competition" if i % 4 == 2 else "interview"),
                     "input_output": json.dumps(io),
                     "solutions": json.dumps(["def add(a,b):\n    return a+b"] if fn else ["a,b=map(int,input().split())\nprint(a+b)"])})
    rows.append({"problem_id": 9999, "question": "bad", "difficulty": "interview", "input_output": "", "solutions": "[]"})
    return rows


class DataTests(unittest.TestCase):
    def test_parse_and_prompt(self):
        r = fake_rows(1)[0]
        p = prepare_data.parse_row(r)
        self.assertEqual(p["spec"]["fn_name"], "add")
        msg = prepare_data.build_messages(p)
        self.assertIn("Implement the function `add`", msg[0]["content"])
        self.assertIsNone(prepare_data.parse_row(fake_rows(1)[-1]))

    def test_cli_end_to_end(self):
        d = tempfile.mkdtemp()
        src = os.path.join(d, "apps.jsonl")
        with open(src, "w") as f:
            for r in fake_rows(40):
                f.write(json.dumps(r) + "\n")
        out = os.path.join(d, "data")
        env = dict(os.environ, HF_HUB_OFFLINE="1")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "prepare_data.py"), "--out", out, "--n_train", "10",
                            "--n_eval", "5", "--local_jsonl", src], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        train = [json.loads(l) for l in open(os.path.join(out, "train.jsonl"))]
        ev = [json.loads(l) for l in open(os.path.join(out, "eval.jsonl"))]
        self.assertEqual((len(train), len(ev)), (10, 5))
        self.assertFalse({t["task_id"] for t in train} & {t["task_id"] for t in ev})   # no overlap
        for t in train + ev:
            self.assertTrue(os.path.exists(os.path.join(out, "in_outs", t["task_id"] + ".json")))
        for t in ev:
            self.assertTrue(os.path.exists(os.path.join(out, "refs", t["task_id"] + ".json")))
        # the generated files really work with the scorer
        t = ev[0]
        ref = json.load(open(os.path.join(out, "refs", t["task_id"] + ".json")))[0]
        res = reward.run_candidate(ref, os.path.join(out, "in_outs", t["task_id"] + ".json"), "cpu", 2.0)
        self.assertEqual(res["results"], [True, True])
        # difficulty filter: no competition problems
        ids = {t["task_id"] for t in train + ev}
        comp = {str(1000 + i) for i in range(40) if i % 4 == 2}
        self.assertFalse(ids & comp)


class EvalTests(unittest.TestCase):
    def test_judge(self):
        ok_fast = {"results": [True], "cost": 5.0}
        ok_slow = {"results": [True], "cost": 50.0}
        bad = {"results": [False], "cost": None}
        self.assertEqual(evaluate.judge_problem([bad, ok_slow], 10.0), (True, False))
        self.assertEqual(evaluate.judge_problem([bad, ok_slow, ok_fast], 10.0), (True, True))
        self.assertEqual(evaluate.judge_problem([bad], 10.0), (False, False))
        self.assertEqual(evaluate.judge_problem([ok_fast], None), (True, False))   # no reference => cannot count as efficient

    def test_summary(self):
        pp = [{"solved": True, "efficient": False}] * 3 + [{"solved": False, "efficient": False}]
        s = evaluate.summarize(pp)
        self.assertEqual((s["pass_count"], s["eff_count"], s["n_problems"]), (3, 0, 4))
        self.assertAlmostEqual(s["pass_at_k"], 0.75)

if __name__ == "__main__":
    unittest.main(verbosity=2)
