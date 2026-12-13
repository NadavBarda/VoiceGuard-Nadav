# VoiceGuard Midterm Presentation — Deep Guide, Technical Reference & Q&A Defense Playbook

> **Companion to:** [`docs/VoiceGuard_Midterm_Presentation.pptx`](./VoiceGuard_Midterm_Presentation.pptx) and [`docs/VoiceGuard_Midterm_Presentation.html`](./VoiceGuard_Midterm_Presentation.html)
> **Official Rubric Reference:** [Midterm Presentation Guidelines — Sasha Apartsin](https://www.apartsin.com/teaching/guides/midterm-presentation.html)
> **Target Delivery Time:** 10–12 minutes (+ 5–8 minutes Q&A)

---

## 1. Executive Overview & Official Rubric Compliance Matrix

This new 16-slide deck replaces the earlier 12-slide Stage-1 engineering showcase so that **every single requirement** of the official midterm presentation rubric is explicitly, honestly, and quantitatively addressed.

| Official Midterm Checklist Item | Where It Appears in New Deck | Concrete Evidence Included |
| :--- | :--- | :--- |
| **1. Refined project definition & changes since proposal** | Slides 2 & 3 | Formal I/O & 3-tier evaluation criteria (Slide 2) + explicit Before → Midterm → Rationale table accounting for MIL addition, phased datasets, deferred Stage 2/3, and descoped Android UI / Hebrew / Episodic Memory (Slide 3). |
| **2. ≥3 scientific papers in comparison table** | Slide 4 | 4 peer-reviewed papers: Ilse et al. (ICML 2018), Angelidis & Lapata (TACL 2018), He et al. (ICLR 2023), Shen et al. (AAAI 2025) — full comparison columns + explicit design links. |
| **3. Dataset obtained with sizes, labels & splits** | Slide 5 | `BothBosu/scam-dialogue`: 1,600 Llama-3-70B synthetic English calls (`1,088 train / 192 val / 320 untouched HF test`, 200 per scenario across 8 types, 0 empty). |
| **4. EDA done AND interpreted (not just plotted)** | Slide 5 + Fig. 07 | Exposes **3.8× length bias** (`ssn 294w` vs `wrong 77w`), Llama-3 lexical shortcuts (`xyz`, `john`), **1 exact train/test duplicate**, **13 near-duplicates (>0.80 cosine)**, and **54/160 (33.8%)** benign test calls containing `"scam"` — directly tied to architectural decisions. |
| **5. ≥1 credible baseline implemented & evaluated** | Slide 7 + Fig. 08 | **3 measured baselines** on identical splits (`results/eda_and_baselines.json`): Keyword/Regex Heuristic, Full-Call TF-IDF on 50w windows, and Naive Weak-Label Window TF-IDF (+ ASR WER stress tests). |
| **6. Initial measurable results in clean tables/graphs** | Slides 7, 10, 11, 12, 14 | Training dynamics, 11-variant `X=15..100` Pareto frontier, per-scenario breakdown, `140×` signal-to-control separation, live streaming pulse & ONNX footprint. |
| **7. Errors analyzed and grouped by cause** | Slide 13 + Fig. 09 | 4-category failure taxonomy with real frequencies, root causes, verbatim evidence (`test #263`), user impact, and targeted fixes — exposing **11.3–12.7% stitched misses at X=80–100**, **22.7% early alerts at X=15**, and **~35% precision at 1% real-world scam prevalence**. |
| **8. Trained / fine-tuned model (not only prompting)** | Slides 8–12 | Fine-tuned `microsoft/deberta-v3-small` via Instance-Space MIL with bag-size-normalized LogSumExp pooling and composite anti-collapse loss. |
| **9. Concrete examples of data, I/O & errors** | Slides 6 & 13 | Verbatim test excerpts: clear scam (`#0`), tricky benign with `"scam"` (`#200`), and noisy benign label mentioning `"malware"` (`#263`), traced through preprocessing → window slicing → probabilities. |
| **10. Realistic completion plan with owners & dates** | Slide 15 | 6-row table (Weeks 8–Final Week) with Technical Scope, Owner, Due Date, Deliverable, Main Risk, and Fallback Solution, ending with Final Presentation & Reproducible Repo Submission. |

---

## 2. Recommended Pacing (11-Minute Talk Budget)

| Section | Slides | Target Time | Core Message to Land |
| :--- | :---: | :---: | :--- |
| **Cover & Problem + Scope Evolution** | 1–3 | 1.5 min | Clear weak-supervision ML problem + honest, mature scope narrowing since proposal. |
| **Previous Work** | 4 | 1.0 min | 4 verified papers directly justify our MIL pooling, backbone, and OOD skepticism. |
| **Dataset, EDA & Concrete Examples** | 5–6 | 2.0 min | We inspected the actual data: exposed length bias, 1 dup, Llama-3 cues, and noisy `telemarketing` labels. |
| **Baselines & Proposed MIL Method** | 7–9 | 2.5 min | Baselines prove both why MIL beats regex/full-call TF-IDF *and* why synthetic data saturates; clean discardable LSE architecture + 4 safeguards. |
| **Results, Error Analysis & Self-Audit** | 10–14 | 3.0 min | Composite checkpointing insight, `X` trade-off, 4 concrete failure modes, base-rate math, and honest code audit. |
| **Completion Plan & Summary** | 15–16 | 1.0 min | Evidence-driven roadmap with concrete fallbacks prioritized around OOD/LOTO, Whisper ASR, and Stage 2/3 verification. |

---

## 3. Deep Slide-by-Slide Explanation & Presenter Script

---

### Slide 1 — Cover: `VoiceGuard: Local MIL Scam-Window Detector`
- **Rubric Role:** Framing & identity.
- **What to Say (~20s):**
  > "Hi everyone, I'm Nadav Barda. Today I'm presenting our midterm milestone for VoiceGuard — a 100% local, privacy-preserving scam-window detector designed to alert seniors during live phone calls. I'll show how we refined our scope since the proposal, what prior research shaped our architecture, what we uncovered through real EDA and baseline benchmarks, our Multiple Instance Learning results and failure analysis, and our concrete plan to completion."
- **Key Detail:** Notice we deliberately removed the unverified `"9.24 ms per 50-word window"` claim from the cover subtitle (see Slide 14's honest audit!). Never put a vulnerable number on Slide 1.

---

### Slide 2 — Problem Definition: Real-Time Scam Localization From Weak Call Labels
- **Rubric Role:** Part 1 — Motivating use case, formal task, planned I/O, contribution, evaluation criteria.
- **What to Say (~45s):**
  > "Older adults suffer 3.2× higher average financial loss per phone scam. To intervene before they read out an OTP or buy gift cards, we need warnings within ~20 seconds — running locally so private medical or banking audio never leaves the device. The core ML challenge is supervision granularity: public scam corpora only label entire calls (`Y ∈ {0,1}`), never the exact timestamps where coercion begins. So we formulated Stage 1 as **discardable Instance-Space Multiple Instance Learning**: train on overlapping `X`-word windows using only call labels, then discard pooling at inference to score live rolling windows independently, evaluated across three tiers: full-call, needle localization, and streaming deployment."
- **Deep Technical Context:**
  - Formal Input/Output:
    - Training bag: $B_b = \{w_{b,1}, \dots, w_{b,N_b}\}$ where each $w_{b,i}$ is a window of $X$ spoken words (stride $s = \lfloor 0.4 X \rfloor$), paired with a single binary label $Y_b \in \{0,1\}$.
    - Inference input: Rolling `deque` buffer of the latest $X$ spoken words ([`src/scam_mil/inference/streaming.py`](../src/scam_mil/inference/streaming.py)), emitting probability $p_t = \sigma(z_t)$ every $s$ newly arrived words.
  - Why 3-tier evaluation matters: Call-level accuracy alone cannot tell if a model triggers on the opening greeting (*"Hello?"*) or the actual scam pitch. Tier-2 stitched needle localization explicitly tests *where* the model fires.

---

### Slide 3 — Honest Evolution Since Proposal: Focusing on Core ML Validity First
- **Rubric Role:** Part 1 — Transparently explaining scope refinement since [`AegisVoice - ML Project Proposal.pdf`](../AegisVoice%20-%20ML%20Project%20Proposal.pdf).
- **What to Say (~45s):**
  > "Following the midterm guidelines, we want to be completely honest about how our project evolved since the proposal. First, we upgraded Stage 1 into an Instance-Space MIL model because we discovered public call corpora don't have window-level labels. Second, we recognized our original proposal was over-scoped for one semester — promising an Android WCAG overlay, a caregiver dashboard, an episodic memory companion, Hebrew speech, and 6 datasets. We explicitly descoped the Android UI, Hebrew, and episodic memory from the course deliverable so we can focus deeply on core ML validity: strong baselines, MIL ablations, OOD/LOTO generalization, Whisper ASR robustness, and a Stage 2/3 verification cascade."
- **Why Reviewers Love This Slide:** The official guide explicitly warns: *"Changes are expected and should be explained honestly... Avoid hiding major changes or keeping an unrealistic scope just because it was in the proposal."* Owning the scope cut up front turns a major potential weakness into a demonstration of engineering maturity.

---

### Slide 4 — Scientific Literature Review & How It Shaped VoiceGuard
- **Rubric Role:** Part 2 — ≥3 peer-reviewed scientific papers in a structured comparison table directly linked to project decisions.
- **What to Say (~60s):**
  > "Four peer-reviewed papers directly shaped our design. Ilse et al. (ICML 2018) introduced gated Attention-MIL, which gives great interpretability — but embedding-space attention requires normalizing softmax weights across the entire bag of $N$ instances, which breaks single-window live streaming. That's why we chose logit-space LogSumExp pooling that can be discarded cleanly at deployment. Angelidis & Lapata (TACL 2018) proved MIL can score fine-grained text segments from document-only labels on Yelp and IMDB, inspiring our sliding-window setup. He et al. (ICLR 2023) introduced DeBERTaV3's sample-efficient RTD pretraining, giving us a compact backbone (`deberta-v3-small`) suitable for CPU quantization. Finally, Shen et al. (AAAI 2025) benchmarked LLMs and classical models on real vs. synthetic phone scams: cloud LLMs hit >98% precision but dropped as low as 0.72 recall on real calls, while classical models that score ~1.00 on static corpora collapsed to 0.26 F1 on adaptive scripts. That both justifies our local neural detector AND warns us not to trust static synthetic scores alone."
- **Exact Verified Citations:**
  1. M. Ilse, J. M. Tomczak, M. Welling (2018). *Attention-based Deep Multiple Instance Learning*. ICML 2018, PMLR 80:2127–2136 (arXiv:1802.04712).
  2. S. Angelidis, M. Lapata (2018). *Multiple Instance Learning Networks for Fine-Grained Sentiment Analysis*. TACL, Vol. 6, pp. 17–31.
  3. P. He, J. Gao, W. Chen (2023). *DeBERTaV3: Improving DeBERTa using ELECTRA-Style Pre-Training with Gradient-Disentangled Embedding Sharing*. ICLR 2023.
  4. Z. Shen, K. Wang, Y. Zhang, G. Ngai, E. Y. Fu (2025). *Combating Phone Scams with LLM-based Detection: Where Do We Stand?* AAAI-25, Vol. 39, No. 28 (DOI: 10.1609/aaai.v39i28.35298).

---

### Slide 5 — EDA on `BothBosu/scam-dialogue`: Balance, Length Bias & Synthetic Cues
- **Rubric Role:** Part 3 — Dataset description, EDA plots, interpretation, leakage/bias audit, and how EDA changed the solution.
- **Reproducible Script & Output:** [`scripts/run_eda_and_baselines.py`](../scripts/run_eda_and_baselines.py) → [`results/eda_and_baselines.json`](../results/eda_and_baselines.json), plotted in [`docs/figures/07_dataset_eda.png`](./figures/07_dataset_eda.png).
- **What to Say (~60s):**
  > "Our Phase-1 dataset is `BothBosu/scam-dialogue` — transparently, 1,600 English dialogues synthetically generated by Llama-3-70B, split into 1,088 train, 192 validation, and 320 untouched test calls, balanced with 200 dialogues across each of 8 scenarios (4 scam, 4 benign) and zero empty records. Our EDA uncovered three critical issues. First, Panel B shows a **3.8× length bias**: scam calls average 280 spoken words while benign calls average 180 (wrong-number calls average just 77). Fixed `X`-word sliding windows prevent the model from using call length as a shortcut. Second, Panel C exposes synthetic Llama-3 artifacts like `'xyz'` and `'john'` strongly predicting benign, plus we caught **1 exact train/test duplicate** and **13 near-duplicates above 0.80 cosine similarity** — we patched exact deduplication into `dataset.py`. Third, **54 out of 160 benign test calls (33.8%)** literally contain the word `'scam'`, explaining why naive keyword matching triggers false alarms."
- **Deep Technical Numbers (Verified from `results/eda_and_baselines.json`):**
  - Spoken words (excl. `caller:`/`receiver:` tags): `min=48`, `p10=89.0`, `median=238.0`, `mean=229.8`, `p90=339.0`, `max=395`.
  - Turns per call: `min=6`, `median=13.0`, `mean=13.7`, `max=28`.
  - Mean words by scenario: `ssn=293.9`, `refund=288.2`, `support=277.1`, `reward=260.6` (Scam mean `279.9`) vs. `insurance=248.6`, `telemarketing=235.1`, `delivery=158.0`, `wrong=77.2` (Benign mean `179.7`).
  - Why `BothBosu/scam-dialogue` is short: ~230w calls yield only ~10 windows of `X=50`, and scam turns occupy most of the dialogue after turn 2 — which is why we built the **Stitched Needle-in-a-Haystack** benchmark (`45–110w` scam turns spliced into benign calls) to evaluate true localization!

---

### Slide 6 — Concrete Examples: Clear, Tricky & Noisy Cases
- **Rubric Role:** Official Guide's *"Show concrete examples of your data and model"* requirement (raw data → preprocessing → model input/output → difficult/ambiguous case).
- **What to Say (~50s):**
  > "To make the pipeline concrete, here are three verbatim examples from the held-out test split. Every transcript passes through our turn parser, 35% speaker-tag dropout during training, and spoken-word-invariant `X=50` window slicing. Example 1 is a clear SSN scam (`test #0`) — MIL fires at `0.9999`. Example 2 is a tricky benign insurance call (`test #200`) with promotional urgency where the receiver literally asks if it's a *'scam to get my personal information'* — keyword rules jump to `0.423`, full-call TF-IDF hits `0.298`, while MIL DeBERTa outputs `0.003`. Example 3 (`test #263`) is a crucial data-quality discovery: labeled benign `telemarketing`, yet Llama-3 generated a caller nervously dodging questions about *'tracking this malware'* — explaining why `telemarketing` accounts for our false positives."
- **Why This Slide Wins Credibility:** Showing actual noisy synthetic labels (`test #263`, plus `test #250` and `test #241` in `results/eda_and_baselines.json`) proves you genuinely inspected the data rather than blindly trusting benchmark accuracy.

---

### Slide 7 — Measured Baselines vs. MIL DeBERTa-v3-small
- **Rubric Role:** Part 4 — Credible baseline(s) implemented & evaluated on the **exact same splits** (`1,088 / 192 / 320` + exact 300 stitched calls).
- **Reproducible Script & Output:** [`scripts/run_eda_and_baselines.py`](../scripts/run_eda_and_baselines.py) → [`results/eda_and_baselines.json`](../results/eda_and_baselines.json), plotted in [`docs/figures/08_baseline_vs_mil.png`](./figures/08_baseline_vs_mil.png).
- **What to Say (~60s):**
  > "We implemented and evaluated three baselines on the exact same splits with validation-calibrated thresholds. First, a 28-pattern Keyword/Regex heuristic gets `0.913` Bag F1 (18 missed scams) and collapses to **`50.0%` stitched streaming recall** and `0.782` WinAUC. Second, a full-call TF-IDF + Logistic Regression model hits `1.000` on full synthetic calls, but when applied to 50-word streaming windows it suffers length shift — dropping to **`72.0%` stitched recall** with noisy benign-control scores (`p = 0.174`, `3.6×` SNR). Third — and we want to be completely transparent here — naive weak-label window TF-IDF saturates on clean synthetic vocabulary (`0.993` WinAUC), confirming our dataset saturation finding! Even so, look at Panel B: MIL DeBERTa suppresses benign-control probability **15× harder** (`0.0056` vs `0.0851` → `140×` SNR) and scores `0.003` on benign Call #200 vs `0.084` for TF-IDF. Moreover, under our 20% WER ASR noise test, keyword recall drops to `80.0%`. Together with Shen et al. (AAAI 2025), this proves why moving beyond synthetic text to OOD/real calls is our top Phase-2 priority."
- **Deep Technical Comparison (All Exact Verified Numbers):**
  - Also verified in `results/eda_and_baselines.json`:
    - Full-Call TF-IDF (non-streaming oracle): `ROC-AUC = 1.0000`, `F1 = 1.0000` (`0 FP / 0 FN`).
    - Under **20% WER + lowercase + stripped punctuation** (`asr_noise.py`): Keyword F1 drops `0.913 → 0.871` (recall `88.8% → 80.0%`); Weak-Window TF-IDF precision drops `97.6% → 95.2%` (F1 `0.988 → 0.976`).
    - On TF-IDF 4-fold LOTO: even TF-IDF hits `0.974–1.000` F1 on `BothBosu/scam-dialogue` because Llama-3 benign templates (`xyz`, `john`, `insurance`, `package`, `wrong number`) separate from *any* scam style — further proof that `BothBosu` alone cannot validate true unseen-scam generalization!

---

### Slide 8 — Instance-Space MIL Architecture & Anti-Collapse Composite Loss
- **Rubric Role:** Part 4/5 — Trained model design, math, training config, and streaming deployment mechanics.
- **Code Links:** [`src/scam_mil/model/mil_model.py`](../src/scam_mil/model/mil_model.py), [`src/scam_mil/model/pooling.py`](../src/scam_mil/model/pooling.py), [`src/scam_mil/model/losses.py`](../src/scam_mil/model/losses.py).
- **What to Say (~60s):**
  > "Here is our proposed trained architecture. Each conversation is sliced into $N_b$ overlapping `X`-word windows, and a standalone `WindowScamClassifier` — `DeBERTa-v3-small` with masked mean pooling and a linear head — produces one logit $z_{b,i}$ per window. During training only, we aggregate logits with **bag-size-normalized LogSumExp pooling** ($\tau = 3.0$). Subtracting $\log N_b$ prevents long benign calls from drifting upward simply because they have more windows, while smooth gradients avoid hard-max dead neurons. Our three-term loss combines Bag BCE with a **strict MIL negative-bag law** ($\lambda_{\text{neg}} = 0.30$: every window in a $Y=0$ call is supervised toward 0) and **light positive-bag sparsity** ($\lambda_{\text{sparse}} = 0.05$: keeps benign greetings inside scam calls near 0). At deployment, Step 4 is completely discarded and Step 3 feeds a rolling `X`-word buffer with validation-calibrated hysteresis (`high ≥ 0.60`, or `2 consecutive ≥ 0.44`, `cooldown = 2`)."
- **Exact Equations (Be Ready to Write/Explain):**
  - Bag-size-normalized LogSumExp:
    $$\hat{Z}_b = \frac{1}{\tau}\left(\log \sum_{i=1}^{N_b} e^{\tau z_{b,i}} - \log N_b\right), \quad \tau = 3.0$$
    - Sanity check: if all $z_{b,i} = c$ (e.g., uniform benign call with $z_i = -4$), then $\hat{Z}_b = \frac{1}{\tau}(\log(N_b e^{\tau c}) - \log N_b) = c$ — **strictly bag-size invariant!** Without $-\log N_b$, a 20-window benign call would drift upward by $\frac{\log 20}{3} \approx +1.0$ logit!
  - Composite MIL Loss:
    $$\mathcal{L}_b = \text{BCE}(\hat{Z}_b, Y_b) + 0.30 \cdot \mathbf{1}[Y_b = 0]\cdot\frac{1}{N_b}\sum_{i=1}^{N_b}\text{BCE}(z_{b,i}, 0) + 0.05 \cdot \mathbf{1}[Y_b = 1]\cdot\frac{1}{N_b}\sum_{i=1}^{N_b}\sigma(z_{b,i})$$
  - Training Config ([`configs/default.yaml`](../configs/default.yaml)): RTX 3070 8 GB, `bf16` autocast + `fp32` master weights, AdamW (`encoder_lr=2.5e-5`, `head_lr=1.0e-4`, `weight_decay=0.01`), cosine schedule with `10%` warmup, `batch_size_bags=4 × grad_accum=4` (effective batch 16 bags), `8` epochs.

---

### Slide 9 — 4 Safeguards Preventing Shortcut Learning & Training Instability
- **Rubric Role:** Engineering rigor & anti-shortcut methodology.
- **What to Say (~40s):**
  > "Four practical safeguards prevented shortcut learning and crashes. First, 35% speaker-tag dropout with spoken-word-invariant counting ensures identical window boundaries on diarized transcripts and raw un-diarized ASR (`0.9938` F1 with zero tags). Second, pairing scam-in-benign training splices (25%) with matched benign-in-benign negative controls (25%) prevents topic-shift seam cheating (`0.31%` control FPR). Third, right-aligned tail windows drop zero trailing words while `±20%` training jitter lets one checkpoint adapt across `X=35..100`. Fourth, we caught a real `transformers 5.24` bug where DeBERTa loaded in fp16 and NaN'd on step 1 — enforcing fp32 master weights + chunked window forward (≤32) kept peak VRAM at 5.9 GB with zero NaNs."

---

### Slide 10 — Training Dynamics: Why Bag-Only Checkpointing Fails in MIL
- **Rubric Role:** Part 5 — Measurable training dynamics & methodological insight.
- **Figure:** [`docs/figures/01_training_dynamics.png`](./figures/01_training_dynamics.png).
- **What to Say (~40s):**
  > "Panel B illustrates a subtle MIL pitfall: conversation-level validation PR-AUC saturates at `1.000` on Epoch 1 — another signal that full-call synthetic separation is easy — yet window localization is only `0.8740`. If we early-stopped on bag accuracy, we would lose over 10 points of localization AUC. Our composite selector (`0.5·Bag PR-AUC + 0.5·Needle WinAUC`) kept sharpening localization to **`0.9832` at Epoch 6**, while negative-bag window BCE collapsed **248×** (`0.268 → 0.0011`) and positive-bag mean probability stayed calibrated near `0.58` without collapsing to 1.0. Transparently, `X=25` and `X=80` ran 4 epochs vs. 8 for `X=50`, which we are equalizing in Week 8."

---

### Slide 11 — 11-Variant Benchmark (`X=15..100`): Speed vs. Precision Pareto Frontier
- **Rubric Role:** Part 5 — Initial alternatives comparison & operating-point trade-offs.
- **Figure & Data:** [`docs/figures/02_window_size_tradeoffs.png`](./figures/02_window_size_tradeoffs.png), [`results/window_size_comparison.json`](../results/window_size_comparison.json).
- **What to Say (~50s):**
  > "We benchmarked 11 window-size configurations across `X = 15` to `100` words on the held-out test suite, comparing zero-retrain runtime resizing of our `X=50` checkpoint against dedicated `X=25` and `X=80` models. Two clear findings emerge: below `X=35`, dedicated `X=25` training cuts false positives over 3× (`16→5` at `X=25`), alerting in ~33 words (~13 seconds at 150 wpm). At `X=50` (our default), we get `0.991` Bag F1, `0.983` WinAUC, and ~41 words (~16s) alert lag. Notice an important caveat we caught during our review: `x50→15` had `0.9995` ROC-AUC yet `43` FPs because runtime sweeps reused `X=50`'s calibrated threshold (`0.583`). We've now upgraded `window_benchmark.py` to recalibrate thresholds per `X` strictly on validation."

---

### Slide 12 — Per-Group Performance & Anti-Shortcut Proof
- **Rubric Role:** Part 5 — Per-class / per-group performance breakdown (not just averages).
- **Figure:** [`docs/figures/03_per_scenario_and_separation.png`](./figures/03_per_scenario_and_separation.png).
- **What to Say (~35s):**
  > "Breaking down all 8 scenarios (`n=40` each at `X=50`): all four scam types hit `100%` recall, and `delivery`, `insurance`, and `wrong` hit `100%` specificity. All three unstitched false positives occur in `telemarketing` (`92.5%`), consistent with our EDA finding of aggressive/noisy telemarketing scripts. Panel B confirms our anti-shortcut test across 3,080 windows: benign-in-benign splice controls average `p=0.0056` (`0.31%` FPR) vs `0.7854` on true scam needles (~140× separation). Still, we note honestly that stitched eval uses the same 45–110w turn-boundary generator as training augmentation, so un-spliced real-call testing remains essential in Phase 2."

---

### Slide 13 — Error Analysis: Investigating Real Failure Modes Hidden Behind High Average AUC
- **Rubric Role:** Part 5 — Grouping real errors by cause, frequency, user impact, and targeted fix.
- **Figure:** [`docs/figures/09_error_analysis_and_risks.png`](./figures/09_error_analysis_and_risks.png).
- **What to Say (~65s):**
  > "Rather than stopping at 'zero false negatives' on short unstitched calls, we investigated our full error logs and uncovered four concrete failure modes. First, **noisy benign labels** in `telemarketing` (like test `#263` discussing malware) cause our 3/40 false positives at `X=50`, risking alarm fatigue. Second — look closely at Panel A — **wide-window signal dilution**: while `X=80` and `X=100` look 'perfect' on short unstitched calls (`0 FP`), they actually **miss `11.3%` to `12.7%` of spliced scam needles** (`stitched_recall` drops from `94%` at `X=50` to `87.3%` at `X=100`) because benign surrounding turns dilute short scam pitches! That's why `X=50` — not `X=80` — must stay our live default. Third, **short-window context loss** at `X=15` triggers `22.7%` premature alerts during benign openings. Fourth, Panel B applies Bayes' theorem to realistic deployment: at a **1% real-world scam prevalence**, even a `1.9%` call FPR drops alert precision to **~35%**! That mathematically proves why Stage 1 must act as a fast-path trigger feeding a Stage 2/3 verification cascade."
- **Why This Slide Is Your Academic Ace:** Very few midterm presentations show Bayes base-rate math AND expose hidden stitched-recall degradation (`12.7%` miss at `X=100`) on their own model. Lecturers and AI researchers immediately recognize genuine scientific maturity here.

---

### Slide 14 — Live Streaming Pulse, ONNX Footprint & Honest Benchmark Audit
- **Rubric Role:** Part 5 — End-to-end streaming verification + honest technical self-audit.
- **Figures:** [`docs/figures/05_live_streaming_pulse.png`](./figures/05_live_streaming_pulse.png), [`docs/figures/06_deployment_latency_footprint.png`](./figures/06_deployment_latency_footprint.png).
- **What to Say (~45s):**
  > "On the left, feeding a mixed call word-by-word into our standalone streaming detector produces a clean rectangular spike (`0.0009 → 0.9999 → 0.0014`) locked to ground-truth scam words `116–199`, with cooldown throttling repeated alerts and benign Call `#200` staying at `p=0.003` despite saying `'scam'`. The small benign bump `p=0.296` at word 290 stays safely below our `0.44` sustained threshold. On the right, dynamic INT8 shrinks our standalone model to `163.7 MB`. During our midterm code audit, we caught two benchmark issues and already patched them in `src/scam_mil/` for our next GPU run: first, `export_onnx.py` timed single-window CPU latency (`9.24 ms`) on an 11-word greeting rather than a full 50-word window (and excludes Whisper STT) — we've added length-matched 50-word benchmarking + CPU logging; second, we are auditing full-test logit parity between INT8 (`0.9936` WinAUC) and BF16 (`0.9830`)."

---

### Slide 15 — Completion Plan (Prioritized, Evidence-Driven Roadmap)
- **Rubric Role:** Part 6 — Complete table with Technical Scope, Owner, Due Date, Expected Output, Main Risk, and Fallback Solution, ending with Final Presentation & Reproducible Repo Submission.
- **What to Say (~45s):**
  > "Our completion plan is prioritized strictly by our midterm evidence. Week 8 runs our patched audit benchmarks and built-in pooling ablations (`LSE` vs `max` vs `topk`). Week 9 tackles synthetic saturation head-on: running 4-fold LOTO plus cross-corpus OOD evaluation on `menaattia/phone-scam` and `Fraud_Call_Detection`. Week 10 stress-tests real Whisper transcripts and telephony WER noise using our new `asr_noise.py` module and `wspr-ncsu/robocall`. Week 11 prototypes the Stage 2/3 verification cascade specifically to solve the 1% base-rate precision drop — with a clear fallback to a 3B LLM or RAG-only verifier if 8B latency is too high. Week 12 finishes base-rate calibration and error analysis, and Final Week freezes a clean, reproducible repo and final presentation."

---

### Slide 16 — Midterm Summary
- **Rubric Role:** Crisp closing synthesis separating Completed/Verified work from Phase-2 Scientific Priorities.
- **What to Say (~20s):**
  > "In summary: we delivered a tested, reproducible Stage-1 MIL engine, ran honest EDA and three baselines, exposed genuine failure modes and synthetic-data limits, patched key benchmark hygiene bugs in code, and laid out a risk-managed roadmap toward real-world generalization. Thank you — I'm happy to take your questions!"

---

## 4. Technical & Code Improvements Already Implemented From Our Review

Beyond creating the new presentation and charts, we directly patched the codebase so that every technical weakness uncovered during our audit is fixed and test-covered:

| Audit Finding | File Modified / Added | What Was Implemented |
| :--- | :--- | :--- |
| **1. No real EDA or Baselines** | [`scripts/run_eda_and_baselines.py`](../scripts/run_eda_and_baselines.py) → [`results/eda_and_baselines.json`](../results/eda_and_baselines.json) | Reproducible EDA (length bias, exact/near dupes, top n-grams, verbatim samples) + 3 baselines (Keyword, Full-Call TF-IDF on 50w windows, Naive Weak-Window TF-IDF) + LOTO & 10%/20% WER ASR stress tests. |
| **2. 11-word latency bug in ONNX export** | [`src/scam_mil/inference/export_onnx.py`](../src/scam_mil/inference/export_onnx.py) | Added `build_length_matched_benchmark_windows(window_size)` to time realistic `X`-word windows instead of an 11-word greeting, and logs `benchmark_window_words`, `benchmark_single_tokens`, and `hardware` CPU specs. |
| **3. Exact train/test duplicate leakage** | [`src/scam_mil/config.py`](../src/scam_mil/config.py), [`src/scam_mil/data/dataset.py`](../src/scam_mil/data/dataset.py) | Added `deduplicate_train: bool = True` in `DataConfig`; removes exact normalized duplicates within `train` and any `train` row overlapping `test` (keeping `test` strictly untouched). |
| **4. Needle benchmark sampling with replacement** | [`src/scam_mil/data/stitching.py`](../src/scam_mil/data/stitching.py) | Added `without_replacement: bool = True` to `build_needle_benchmark` so unique shuffled dialogues are drawn before cycling. |
| **5. Uncalibrated per-`X` threshold & test selection bias** | [`src/scam_mil/evaluation/window_benchmark.py`](../src/scam_mil/evaluation/window_benchmark.py) | Added `recalibrate_on_val: bool = True` so every `(checkpoint, eval_x, stride)` calibrates its threshold strictly on `splits.val` and logs `val_bag_f1` alongside held-out `test` metrics. |
| **6. Score concentration vs. causal text deletion** | [`src/scam_mil/evaluation/metrics.py`](../src/scam_mil/evaluation/metrics.py) | Clarified `compute_tier2_deletion_faithfulness` docstring accurately AND implemented `compute_true_text_deletion_faithfulness(...)` to genuinely excise top-$k$ word spans and re-score with the model. |
| **7. Missing realistic ASR noise simulation** | [`src/scam_mil/data/asr_noise.py`](../src/scam_mil/data/asr_noise.py) + `dataset.py` | Implemented `apply_asr_noise` (lowercase, punctuation stripping, telephony homophone substitutions, deletions, filler insertions) and wired optional `asr_noise_prob` / `asr_wer` training augmentation. |
| **8. Unit test coverage for all audit fixes** | [`tests/test_audit_fixes.py`](../tests/test_audit_fixes.py) | Added 4 unit tests verifying ASR noise determinism, exact 50-word benchmark windows, without-replacement stitching uniqueness, and true causal text-deletion drop. |

### Commands to Re-Run on RTX 3070 GPU (Week 8–9)
```bash
# 1. Verify full test suite (27 tests)
uv run pytest -v

# 2. Run pooling ablation (LSE vs topk vs max) with deduplicated train split
uv run scam-mil sweep --config configs/default.yaml --mode pooling

# 3. Run 4-fold Leave-One-Scam-Type-Out generalization sweep
uv run scam-mil sweep --config configs/default.yaml --mode loto

# 4. Re-export ONNX with true 50-word latency benchmarking & CPU logging
uv run scam-mil export-onnx --checkpoint runs/default_x50/best_window_model --quantize-int8

# 5. Re-run 11-variant window comparison with per-X validation threshold calibration
uv run scam-mil compare-windows --checkpoint runs/default_x50/best_window_model --window-sizes "15,25,35,50,65,80,100"
```

---

## 5. Complete Q&A Defense Playbook (18 Anticipated Audience Questions)

### A. Lecturer Questions (Rubric, Scope, Feasibility)

**Q1. Why did you drop Android UI, Hebrew, Episodic Memory, and 5 of 6 datasets from your proposal?**
- *Winning Answer:* "Our original proposal was honestly over-scoped for a single semester. Early in implementation we discovered that window-level scam supervision doesn't exist in public corpora, so solving Stage 1 properly required building an entire MIL framework, evaluation suite, and baselines. Rather than shipping a flashy Android/UI prototype with weak ML rigor, we deliberately descoped UI, Hebrew, and Episodic Memory to focus on core ML validity: Stage-1 MIL, honest baselines, OOD/LOTO generalization, ASR noise stress tests, and a Stage 2/3 verification cascade."

**Q2. What is actually novel here compared to Ilse et al. (2018) and Angelidis & Lapata (2018)?**
- *Winning Answer:* "We do not claim to invent MIL or LogSumExp pooling. Our contribution is adapting instance-space MIL specifically for **real-time streaming phone-scam localization** where the pooling layer is completely discarded at deployment (unlike Attention-MIL which needs full-bag softmax normalization), paired with **benign-in-benign spliced negative controls** to prevent seam-shortcut cheating, and a **3-tier localization + base-rate risk evaluation** tailored to local telephony."

**Q3. Can you realistically finish Weeks 8–12 as a solo developer?**
- *Winning Answer:* "Yes, because the heavy infrastructure is already built and tested: `sweep --mode pooling`, `sweep --mode loto`, `asr_noise.py`, and `export_onnx.py` are already coded. Weeks 8–10 are largely executing and analyzing experiments on our RTX 3070. For Week 11 (Stage 2/3 cascade), we explicitly built in a fallback: if a local 8B LLM exceeds latency/VRAM budgets alongside Whisper, we drop to a 3B quantized LLM or a Qdrant BGE-M3 RAG-only verifier, guaranteeing a rock-solid, reproducible final submission."

---

### B. AI Researcher Questions (Science, Generalization, Bias)

**Q4. Doesn't hitting `1.000` Val PR-AUC on Epoch 1 — and TF-IDF hitting `0.993` WinAUC — mean `BothBosu/scam-dialogue` is too easy?**
- *Winning Answer:* "Yes — and we explicitly call that out on Slides 5 and 7! Our EDA exposed why: it's Llama-3-70B synthetic English with a 3.8× length gap, placeholder words like `'xyz'` and `'john'`, and clean scenario vocabularies. That echoes Shen et al. (AAAI 2025), where classical models hit ~1.00 on static corpora but collapsed to `0.26 F1` on adaptive scripts. Even on this easy benchmark, MIL suppressed benign-control noise 15× harder than TF-IDF (`140×` vs `10.1×` SNR) — and this exact finding is why OOD multi-corpus evaluation (`menaattia`, `Fraud_Call_Detection`) and real robocall transcripts are our top Phase-2 priority."

**Q5. Isn't evaluating localization on synthetic `45–110w` splices circular when you also trained on `45–110w` splices?**
- *Winning Answer:* "Partially yes, and we acknowledge that explicitly on Slide 12. While train/val/test dialogues are strictly split-isolated (zero dialogue overlap), the splice length distribution (`45–110w`) matches training augmentation — which also explains why `X=80` maximizes IoU. Our benign-in-benign controls rule out pure seam cheating (`0.31%` FPR), and in Phase 2 we will test out-of-distribution needle lengths (`20–35w`, `150w`) plus organic un-spliced real call corpora."

**Q6. What happens at realistic real-world scam prevalence (1–2%) instead of 50/50?**
- *Winning Answer:* "Slide 13 Panel B computes this directly via Bayes' rule: at 1% scam prevalence, our `1.9%` call FPR at `X=50` drops alert precision to ~35% (nearly 2 false alarms per true scam), which would cause senior alert fatigue. That's the exact quantitative reason Stage 1 should be a fast-path filter that escalates borderline spikes (`p ∈ [0.35, 0.75]`) to a Stage 2/3 RAG+LLM verifier, targeting ≤0.2% cascade FPR (>83% precision even at 1% prevalence)."

**Q7. Why did you remove Slide 10's "Causal Deletion Faithfulness" claim from the main deck?**
- *Winning Answer:* "Because during our self-audit we realized that dropping probabilities from independently scored windows measures **localized score concentration/sparsity**, not true causal text perturbation. We clarified the metric docstring and implemented `compute_true_text_deletion_faithfulness` in `metrics.py` that actually excises the flagged spoken words from the transcript and re-runs the model."

---

### C. Technical Expert Questions (Implementation, Benchmarks, Deployment)

**Q8. Why was `9.24 ms` benchmarked on an 11-word greeting, and what about Whisper STT latency?**
- *Winning Answer:* "We caught that exact bug during our midterm audit: `export_onnx.py` timed `DEFAULT_PARITY_WINDOWS[0]` (11 spoken words) and excluded Whisper STT. We already patched `export_onnx.py` with `build_length_matched_benchmark_windows(window_size=50)` and CPU hardware logging so our Week-8 GPU/CPU re-export measures true 50-word chunks. For full end-to-end latency, we budget ~3s audio buffering + Whisper tiny/base chunk latency + Stage 1 window scoring, which still fits well inside our 20-second target (~16s speech lag + <2s compute)."

**Q9. Why did ONNX INT8 score higher (`0.9936` WinAUC, `0` FP) than PyTorch BF16 (`0.9830` WinAUC, `3` FP)?**
- *Winning Answer:* "That surprised us too — quantization shouldn't normally gain +1% WinAUC. We verified `max_token_length` auto-scaled to 156 in `WindowingConfig`, so it's not truncation mismatch; it's either slight INT8 logit shifts flipping the 3 borderline telemarketing calls near `0.583` or a benchmark-seed discrepancy. Auditing full-test logit parity between INT8 and BF16 is Item #1 in our Week-8 checklist."

**Q10. Why did `x50_eval_x15` have 43 FPs despite `0.9995` Bag ROC-AUC?**
- *Winning Answer:* "Because the original `window_benchmark.py` reused `X=50`'s calibrated threshold (`0.5827`) for every runtime `X`. At `X=15`, calls are sliced into 37 short windows instead of 10, so taking `max` over 3.7× more noisy windows pushes benign maxima above `0.5827` even though ranking (`0.9995` AUC) is intact. We've now upgraded `window_benchmark.py` with `recalibrate_on_val=True` so every `X` calibrates its threshold on validation."

**Q11. Why did `X=25` and `X=80` only train for 4 epochs vs. 8 for `X=50`?**
- *Winning Answer:* "Those two dedicated runs were initial 4-epoch probes on our 8 GB laptop GPU to check fast convergence (`X=80` already peaked near `0.988` val WinAUC by Epoch 3–4). We state that transparently on Slide 10 and will run equal 8-epoch budgets in Week 8 before making final claims about `X=50→80` beating dedicated `X=80`."

**Q12. Why didn't you show `LSE` vs `max` vs `topk` pooling ablations yet?**
- *Winning Answer:* "The pooling strategies (`lse`, `topk`, `max`, `noisy_or`) and `scam-mil sweep --mode pooling` are fully implemented and unit-tested (`tests/test_pooling_and_losses.py`), and running the full GPU sweep on the deduplicated dataset is scheduled first thing in Week 8."

**Q13. Why does `X=80/100` miss 11–13% of stitched needles when unstitched recall is 100%?**
- *Winning Answer:* "Because in an unstitched ~250w scam call, almost every turn after the greeting is part of the scam, so a wide window sees pure scam text. In a realistic stitched call where a 45–60w scam pitch sits inside benign conversation, an 80–100w window mixes 40–50 benign words with the scam pitch, diluting the logit below threshold. That's a real operational finding showing why `X=50` is safer than `X=80/100` for live streaming."

**Q14. What about Raw-ASR vs. real noisy Whisper transcripts?**
- *Winning Answer:* "Our current `Raw-ASR` evaluation (`0.9938` F1) only strips `caller:`/`receiver:` speaker tags — the text still has clean capitalization, punctuation, and 0% WER. To bridge that gap, we built `src/scam_mil/data/asr_noise.py` (lowercase, punctuation removal, telephony homophone substitutions, word drops, filler insertions) and already benchmarked our baselines at 10–20% WER. In Week 10 we will evaluate and noise-augment our DeBERTa MIL model on both simulated WER and real Whisper transcripts from `wspr-ncsu/robocall`."

---

### D. Fellow Student Questions (Intuition & Design Choices)

**Q15. Explain MIL intuitively — how can the model know *which* window is the scam without window labels?**
- *Winning Answer:* "Think of a call as a box of 10 overlapping 50-word chunks. For a benign call, we know *every single chunk* is safe — so our negative-bag loss pushes all benign greetings and everyday phrases to 0. For a scam call, we know *at least one chunk* contains fraud — and since greetings already get pushed to 0 by benign calls and our light sparsity penalty, the model can only satisfy the bag loss by pushing the actual coercive pitch chunk up toward 1."

**Q16. Why `DeBERTa-v3-small` instead of a tiny model like DistilBERT or running a local LLM directly?**
- *Winning Answer:* "DeBERTa-v3-small uses disentangled relative attention and ELECTRA-style RTD pretraining, giving strong pragmatic intent understanding (like distinguishing *'Is this a scam?'* from actual coercion) at just 164 MB in INT8. Running an 8B local LLM continuously every 20 words (~8 seconds) would burn battery and lag behind live speech; instead, DeBERTa screens continuously in milliseconds and only wakes the LLM on borderline spikes."

**Q17. What stops VoiceGuard from spamming alerts every 8 seconds once a scam starts?**
- *Winning Answer:* "Our `StreamingScamDetector` uses a hysteresis state machine (`streaming.py`): it alerts immediately if `p_t ≥ 0.60`, or after `2` consecutive windows `≥ 0.44` (filtering single-window glitches), and then enforces a `cooldown` of 2 windows (~16 seconds) before another alert can fire — you can see that throttling cleanly on Slide 14's streaming pulse."

**Q18. Why did `test #263` get flagged if its label is benign?**
- *Winning Answer:* "Because `BothBosu/scam-dialogue` was generated by Llama-3-70B, and occasionally the LLM blurred the line between pushy `telemarketing` and tech-support scams — in `#263`, the caller literally talks about tracking malware and nervously stalls when asked who they represent. Catching that in EDA taught us not to treat synthetic labels as infallible ground truth."
