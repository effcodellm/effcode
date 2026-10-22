"""
E Cube — DC-GRPO model inference

Loads the trained DC-GRPO LoRA adapter on top of the exact base model
specified by the adapter checkpoint and exposes a small generation function
for the FastAPI layer.

Training is NOT run here. At inference time we simply use:
    DeepSeek-Coder-1.3B-Instruct + trained DC-GRPO LoRA adapter
"""

from functools import lru_cache
from pathlib import Path
import re

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE_MODEL = "deepseek-ai/deepseek-coder-1.3b-instruct"
ADAPTER_PATH = Path(__file__).resolve().parent / "models" / "dc_grpo"

MAX_NEW_TOKENS = 512


def _get_device() -> str:
    return "cuda" if torch.cuda.is_available() else "cpu"


@lru_cache(maxsize=1)
def _load_model():
    """Load the base model and attach the trained LoRA adapter once."""
    device = _get_device()
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)

    dtype = torch.float16 if device == "cuda" else torch.float32

    base_model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        dtype=dtype,
        trust_remote_code=True,
        device_map="auto" if device == "cuda" else None,
    )
    model = PeftModel.from_pretrained(base_model, str(ADAPTER_PATH))
    if device == "cpu":
        model = model.to(device)

    model.eval()
    return tokenizer, model


def generate_code(problem: str) -> str:
    """Generate a complete Python source-code solution using the trained adapter."""
    tokenizer, model = _load_model()

    prompt = (
        "### Instruction:\n"
        f"{problem}\n\n"
        "Read the input from standard input and print the answer to standard output.\n\n"
        "Write a correct and efficient Python solution. "
        "Put the final code in a single ```python code block and write nothing else.\n\n"
    )

    messages = [{"role": "user", "content": prompt}]

    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    )

    inputs = {key: value.to(model.device) for key, value in inputs.items()}

    with torch.inference_mode():
        outputs = model.generate(
            **inputs,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False,
            repetition_penalty=1.05,
            pad_token_id=tokenizer.pad_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )

    prompt_length = inputs["input_ids"].shape[-1]
    generated_tokens = outputs[0, prompt_length:]
    code = tokenizer.decode(generated_tokens, skip_special_tokens=True).strip()

    if not code:
        raise RuntimeError("The DC-GRPO model returned an empty response.")

    return _strip_code_fences(code)


def _strip_code_fences(text: str) -> str:
    text = text.strip()

    # Find a Python code block, even if explanation comes before it.
    match = re.search(
        r"```(?:python)?\s*\n(.*?)```",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )

    if match:
        return match.group(1).strip()

    return text
