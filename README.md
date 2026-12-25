<div align="center">

<img src="assets/logo.png" alt="vlm-microscopy-eval logo" width="92" />

<h1>vlm-microscopy-eval</h1>

<p><strong>Baseline evaluation of a local small Vision-Language Model (<code>qwen3.5:4b</code>) on stained malaria blood-smear cells.</strong></p>

<p>
  <img src="https://img.shields.io/badge/Python-3.15.3-3776AB?logo=python&logoColor=white" alt="Python 3.15.3" />
  <img src="https://img.shields.io/badge/Ollama-0.6.5-000000?logo=ollama&logoColor=white" alt="Ollama 0.6.5" />
  <img src="https://img.shields.io/badge/Model-qwen3.5%3A4b-6366F1" alt="Model qwen3.5:4b" />
  <img src="https://img.shields.io/badge/Quantization-Q4__K__M-475569" alt="Quantization Q4_K_M" />
</p>
<p>
  <img src="https://img.shields.io/badge/Dataset-dpdl--benchmark%2Fmalaria-FFD21E?logo=huggingface&logoColor=black" alt="Dataset dpdl-benchmark/malaria" />
  <img src="https://img.shields.io/badge/Calls-24%20(n%3D8%20cells)-10B981" alt="24 calls across 8 cells" />
  <img src="https://img.shields.io/badge/Windows-local%20offline-0078D6" alt="Windows local offline" />
</p>

</div>

---

## What is vlm-microscopy-eval?

`vlm-microscopy-eval` is a reproducible, single-evening baseline testing whether an off-the-shelf 4B-class open Vision-Language Model running locally via Ollama can handle the core tasks of a VLM-assisted microscope: **visual description**, **inclusion localization/counting**, **diagnostic classification**, and **real-time latency**.

Rather than building a UI wrapper or assuming a general-purpose VLM works on microscopy out of the box, this repository logs every raw model response and timing across 8 balanced single-cell blood-smear cutouts (4 Parasitized, 4 Uninfected) to surface concrete failure modes before fine-tuning or pipeline design.

<p align="center">
  <img src="assets/stats_banner.png" alt="Key evaluation metrics: 4/8 diagnosis accuracy, 0/4 parasitized recall, 4/4 spot detection, 16.6s mean latency, 24 local VLM calls" width="100%" />
</p>

## Benchmark

> All 24 inferences (8 images × 3 fixed prompts) ran locally with `think=False` and completed with zero runtime errors. Latency was recorded per call with `time.perf_counter()`, and raw responses are preserved untouched in [`results.csv`](results.csv).

### Setup

| Component | Configuration |
| :--- | :--- |
| **Model** | `qwen3.5:4b` (4.2B params, `Q4_K_M`, 333.51M CLIP projector, 3.3 GB, Apache-2.0) |
| **Runtime** | Ollama (`ollama` Python client `0.6.5`) on `http://127.0.0.1:11434`, `think=False` |
| **Dataset** | `dpdl-benchmark/malaria` (Hugging Face) — 8 sampled single-cell cutouts (`label0_*` Parasitized, `label1_*` Uninfected; mostly 81–116 px wide) |
| **Prompts** | 3 fixed prompts per image: `description`, `annotation`, and `diagnosis` |
| **Environment** | Windows · Python 3.15.3 · Lenovo ThinkBook G8 IAL (Core Ultra 7, 8 GB RAM, local inference) |

### Per-Image Results

| Image | Ground Truth | `description` (spot noted?) | `annotation` (count / location) | `diagnosis` (confidence) | Total Time |
| :--- | :--- | :--- | :--- | :--- | ---: |
| `label0_01.jpg` | Parasitized | Yes — top-edge purple inclusion *(guessed Leishmania)* | `3` *(no location)* | **Uninfected** (High) | 46.80 s |
| `label0_02.jpg` | Parasitized | Yes — lower-left purple inclusion *(called nucleus/vesicle)* | `1` — lower-left ring/oval | **Uninfected** (Medium) | 45.18 s |
| `label0_03.jpg` | Parasitized | Yes — lower-left dark purple dot *(called Howell-Jolly body)* | `0` | **Uninfected** (High) | 43.22 s |
| `label0_04.jpg` | Parasitized | Yes — 2 purple inclusions *(called nuclei/nucleoli)* | `2` — left side *(ended `**left**`)* | **Uninfected** (High) | 39.64 s |
| `label1_01.jpg` | Uninfected | No inclusions described | `1` — `[center]` *(false positive)* | Uninfected (High) | 36.37 s |
| `label1_02.jpg` | Uninfected | Hallucinated *"red-orange inclusions"* | `0` | Uninfected (High) | 77.39 s |
| `label1_03.jpg` | Uninfected | No inclusions described | `Zero` | Uninfected (High) | 73.44 s |
| `label1_04.jpg` | Uninfected | No inclusions described | `0` | Uninfected (Medium) | 35.67 s |

<p align="center">
  <img src="assets/eval_summary.png" alt="Diagnosis Confusion Matrix and Latency Distribution across prompt types" width="100%" />
</p>

### Key Findings

**What worked**
- **Raw visual spot detection (4/4):** In open-ended `description` prompts, `qwen3.5:4b` noticed the purple-stained inclusions on all 4 parasitized cells and accurately localized the lower-left ring (`label0_02.jpg`) and pair of left-side dots (`label0_04.jpg`) under `annotation`.
- **Clean negative baseline in `annotation` (3/4):** Returned `0`/`Zero` on 3 of 4 uninfected cells and consistently identified Giemsa/Wright staining color tones.

**What failed**
- **Majority-class collapse (0/4 Parasitized recall):** On `diagnosis`, the model predicted `Uninfected` for all **8/8** images (50.0% overall accuracy, **0.0% sensitivity**, 100.0% specificity). Worse, **3 of the 4 missed infections** carried **High** confidence.
- **Cross-prompt self-contradiction:** On every parasitized image, the model spotted the purple inclusions during `description` (and often `annotation`), then claimed the same cell was *"uniform"* with *"no visible signs"* of infection seconds later during `diagnosis`.
- **Biology & clinical hallucinations:** Mature human red blood cells lack nuclei, yet the model repeatedly labeled parasite dots as *"nuclei"*, misclassified `label0_03.jpg` as a *Howell-Jolly body* suggesting *splenic dysfunction*, suggested *Leishmania* on `label0_01.jpg`, and invented *"red-orange inclusions"* on `label1_02.jpg`.
- **Unstructured output drift:** `annotation` mixed bare integers (`3`, `0`), words (`Zero`), literal brackets (`[center]`), and an abrupt ending (`Therefore, my final answer is: **left**`).
- **Not real-time on 8 GB CPU-class hardware:** Total runtime was **397.71 s (6.63 min)** across 24 calls — mean **16.57 s**, median **15.04 s** (range **3.04–45.87 s**; std **10.85 s**). Averaged per prompt: `annotation` **6.96 s**, `description` **20.82 s**, `diagnosis` **21.93 s** (**49.71 s** average for all 3 prompts on one image).

### Perception Win vs. Diagnostic Failure (`label0_04.jpg`)

> **Ground truth:** `Parasitized` (2 distinct purple chromatin dots on the left side)
>
> **`annotation` (7.62 s) — perceived accurately:**
> *"I can see 2 distinct purple-stained spots inside the cell. They are located on the left side of the image, one slightly above the other. Therefore, my final answer is: **left**"*
>
> **`diagnosis` (18.73 s) — contradicted itself with High confidence:**
> *"**Classification:** Uninfected ... The cell exhibits a uniform pink coloration with no visible dark purple inclusions (such as ring forms)... **Confidence:** High"*

## Reproduce

1. Ensure Ollama is running locally with `qwen3.5:4b` pulled.
   > **Windows note:** Because `OLLAMA_HOST=0.0.0.0:11434` breaks Python's default loopback lookup, `run_eval.py` connects explicitly to `http://127.0.0.1:11434`.
2. Download 8 balanced single-cell images from [`dpdl-benchmark/malaria`](https://huggingface.co/datasets/dpdl-benchmark/malaria) into `images/` as `label0_01.jpg`–`label0_04.jpg` (Parasitized) and `label1_01.jpg`–`label1_04.jpg` (Uninfected).
3. Install `ollama` inside a virtual environment and run:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install --no-cache-dir -r requirements.txt
.\.venv\Scripts\python run_eval.py
```
