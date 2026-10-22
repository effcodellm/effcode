# E Cube

**Efficient · Exact · Executable**

E Cube is an AI-powered code-generation tool. It generates Python solutions using a locally loaded DeepSeek-Coder 1.3B-Instruct model with the trained DC-GRPO LoRA adapter. The evaluation engine uses OpenRouter to generate test cases and runs the generated code against them.

## Model

```text
DeepSeek-Coder-1.3B-Instruct
        +
DC-GRPO LoRA adapter
        ↓
generated Python code
```

The adapter is stored in `backend/models/dc_grpo/`. It contains the LoRA weights, not the full base model. The base model is loaded from Hugging Face when needed. Inference does not perform GRPO training.

## Setup

Python 3.11 is recommended. Install backend dependencies:

```bash
cd backend
python -m pip install -r requirements.txt
```

Create `backend/.env` using `.env.example` and set `OPENROUTER_API_KEY`. This key is used for evaluation test-case generation, not local code generation.

## Run the backend

```bash
cd backend
python -m uvicorn main:app --reload
```

Backend URL: `http://127.0.0.1:8000`

## Run the frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend uses Python-only generation and calls `POST /api/generate`. It includes code highlighting and displays compilation, correctness, efficiency, and overall evaluation fields.

## Evaluation status

The evaluation engine checks syntax, generates test cases through OpenRouter, executes the generated code with a timeout, and calculates correctness and a runtime-based efficiency proxy. Expected outputs are LLM-generated unless a trusted reference solution is supplied, so correctness scores are not guaranteed to be ground truth. The runtime proxy is **not** the research paper's `eff@k`; `pass@k` and `eff@k` have not yet been fully implemented according to the paper.

**Security:** generated code is executed locally; this runner is not a security sandbox. Do not expose it to untrusted public traffic without additional isolation. Never commit `.env` files or API keys.
