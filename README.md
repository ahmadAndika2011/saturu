# Saturu

[Bahasa Indonesia](README.id.md)

An AI tutor that explains every step of an SAT math problem, not just the answer.

Built for **Cosmo Hacks 2026** (Tech for Student & Community Life). Division: TODO

## What it does

Saturu takes an SAT math problem written as an open-ended question (no answer choices) and explains how to solve it, step by step, until it reaches the final answer.

All models are small neural networks trained from scratch with Keras. No external AI API and no pretrained model is used. Training and inference run locally on an NVIDIA Jetson Orin Nano.

## How it works

```
question ──► cleaning ──► router (which topic?) ──► expert model for that topic ──► step-by-step explanation
```

1. **Router** (done): reads the question and picks the SAT math topic it belongs to.
2. **Expert models** (in progress): one model per topic that writes the explanation. Five topics are trained so far (see the table of topic status below).
3. **App** (planned): a web page where students type a question.

### The 15 topics

| Algebra | Advanced math | Problem solving & data | Geometry |
|---|---|---|---|
| Linear equations | Functions | Ratios and rates | Geometry: angles |
| Linear inequalities | Quadratics | Percent | Geometry: similar triangles |
| Systems of equations | | Statistics | Geometry: area and perimeter |
| Slope and lines | | Probability | Geometry: circles |
| | | | Geometry: right triangles |

### Router

The saved router models and `master-data-v3.csv` still have 16 labels: the 15 topics above plus one that is no longer part of the project.

The router is an ensemble of two classifiers. Both use the same recipe (TF-IDF → Dense 128 → softmax, dropout, L2, label smoothing), but they read the question differently:

- **Word model**: TF-IDF of words and word pairs (20,000 tokens).
- **Character model**: TF-IDF of 3-5 character pieces (30,000 tokens). It still recognises patterns such as `f(`, `^2` or `%` in short or unusual sentences.

The final prediction is the average of the two models' probabilities.

Before training, every question is cleaned: lowercase, symbols such as `²`, `≥`, `√`, `π`, `°` are turned into text, and every number becomes `0` (except powers such as `^2`), so the router learns the wording of a topic and not specific numbers.

Results:

| Model | Test split (6,400 questions, unseen templates) | 200 fresh exam questions |
|---|---|---|
| Word | 98.27% | 188/200 (94%) |
| Character | 98.50% | 190/200 (95%) |
| **Ensemble** | 98.23% | **192/200 (96%)** |

The exam questions were written separately from the training data and never used for training.

### Expert models

Each topic has its own small character-level Transformer (4 blocks, 128 dimensions, about 850,000 parameters). It reads the question and writes the explanation one character at a time. While it writes, a small calculator (`ai/ipynb/calculator.py`) checks every finished calculation and corrects the number if it is wrong.

| Topic | Training data | Status | Score on fresh exam questions |
|---|---|---|---|
| Linear equations | 50,000 questions | trained | 160/200 (two exams: 83 and 77 out of 100) |
| Linear inequalities | 50,000 questions | trained | 86/100 (first version: 68) |
| Systems of equations | 50,000 questions | trained | 83/100 (first version: 36) |
| Slope and lines | 50,000 questions | trained | 93/100 (first version: 72) |
| Functions | 50,000 questions | trained | 91/100 |
| Quadratics | 31,008 rows without explanations | not trained yet | - |
| The other 9 topics | none yet | not started | - |

For linear inequalities, systems of equations and slope and lines, the data was improved using mistakes on the same exam, so those scores are a little optimistic.

`quadratics.csv` has only the columns `question`, `answer` and `subtype`. The notebook also needs `explanation` and `split`, so it cannot be trained from this file yet.

## Project structure

```
ai/
  datasets/
    master-data-v3.csv     router training data: 64,000 questions (question, topic, split)
    <topic>.csv            expert training data: 50,000 questions per trained topic
                           (question, explanation, answer, subtype, template_id, split)
    ujian/ujian_<topic>.csv  one exam of 100 questions per topic (question, answer, subtype)
  ipynb/
    router_training.ipynb  trains and evaluates the router
    <topic>.ipynb          trains and tests the expert model of one topic
    calculator.py          checks the arithmetic while an expert model writes
  models/
    router_dense.keras        word model
    router_char_dense.keras   character model
    expert_<topic>.keras      expert model of one topic (linear equations: expert_linear_equations_v3.keras)
  pickle/
    router_tfidf.pkl          word TF-IDF vocabulary + IDF weights + topic list
    router_char_tfidf.pkl     character TF-IDF vocabulary + IDF weights
    expert_<topic>_tokenizer.pkl  character tokenizer of one expert model
src/saturu/                application code (in progress)
pyproject.toml, uv.lock    Python dependencies (uv)
```

The TF-IDF layers are stored in pickle files instead of inside the `.keras` files, because Keras 3 cannot reload a `TextVectorization` layer in `tf_idf` mode with n-grams. The notebook (section 7) shows how to rebuild them.

## Getting started

```bash
git clone https://github.com/ahmadAndika2011/saturu.git
cd saturu
uv sync
```

Open `ai/ipynb/router_training.ipynb` and run the cells from the top. Sections 5 and 6 train the models; section 7 loads the saved models and compares them.

To train an expert model, open its notebook (for example `ai/ipynb/linear_inequalities.ipynb`) and choose **Run All**. `<topic>` is `linear_equations`, `linear_inequalities`, `systems_of_equations`, `slope_and_lines` or `functions`. Run one notebook at a time and shut down its kernel before the next one, because the Jetson shares 8 GB of memory between CPU and GPU.

On a Jetson (aarch64), the TensorFlow from PyPI has no GPU support, so `pyproject.toml` skips it there. Install a TensorFlow wheel built for JetPack, then use `uv sync --inexact` so that wheel is not removed.

TODO: command to run the app

## Prior work disclosure

Before Cosmo Hacks I built a separate project (private repository `sat-explain-ai-mode`, started 2026-12-10): a model for multiple-choice SAT math questions, with a 50,000-question dataset, an LSTM and a small Transformer, and a web chat page.

Nothing in this repository was copied from that project. Everything here was built during the hackathon (from 2026-12-19):

- router dataset (`master-data-v3.csv`) and exam sets (`ujian/`)
- cleaning function, word and character router models and their ensemble
- expert datasets, exam sets, notebooks and calculator for the four Algebra topics and Functions; the Quadratics dataset, exam and notebook
- TODO: the other expert models and the app

## AI use disclosure

I used Claude (Anthropic) as an assistant during the hackathon:

- **Data**: Claude generated the router dataset (`master-data-v3.csv`) from question templates and wrote the exam question sets. Claude also generated the expert datasets for the four Algebra topics and Functions, their exams in `ai/datasets/ujian/`, and the Quadratics exam (`ujian_quadratics.csv`). The Quadratics training file (`quadratics.csv`) was added by me. TODO: state which tool was used to make it.
- **Code**: Claude explained each step and suggested code, which I wrote and ran myself in the notebook. For the expert models, I built the `linear_equations` notebook step by step with Claude's guidance; Claude then tidied it, made the notebooks for the other topics from it, and wrote `calculator.py`. Claude also helped clean up this repository and write this README.
- **Models**: all models were trained by me, from scratch, on my own Jetson. No AI API or pretrained model is used inside Saturu.

## License

TODO
