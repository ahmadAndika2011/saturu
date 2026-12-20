# Saturu

An AI tutor that explains every step of an SAT math problem, not just the answer.

Built for **Cosmo Hacks 2026** (Tech for Student & Community Life). Division: TODO

## What it does
Saturu takes an SAT math problem written as an open-ended question (no answer choices) and explains how to solve it, step by step, until it reaches the final answer.

## Status
Work in progress. This README will be updated during the hackathon.

## Project structure
ai/
  datasets/   training and test data (CSV)
  ipynb/      training notebooks
  models/     trained models (.keras)
  pickle/     tokenizer and vocab files
src/          application code
pyproject.toml, uv.lock   Python dependencies (uv)

## Getting started
git clone https://github.com/ahmadAndika2011/saturu.git
cd saturu
uv sync
TODO: command to run the app

## Prior work disclosure
Before Cosmo Hacks, I built a multiple-choice version of an SAT model that only gave the final answer.
Files from before the hackathon:
- ai/datasets/master-data.csv
- ai/datasets/master-data-v2.csv
- ai/datasets/master-data-v3.csv

Built during the hackathon (from Dec 19, 2026):
- open-ended (essay) dataset
- step-by-step explanation model
- TODO: other new parts

## AI use disclosure
TODO: tools used and what for (for example, AI assistants for help with code or writing).

## License
TODO# saturu
