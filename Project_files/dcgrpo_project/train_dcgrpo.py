"""Train DeepSeek-Coder-1.3B-instruct with LoRA using DC-GRPO (or plain GRPO with --lam 0).

Example:
  python train_dcgrpo.py --data data --out runs/dcgrpo --max_steps 200
Pilot (10 steps):
  python train_dcgrpo.py --data data --out runs/pilot --max_steps 10
"""
import argparse, json, os, time
import torch
from datasets import Dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer, TrainerCallback
from trl import GRPOConfig

from dcgrpo_trainer import DCGRPOTrainer
from reward import make_reward_func


class TimeLimit(TrainerCallback):
    """Stop cleanly (and save) after N hours, so a Kaggle session limit does not lose the run."""
    def __init__(self, hours):
        self.limit, self.t0 = hours * 3600, time.time()
    def on_step_end(self, args, state, control, **kw):
        if self.limit and time.time() - self.t0 > self.limit:
            print(f"Time limit reached at step {state.global_step}; saving and stopping.", flush=True)
            control.should_save = True
            control.should_training_stop = True
        return control


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="runs/dcgrpo")
    ap.add_argument("--model", default="deepseek-ai/deepseek-coder-1.3b-instruct")
    ap.add_argument("--max_steps", type=int, default=200)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--lam", type=float, default=0.15, help="DC-GRPO strength. 0 = plain GRPO.")
    ap.add_argument("--gamma", type=float, default=1.8)
    ap.add_argument("--prob_mode", default="sequence", choices=["sequence", "mean"])
    ap.add_argument("--num_generations", type=int, default=4)
    ap.add_argument("--batch", type=int, default=4, help="per-device batch (completions)")
    ap.add_argument("--accum", type=int, default=4)
    ap.add_argument("--max_completion_length", type=int, default=300)
    ap.add_argument("--num_iterations", type=int, default=2)
    ap.add_argument("--lora_r", type=int, default=16)
    ap.add_argument("--timer", default="auto")
    ap.add_argument("--per_test_timeout", type=float, default=3.0)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--max_hours", type=float, default=0)
    ap.add_argument("--save_steps", type=int, default=25)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--cpu", action="store_true", help="tiny CPU smoke test only")
    ap.add_argument("--resume", default=None, help="path of a checkpoint folder to resume from")
    args = ap.parse_args()

    assert (args.batch * args.accum) % args.num_generations == 0, "batch*accum must be a multiple of num_generations"

    tok = AutoTokenizer.from_pretrained(args.model)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32 if args.cpu else torch.float16)

    rows = [json.loads(l) for l in open(os.path.join(args.data, "train.jsonl"))]
    train_ds = Dataset.from_list(rows)

    lora = LoraConfig(r=args.lora_r, lora_alpha=2 * args.lora_r, lora_dropout=0.05, task_type="CAUSAL_LM",
                      target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])

    cfg = GRPOConfig(
        output_dir=args.out, seed=args.seed, report_to="none",
        fp16=not args.cpu, gradient_checkpointing=not args.cpu, use_cpu=args.cpu,
        per_device_train_batch_size=args.batch, gradient_accumulation_steps=args.accum,
        num_generations=args.num_generations, max_completion_length=args.max_completion_length,
        temperature=0.8, num_iterations=args.num_iterations, beta=0.0,
        loss_type="grpo", scale_rewards="group", epsilon=0.2,
        learning_rate=args.lr, max_steps=args.max_steps, use_vllm=False,
        logging_steps=1, save_steps=args.save_steps, save_total_limit=3,
        remove_unused_columns=False,   # keep the task_id column for the reward function
    )
    reward_fn = make_reward_func(os.path.join(args.data, "in_outs"), args.num_generations,
                                 args.timer, args.per_test_timeout, args.workers)
    trainer = DCGRPOTrainer(model=model, reward_funcs=[reward_fn], args=cfg, train_dataset=train_ds,
                            processing_class=tok, peft_config=lora,
                            dc_lambda=args.lam, dc_gamma=args.gamma, dc_prob_mode=args.prob_mode)
    if args.max_hours:
        trainer.add_callback(TimeLimit(args.max_hours))
    trainer.train(resume_from_checkpoint=args.resume)
    trainer.save_model(os.path.join(args.out, "final"))
    print("saved final adapter to", os.path.join(args.out, "final"))


if __name__ == "__main__":
    main()
