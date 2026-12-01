"""Smoke test with the REAL TRL trainer on CPU, using a toy model and a dummy reward that varies per sample.
Run:  python tests/integration_cpu.py <toy_model_dir> <toy_data_dir> <out_dir> <lam>"""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
from datasets import Dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import GRPOConfig
from dcgrpo_trainer import DCGRPOTrainer

model_dir, data_dir, out, lam = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
random.seed(0); torch.manual_seed(0)
tok = AutoTokenizer.from_pretrained(model_dir)
model = AutoModelForCausalLM.from_pretrained(model_dir, dtype=torch.float32)
ds = Dataset.from_list([json.loads(l) for l in open(os.path.join(data_dir, "train.jsonl"))])
def dummy_reward(prompts, completions, task_id, **kw):
    return [random.random() * 3 for _ in completions]
cfg = GRPOConfig(output_dir=out, report_to="none", use_cpu=True, per_device_train_batch_size=4, gradient_accumulation_steps=1,
                 num_generations=4, max_completion_length=24, temperature=0.8, num_iterations=2, beta=0.0,
                 loss_type="grpo", scale_rewards="group", learning_rate=1e-3, max_steps=4, logging_steps=1,
                 save_strategy="no", remove_unused_columns=False)
tr = DCGRPOTrainer(model=model, reward_funcs=[dummy_reward], args=cfg, train_dataset=ds, processing_class=tok,
                   peft_config=LoraConfig(r=4, lora_alpha=8, task_type="CAUSAL_LM", target_modules=["q_proj", "v_proj"]),
                   dc_lambda=lam)
tr.train()
rows = [h for h in tr.state.log_history if "dc/eps_high_mean" in h]
print("RESULT lam=%s" % lam, json.dumps({k: round(float(rows[-1][k]), 4) for k in
      ["dc/p_mean", "dc/eps_low_mean", "dc/eps_high_mean", "dc/eps_high_max", "grad_norm", "clip_ratio/high_mean", "clip_ratio/low_mean"] if k in rows[-1]}))
print("RESULT max eps_high over steps:", max(h["dc/eps_high_max"] for h in rows), "| min eps_low over steps:", min(h["dc/eps_low_max"] for h in rows))
