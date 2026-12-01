# AI Engineer's Learning Guide: `scam-mil` End-to-End

> **Personal Study Guide (Git-Ignored)** — This file is listed in `.gitignore` so it stays local to your machine.

This guide walks through how `scam-mil` works from raw dataset to quantized real-time streaming inference, following the exact architecture in this repository. For each step, you get:
1. **Where it lives in the codebase**
2. **How it works here**
3. **Topics to learn like a real AI engineer** (concepts, math, and production trade-offs)
4. **Hands-on verification** you can run locally

---

## Step 0: Problem Framing & Weak Supervision (Multiple Instance Learning)

### The Core Problem
We want to detect **which 50-word window** in a live phone call is a scam, **without** having word-level or window-level labels. The dataset (`BothBosu/scam-dialogue`) only gives **conversation-level labels** (`1 = scam`, `0 = not scam`).

### Topics to Learn
- **Weakly Supervised Learning**: Training fine-grained detectors from coarse labels.
- **Multiple Instance Learning (MIL)**:
  - **Bag** = one full conversation.
  - **Instances** = overlapping sliding windows inside that conversation.
  - **Standard MIL assumption**: A bag is negative (`Y = 0`) if *all* instances are negative; a bag is positive (`Y = 1`) if *at least one* instance is positive.
- **Instance-Space MIL vs. Embedding-Space MIL**: Why scoring each window into a logit *before* pooling (`WindowScamClassifier` -> `MILPooling`) lets us **discard the pooling layer at inference time** and run the window classifier standalone on live streams.

---

## Step 1: Data Splitting, Leakage Prevention & Generalization

### Where It Lives
- `src/scam_mil/data/dataset.py`
- `configs/default.yaml` (`data.val_ratio`, `data.stratify_by`, `data.holdout_scam_type`)
- `configs/loto_experiment.yaml`

### How It Works Here
- Conversations are split into train / validation / test sets stratified by scam `type` so every scam category is proportionally represented.
- **LOTO (Leave-One-Scam-Type-Out)** mode holds out an entire scam category during training and evaluates on it at test time to measure zero-shot generalization to unseen scam scripts.

### Topics to Learn
- **Data Leakage & Stratification**: Why random splits fail on grouped/multi-type data and how stratified splitting stabilizes validation metrics.
- **Out-of-Distribution (OOD) Evaluation**: Designing Leave-One-Group-Out / LOTO experiments to test whether a model learned *scam intent* vs. memorizing specific scenario keywords.

### Hands-On
```bash
uv run scam-mil sweep --config configs/default.yaml --mode loto
```

---

## Step 2: Text Preprocessing & Anti-Shortcut Augmentation

### Where It Lives
- `src/scam_mil/data/preprocessing.py` (`parse_turns`, `format_turns`, `render_window_text`, `SpeakerMode`)
- `src/scam_mil/data/stitching.py` (`select_needle_turns`, `_splice_at_turn_boundary`)

### How It Works Here
1. **Turn Parsing**: Parses `caller:` / `receiver:` prefixes into structured `Turn` and `SpokenWord` objects so word counts are invariant to speaker tags.
2. **Speaker-Tag Dropout (`speaker_tag_dropout: 0.35`)**: Randomly drops `caller:`/`receiver:` tags during training so the model still works on un-diarized ASR transcripts.
3. **Turn-Boundary Stitching (`stitch_train_prob: 0.25`, `stitch_benign_control_prob: 0.25`)**: Splices a scam segment ("needle") inside a benign conversation ("haystack"). Crucially, it **pairs** scam-in-benign splices with **benign-in-benign** spliced negative controls (`label=0`).

### Topics to Learn
- **Shortcut Learning (Spurious Correlations)**: Without benign-in-benign controls, a model can cheat by detecting *topic-shift seams* (abrupt changes in conversation) rather than actual scam content.
- **Matched Negative Controls**: A core scientific/ML technique to isolate the true signal from augmentation artifacts.
- **ASR / Diarization Robustness**: Training with tag dropout to bridge clean datasets and noisy real-world speech-to-text pipelines.

### Hands-On
```bash
uv run pytest tests/test_preprocessing.py tests/test_stitching.py -v
```

---

## Step 3: Sliding Window Segmentation & Dynamic Batching

### Where It Lives
- `src/scam_mil/data/windowing.py` (`slice_windows`, `Window`)
- `src/scam_mil/data/dataset.py` (`MILBagDataset`, `MILBagCollator`)

### How It Works Here
- Slices each formatted dialogue into overlapping `X`-word windows (`window_size: 50`, `stride: 20`).
- **`right_align_tail: true`**: Appends a final full-length window `[N - X, N)` if the stride stops short of the end, preventing tiny trailing fragments.
- **`train_jitter_ratio: 0.20`**: Randomly perturbs `X` by ±20% during training so the model generalizes across window sizes (e.g., `X=25` to `X=80`) without retraining.
- **Ragged Bag Collation**: Different conversations have different numbers of windows (`bag_lengths`). `MILBagCollator` flattens all windows in a batch into one tensor `(sum(bag_lengths), L)` and tracks `bag_lengths` so the GPU processes all windows in parallel.

### Topics to Learn
- **Subword Tokenization**: How `AutoTokenizer` (DeBERTa-v3 SentencePiece) maps word windows into token IDs (`max_token_length: 128`) and attention masks.
- **Ragged / Variable-Length Batching**: Flattening nested sequences (`List[List[Window]]`) + storing lengths/offsets instead of padding bags to the max bag size (saves massive VRAM).
- **Scale / Length Jitter Augmentation**: Training-time window perturbation for runtime flexibility.

### Hands-On
```bash
uv run pytest tests/test_windowing.py -v
```

---

## Step 4: Transformer Encoder & Decoupled Window Classifier

### Where It Lives
- `src/scam_mil/model/mil_model.py` (`WindowScamClassifier`, `MILScamDetector`)

### How It Works Here
- **`WindowScamClassifier`** wraps a Hugging Face encoder (`microsoft/deberta-v3-small`) + `Dropout(0.1)` + `Linear(hidden_size, 1)`.
- **Masked Mean Pooling**: Instead of using only the `[CLS]` token, it averages `last_hidden_state` across non-padding tokens:
  $$\text{pooled} = \frac{\sum_t h_t \cdot m_t}{\max(\sum_t m_t, 10^{-6})}$$
- **`MILScamDetector`** wraps `WindowScamClassifier` and passes its flat window logits into a `MILPooling` layer. Because `WindowScamClassifier` contains **zero** MIL pooling code, it can be saved and deployed directly.

### Topics to Learn
- **Transformer Encoders & DeBERTa-v3**: Disentangled relative positional attention (why DeBERTa-v3-small punches above its parameter count on NLU tasks).
- **Token Pooling Strategies**: `[CLS]` token vs. Masked Mean Pooling vs. Max Pooling over sequence tokens.
- **Train-Serve Decoupling**: Designing `nn.Module` boundaries so the training wrapper (`MILScamDetector`) cleanly separates from the inference artifact (`WindowScamClassifier`).

---

## Step 5: MIL Pooling Layers (Instance-to-Bag Aggregation)

### Where It Lives
- `src/scam_mil/model/pooling.py` (`LogSumExpPooling`, `TopKMeanPooling`, `MaxPooling`, `NoisyORPooling`)

### How It Works Here
`MILPooling` splits `flat_logits` by `bag_lengths` and reduces each bag's window logits $z_1, \dots, z_N$ into a single `bag_logit`:
- **`LogSumExpPooling` (default)**:
  $$z_{\text{bag}} = \frac{1}{T}\left(\log\sum_{i=1}^N e^{T z_i} - \log N\right)$$
  Subtracting $\log N$ (`lse_normalize_by_bag_size: true`) prevents longer negative conversations from drifting toward higher logits purely due to bag size $N$.
- **`TopKMeanPooling`**: Averages the top-$k$ (`k=2`) highest window logits.
- **`MaxPooling`**: Hard max over window logits (gradients flow only to the single winning window).
- **`NoisyORPooling`**: Probabilistic $P(Y=1) = 1 - \prod_i (1 - p_i)$, computed in log space via `logsigmoid(-z_i)` for numerical stability.

### Topics to Learn
- **Smooth Differentiable Max (LogSumExp)**: How temperature $T$ interpolates between mean pooling ($T \to 0$) and hard max ($T \to \infty$), and why softmax weights $\text{softmax}(T z)$ distribute gradients to multiple candidate windows.
- **Length-Bias / Bag-Size Drift**: Why unnormalized LSE and Noisy-OR penalize long benign bags unless normalized.
- **Numerical Stability in Log Space**: Avoiding underflow/overflow when multiplying many probabilities (`logsigmoid`, `logsumexp`).

### Hands-On
```bash
uv run pytest tests/test_pooling_and_losses.py -v
```

---

## Step 6: Composite MIL Loss & Regularization

### Where It Lives
- `src/scam_mil/model/losses.py` (`MILCompositeLoss`)

### How It Works Here
Combines three loss terms:
1. **`bag_bce`**: `binary_cross_entropy_with_logits(bag_logits, labels)` — supervises the conversation-level prediction.
2. **`neg_instance_bce` (`weight: 0.30`)**: For negative bags (`Y = 0`), *every* window must be benign, so we apply BCE with target `0` to **all** windows in negative bags.
3. **`pos_sparsity` (`weight: 0.05`)**: For positive bags (`Y = 1`), penalizes `sigmoid(z_bag).mean()` so benign greetings/filler inside a scam call don't drift to high probabilities.

### Topics to Learn
- **Logit-Space Losses (`BCEWithLogitsLoss`)**: Why combining sigmoid + BCE into one log-sum-exp operation avoids `log(0)` NaNs.
- **Asymmetric Supervision**: Exploiting the fact that `Y = 0` gives exact ground truth for *every* instance, while `Y = 1` is ambiguous.
- **Sparsity Regularization**: Encouraging localized, sharp activations rather than diffuse high scores across the whole transcript.

---

## Step 7: GPU Training Loop & Optimization Engineering

### Where It Lives
- `src/scam_mil/training/trainer.py` (`_build_optimizer`, `train_mil_model`)
- `configs/default.yaml` (`training` section)

### How It Works Here
- **Differential Learning Rates**: `encoder_lr: 2.5e-5` for the pretrained DeBERTa backbone vs. `head_lr: 1.0e-4` for the randomly initialized linear head.
- **Selective Weight Decay**: `weight_decay: 0.01` applied to weights, but **0.0** on biases and `LayerNorm` parameters.
- **Mixed Precision (`bf16`)**: Uses `torch.amp.autocast("cuda", dtype=torch.bfloat16)` for faster tensor-core throughput without `fp16` GradScaler underflow issues.
- **Gradient Accumulation (`batch_size_bags: 4`, `grad_accum_steps: 4`)**: Effective batch size of 16 bags while fitting in RTX GPU VRAM.
- **Chunked Forward Pass (`max_windows_per_chunk: 32`)**: Processes large bags in chunks to avoid OOM spikes.
- **Early Stopping (`early_stopping_patience: 3`)**: Tracks validation metrics and saves the best standalone `WindowScamClassifier`.

### Topics to Learn
- **AdamW & Decoupled Weight Decay**: Why biases and normalization layers should be excluded from weight decay.
- **Differential LRs & Warmup (`warmup_ratio: 0.10`)**: Protecting pretrained transformer representations during early gradient steps.
- **`bf16` vs `fp16`**: Dynamic range vs. mantissa precision in modern GPUs (Ampere/Ada/Hopper).
- **Gradient Accumulation & Gradient Clipping (`max_grad_norm: 1.0`)**: Simulating larger batches and preventing exploding gradients.

### Hands-On
```bash
uv run pytest tests/test_model_and_chunking.py -v
```

---

## Step 8: 3-Tier Evaluation, Calibration & Faithfulness

### Where It Lives
- `src/scam_mil/evaluation/metrics.py` (`calibrate_threshold`, Tier-1/Tier-2/Tier-3 metrics)
- `src/scam_mil/evaluation/heatmap.py` (`project_window_scores_to_words`)
- `src/scam_mil/evaluation/window_benchmark.py`

### How It Works Here
- **Tier 1 (Bag Classification)**: ROC-AUC, PR-AUC, F1, Accuracy. `calibrate_threshold` sweeps candidate thresholds on validation data to find both the **F1-optimal threshold** and **Youden's J** ($\text{TPR} - \text{FPR}$) threshold.
- **Tier 2 (Needle Localization)**: On stitched test dialogues with known `needle_word_span`, measures whether the highest-scoring window hits the injected scam needle (`Top-1 Hit`, `Needle Window ROC-AUC`) while keeping `Benign Control FPR` low.
- **Tier 3 (Deletion Faithfulness)**: Deletes the top-scored windows from a scam call and checks how much the predicted scam probability drops—proving the model actually relies on those windows.

### Topics to Learn
- **ROC-AUC vs. PR-AUC**: Why PR-AUC matters when positives are rare or false positives are costly.
- **Threshold Calibration**: Never tune decision thresholds on the test set; calibrate on validation.
- **Explainability & Faithfulness Testing**: Moving beyond pretty heatmaps to causal perturbation checks (deletion/insertion curves).

### Hands-On
```bash
uv run pytest tests/test_metrics_and_heatmap.py -v
```

---

## Step 9: Production Export (ONNX + INT8) & Real-Time Streaming

### Where It Lives
- `src/scam_mil/inference/export_onnx.py` (`export_window_classifier_to_onnx`, `_benchmark_predictor`)
- `src/scam_mil/inference/predictor.py` (`PyTorchWindowPredictor`, `OnnxWindowPredictor`)
- `src/scam_mil/inference/streaming.py` (`StreamingScamDetector`)

### How It Works Here
1. **ONNX Export**: Loads `WindowScamClassifier` (pooling discarded), traces it with `torch.onnx.export` (`opset=17`) and dynamic axes for `(batch, seq_len)`.
2. **Dynamic INT8 Quantization**: Uses `onnxruntime.quantization.quantize_dynamic` (`QuantType.QInt8`) to compress weights and accelerate CPU inference.
3. **Parity & Latency Benchmarking**: Compares PyTorch FP32 vs. ONNX FP32 vs. ONNX INT8 outputs on `DEFAULT_PARITY_WINDOWS` and measures `single_window_mean_ms`, `p95_ms`, and `batch8_mean_ms_per_window`.
4. **Streaming Hysteresis (`StreamingScamDetector`)**: Maintains a rolling `deque` of the last `X` spoken words, scores every `stride` words, and triggers alerts with **hysteresis**:
   - Immediate alert if `prob >= high_threshold` (`0.70`)
   - Or sustained alert if `consecutive_windows` (`2`) windows in a row are `>= low_threshold` (`0.45`), followed by `cooldown_windows` (`2`) to prevent alert spam.

### Topics to Learn
- **ONNX & Graph Compilation**: Exporting PyTorch `nn.Module`s with dynamic axes for framework-independent deployment.
- **Post-Training Quantization (Dynamic INT8)**: How quantizing linear/matmul weights to 8-bit integers reduces memory bandwidth and speeds up CPU inference, and why you must verify numerical parity afterward.
- **Latency Percentiles (Mean vs. p95/p99)**: Why tail latency matters for real-time audio/text streams.
- **Stateful Streaming & Hysteresis Debouncing**: Preventing flickering false-positive alerts in live production systems.

### Hands-On
```bash
uv run pytest tests/test_streaming_and_onnx.py -v
```

---

## Suggested Study Order
If you are learning this from scratch, tackle it in **3 passes**:
1. **Pass 1 (End-to-End Intuition)**: Steps 0, 2, 3, 9 (how text becomes windows and streams in real time).
2. **Pass 2 (Core Deep Learning & MIL)**: Steps 4, 5, 6, 7 (how weak labels train a transformer).
3. **Pass 3 (Rigorous AI Engineering)**: Steps 1, 8 (how to prove your model isn't cheating and is fast enough for production).
