import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import reward

class TableII(unittest.TestCase):
    def test_paper_table_ii(self):
        # 10 tests; codes A..E. cost None == +inf (failed a test)
        comp = [1, 1, 1, 1, 0]
        corr = [1.0, 1.0, 1.0, 0.8, 0.0]
        cost = [8, 6, 4, None, None]
        got = reward.group_rewards(comp, corr, cost)
        want = [1.5, 2.25, 3.0, 1.3, 0.0]
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, places=6)

    def test_nobody_passes(self):
        got = reward.group_rewards([1, 1], [0.5, 0.2], [None, None])
        self.assertAlmostEqual(got[0], 0.5 + 0.5)
        self.assertAlmostEqual(got[1], 0.5 + 0.2)

    def test_equal_costs_no_divide_by_zero(self):
        got = reward.group_rewards([1, 1], [1.0, 1.0], [5, 5])
        self.assertEqual(got, [1.5, 1.5])

    def test_single_pass(self):
        got = reward.group_rewards([1, 1], [1.0, 0.5], [7, None])
        self.assertAlmostEqual(got[0], 1.5)   # alone => no efficiency credit, still ranked first
        self.assertAlmostEqual(got[1], 1.0)

    def test_extract_code(self):
        self.assertEqual(reward.extract_code("hi\n```python\nprint(1)\n```\nbye"), "print(1)")
        self.assertEqual(reward.extract_code("print(2)"), "print(2)")

D = tempfile.mkdtemp()
def spec(name, inputs, outputs, fn=None):
    p = os.path.join(D, name + ".json")
    with open(p, "w") as f:
        json.dump({"inputs": inputs, "outputs": outputs, **({"fn_name": fn} if fn else {})}, f)
    return p

class Worker(unittest.TestCase):
    def run_c(self, code, p, timer="cpu", t=2.0):
        return reward.run_candidate(code, p, timer=timer, per_test_timeout=t)

    def test_stdin_ok(self):
        p = spec("sum", ["1 2\n", "10 20\n"], ["3\n", "30\n"])
        r = self.run_c("a,b=map(int,input().split())\nprint(a+b)", p)
        self.assertEqual(r["results"], [True, True]); self.assertIsNotNone(r["cost"])

    def test_stdin_sys_stdin_and_exit(self):
        p = spec("sum2", ["1 2\n"], ["3\n"])
        r = self.run_c("import sys\na,b=map(int,sys.stdin.readline().split())\nprint(a+b)\nsys.exit(0)", p)
        self.assertEqual(r["results"], [True])
        r = self.run_c("import sys\nprint(sum(map(int,sys.stdin.buffer.read().split())))", p)
        self.assertEqual(r["results"], [True])

    def test_wrong_answer(self):
        p = spec("sum3", ["1 2\n"], ["3\n"])
        r = self.run_c("print(0)", p)
        self.assertEqual(r["results"], [False]); self.assertIsNone(r["cost"])

    def test_compile_error(self):
        p = spec("sum4", ["1\n"], ["1\n"])
        r = self.run_c("print(", p)
        self.assertEqual(r["results"], [-2])

    def test_infinite_loop_times_out(self):
        p = spec("loop", ["1\n"], ["1\n"])
        r = self.run_c("while True: pass", p, t=1.0)
        self.assertEqual(r["results"], [-1]); self.assertIsNone(r["cost"])

    def test_call_based(self):
        p = spec("fn", [[1, 2], [5, 5]], [3, 10], fn="add")
        r = self.run_c("def add(a,b):\n    return a+b", p)
        self.assertEqual(r["results"], [True, True])
        r = self.run_c("class Solution:\n    def add(self,a,b):\n        return a+b", p)
        self.assertEqual(r["results"], [True, True])

    def test_prelude_names_available(self):
        p = spec("pre", ["3\n"], ["1\n"])
        r = self.run_c("print(len(deque([1])))", p)   # deque not imported on purpose
        self.assertEqual(r["results"], [True])

    def test_destructive_call_blocked(self):
        f = os.path.join(D, "victim.txt")
        with open(f, "w") as fh:
            fh.write("x")
        p = spec("evil", ["1\n"], ["1\n"])
        r = self.run_c("import os\nos.remove(%r)\nprint(1)" % f, p)
        self.assertTrue(os.path.exists(f))
        self.assertNotEqual(r["results"], [True])

    def test_faster_code_costs_less(self):
        p = spec("speed", ["200000\n"] * 3, ["1\n"] * 3)
        slow = "n=int(input())\ns=0\nfor i in range(n):\n    s+=i*i%7\nprint(1)"
        fast = "n=int(input())\nprint(1)"
        a, b = self.run_c(slow, p), self.run_c(fast, p)
        self.assertEqual(a["results"], [True] * 3)
        self.assertLess(b["cost"], a["cost"])

    def test_group_scoring_end_to_end(self):
        p = spec("grp", ["200000\n"] * 2, ["1\n"] * 2)
        codes = ["n=int(input())\nprint(1)",
                 "n=int(input())\ns=0\nfor i in range(n):\n    s+=i%3\nprint(1)",
                 "print(2)", "print("]
        rewards, info = reward.score_candidates(codes, [p] * 4, group_size=4, timer="cpu", per_test_timeout=2.0, workers=2)
        self.assertAlmostEqual(rewards[0], 3.0, places=6)    # compiled, correct, fastest
        self.assertAlmostEqual(rewards[1], 1.5, places=6)    # correct but slowest passer: 0 efficiency
        self.assertAlmostEqual(rewards[2], 0.5)              # compiles, wrong
        self.assertEqual(rewards[3], 0.0)                    # does not compile

if __name__ == "__main__":
    unittest.main(verbosity=2)
