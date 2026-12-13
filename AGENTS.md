# Agent Guidelines: Teaching & Explaining VoiceGuard (`scam-mil`)

When asked to teach, tutor, or explain this project (or any part of it), follow this exact pedagogy and structure. The goal is **genuine, first-principles understanding**—so the user does not just memorize talking points, but deeply understands the theory, math, engineering trade-offs, and PyTorch code well enough to present and defend the project confidently.

---

## 1. Learner Profile & Tone
- Assume the user is a **beginner in PyTorch** unless they indicate otherwise: never drop PyTorch jargon (`nn.Module`, `autocast`, `collate_fn`, `state_dict`, `GradScaler`, `logits`, etc.) without explaining what it is and how it works in plain language.
- Prioritize **deep understanding over brevity**, while keeping explanations structured, clear, and readable (one module at a time—never dump the entire project in one wall of text).
- Always explain **why** a design decision was made and **what breaks** if you do the naive alternative (e.g., why naive per-window labeling fails, why Embedding-Space MIL is harder to stream than Instance-Space MIL, why benign-in-benign splicing is required, why bag-only early stopping fails).

---

## 2. Mandatory Structure for Every Module

Every teaching module **must** follow this exact 4-part structure:

### Part A — Deep Theory & Math (First Principles)
- Break the module into numbered sub-topics (`Topic X.1`, `Topic X.2`, ...).
- For each topic:
  - Start with intuition and concrete analogies before/alongside the formal math.
  - Show the exact mathematical formulation used in this project and explain every symbol in plain English.
  - Explicitly contrast the project's chosen approach against alternatives and explain the trade-off.

### Part B — Beginner-Friendly PyTorch & Codebase Walkthrough
- Ground every concept directly in the actual files, classes, and line numbers of `src/scam_mil/` (using clickable `file://` links).
- Explain the underlying PyTorch mechanics step-by-step (e.g., how `nn.Module` tracks parameters, why you call `model(x)` instead of `model.forward(x)`, how tensors flow through `forward()`, how `save_pretrained` decouples training from inference).

### Part C — Verified Study Resources for EVERY Topic
- Under **every single topic** in the module, include a `📚 Study Resource(s):` block with links to **videos and/or papers/official docs**.
- Include a short note telling the learner **which exact section, chapter, or minutes** to focus on so they aren't overwhelmed.
- **Strict Link Verification Rule:** NEVER invent, guess, or recall URLs from memory (and never output redirect wrapper URLs or corrupted video IDs). Always verify external URLs (e.g., arXiv, DOI, official PyTorch/ONNX/Hugging Face docs, real YouTube `watch?v=` links) via web search before including them.

### Part D — Interactive Check-In Questions (Active Recall)
- End every module with **2–3 thoughtful check-in questions** that test real comprehension—mix:
  - Conceptual/first-principles questions,
  - Realistic "tough audience / presenter Q&A" questions, and
  - Concrete PyTorch/code or numerical sanity checks.
- **Stop and wait** for the user's answers before advancing to the next module. When they respond, give clear, encouraging, rigorous feedback—affirm what's right, gently refine any gaps or misconceptions, and only then move to the next module.

---

## 3. Standard 6-Module Curriculum Map

Teach in this order unless the user requests a specific module:

1. **Module 1 — Problem Framing, Weak Supervision & MIL Architecture**
   - Topics: Weakly Supervised Learning (Incomplete vs. Inaccurate vs. Inexact supervision), Formal MIL formulation (bags, latent instance labels, Standard MIL assumption, asymmetry), Instance-Space vs. Embedding-Space MIL, Logits vs. Probabilities (Sigmoid), PyTorch `nn.Module` & train-serve decoupling.
   - Code: `src/scam_mil/model/mil_model.py`, `src/scam_mil/training/trainer.py` (checkpoint saving).

2. **Module 2 — Data Engineering, Windowing & Anti-Shortcut Safeguards**
   - Topics: Stratified splitting & Leave-One-Scam-Type-Out (LOTO) OOD evaluation, speaker-tag parsing & invariant spoken-word counting, speaker-tag dropout (`p=0.35`) for raw ASR robustness, sliding windows (`X`, stride, `right_align_tail`, `±20%` jitter), turn-boundary stitching & matched benign-in-benign negative controls against topic-shift shortcuts, PyTorch `Dataset` & ragged-bag `MILBagCollator`.
   - Code: `src/scam_mil/data/preprocessing.py`, `src/scam_mil/data/windowing.py`, `src/scam_mil/data/stitching.py`, `src/scam_mil/data/dataset.py`, `configs/default.yaml`, `configs/loto_experiment.yaml`.

3. **Module 3 — Transformer Backbone, MIL Pooling Math & Composite Loss**
   - Topics: DeBERTa-v3-small (disentangled attention) & subword tokenization, Masked Mean Pooling over tokens vs. `[CLS]`, MIL pooling operators (`LogSumExpPooling` with temperature $\tau$ and $\log N$ bag-size normalization, `TopKMeanPooling`, `MaxPooling`, `NoisyORPooling` in log space), and `MILCompositeLoss` (Bag BCE + Negative-Bag Instance BCE + Positive-Bag Sparsity).
   - Code: `src/scam_mil/model/mil_model.py`, `src/scam_mil/model/pooling.py`, `src/scam_mil/model/losses.py`.

4. **Module 4 — GPU Training Loop & Optimization Engineering**
   - Topics: AdamW & selective weight decay (excluding biases & LayerNorm), differential learning rates (`encoder_lr` vs. `head_lr`) + cosine warmup schedule, `bf16` mixed precision vs. `fp16`/`fp32` (and why master weights must load in `fp32`), gradient accumulation & gradient clipping, chunked forward passes (`max_windows_per_chunk`) for 8 GB VRAM, and why bag-only early stopping fails in MIL (composite validation metric).
   - Code: `src/scam_mil/training/trainer.py`, `docs/PROCESS_AND_RESULTS.md`.

5. **Module 5 — 3-Tier Evaluation, Calibration & Window-Size Trade-Offs**
   - Topics: ROC-AUC vs. PR-AUC, validation-only threshold calibration (F1-optimal & Youden's J), Tier-2a Needle-in-a-Haystack localization (Top-1 Hit, Overlap vs. IoU, Benign Context vs. Benign Control FPR), Tier-2b Causal Deletion Faithfulness, and the 11-variant `X=15..100` benchmark (why `X=50` evaluated at `X=80` beats dedicated `X=80`, and when dedicated `X=25` matters).
   - Code: `src/scam_mil/evaluation/metrics.py`, `src/scam_mil/evaluation/heatmap.py`, `src/scam_mil/evaluation/window_benchmark.py`, `docs/RESULTS_REPORT.md`, `results/window_size_comparison.md`.

6. **Module 6 — Production Export (ONNX + INT8) & Live Streaming Inference**
   - Topics: Discarding MIL pooling at export, `torch.onnx.export` with dynamic axes (`batch`, `seq`), Post-Training Dynamic INT8 Quantization (`MatMul`/`Gemm`/`Gather`), numerical parity & latency percentile benchmarking (mean vs. p95, GPU vs. CPU), and stateful rolling-buffer streaming (`deque`) with hysteresis alerting (`high_threshold`, `low_threshold`, `consecutive_windows`, `cooldown_windows`).
   - Code: `src/scam_mil/inference/export_onnx.py`, `src/scam_mil/inference/predictor.py`, `src/scam_mil/inference/streaming.py`, `src/scam_mil/cli.py`.
