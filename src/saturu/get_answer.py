import pickle
import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
from tensorflow import keras

# Paths from this file, so the server works from any folder.
AI_DIR = Path(__file__).resolve().parents[2] / "ai"
sys.path.append(str(AI_DIR / "ipynb"))  # for calculator.py

class TokenAndPosition(keras.layers.Layer):
    def __init__(self, vocab_size, max_len, d_model, **kwargs):
        super().__init__(**kwargs)
        self.token_emb = keras.layers.Embedding(vocab_size, d_model)
        self.pos_emb = keras.layers.Embedding(max_len, d_model)

    def call(self, x):
        return self.token_emb(x) + self.pos_emb(tf.range(tf.shape(x)[1]))

class TransformerBlock(keras.layers.Layer):
    def __init__(self, d_model, num_heads, ff_dim, dropout=0.1, **kwargs):
        super().__init__(**kwargs)
        self.norm1 = keras.layers.LayerNormalization()
        self.att = keras.layers.MultiHeadAttention(num_heads, d_model // num_heads)
        self.drop1 = keras.layers.Dropout(dropout)
        self.norm2 = keras.layers.LayerNormalization()
        self.ff1 = keras.layers.Dense(ff_dim, activation="gelu")
        self.ff2 = keras.layers.Dense(d_model)
        self.drop2 = keras.layers.Dropout(dropout)

    def call(self, x):
        x = x + self.drop1(self.att(self.norm1(x), self.norm1(x), use_causal_mask=True))
        return x + self.drop2(self.ff2(self.ff1(self.norm2(x))))

def answer(model, question):
    to_num = tok["char_to_num"]
    to_char = {n: c for c, n in to_num.items()}
    max_len = model.layers[1].pos_emb.input_dim
    ids = [to_num[c] for c in question + "|" if c in to_num]
    text = ""
    while len(ids) < max_len:
        x = np.zeros((1, max_len), dtype="int32")
        x[0, :len(ids)] = ids
        next_id = int(np.argmax(model(x, training=False)[0, len(ids) - 1]))
        if to_char.get(next_id, "~") == "~":
            break
        ids.append(next_id)
        text += to_char[next_id]
    return text

######################################################################################################################################################## 

model_router = keras.models.load_model(
    AI_DIR / "models/router_char_dense.keras",
    custom_objects={"TokenAndPosition": TokenAndPosition, "TransformerBlock": TransformerBlock},
    compile=False,
)

import re

SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
ANGKA = re.compile(r"(?<!\^)(?<!\d)\d+(\.\d+)?")

def cleaning(s):
    s = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+", lambda m: "^" + m.group().translate(SUP), s)
    s = s.lower()
    for a, b in [("≥", ">="), ("≤", "<="), ("×", "*"), ("·", "*"), ("÷", "/"),
                 ("√", "sqrt "), ("π", " pi "), ("°", " degrees"), ("~", " similar ")]:
        s = s.replace(a, b)
    s = ANGKA.sub(" 0 ", s)
    s = re.sub(r"([^a-z0-9\s])", r" \1 ", s)
    return re.sub(r"\s+", " ", s).strip()

with open(AI_DIR / "pickle/router_char_tfidf.pkl", "rb") as f:
    saved = pickle.load(f)
with open(AI_DIR / "pickle/router_tfidf.pkl", "rb") as f:
    topics = pickle.load(f)["topics"]

tfidf_char = keras.layers.TextVectorization(
    max_tokens=30000, ngrams=(3, 4, 5), output_mode="tf_idf", pad_to_max_tokens=True,
    standardize=None, split="character",
    vocabulary=saved["vocab"], idf_weights=saved["idf"])

def route(question):
    x = tfidf_char(tf.constant([cleaning(question)]))
    probs = model_router(x, training=False).numpy()[0]
    return topics[probs.argmax()]

######################################################################################################################################################## 

model_functions = keras.models.load_model(
    AI_DIR / "models/expert_functions.keras",
    custom_objects={"TokenAndPosition": TokenAndPosition, "TransformerBlock": TransformerBlock},
    compile=False,
)

model_linear_equations = keras.models.load_model(
    AI_DIR / "models/expert_linear_equations_v3.keras",
    custom_objects={"TokenAndPosition": TokenAndPosition, "TransformerBlock": TransformerBlock},
    compile=False,
)

model_linear_inequalities = keras.models.load_model(
    AI_DIR / "models/expert_linear_inequalities.keras",
    custom_objects={"TokenAndPosition": TokenAndPosition, "TransformerBlock": TransformerBlock},
    compile=False,
)

model_slope_and_lines = keras.models.load_model(
    AI_DIR / "models/expert_slope_and_lines.keras",
    custom_objects={"TokenAndPosition": TokenAndPosition, "TransformerBlock": TransformerBlock},
    compile=False,
)

model_systems_of_equations = keras.models.load_model(
    AI_DIR / "models/expert_systems_of_equations.keras",
    custom_objects={"TokenAndPosition": TokenAndPosition, "TransformerBlock": TransformerBlock},
    compile=False,
)

from calculator import koreksi

# Compiled once per expert: the same result as model(x), many times faster.
predictors = {
    m: tf.function(lambda x, m=m: m(x, training=False))
    for m in (model_functions, model_linear_equations, model_linear_inequalities,
              model_slope_and_lines, model_systems_of_equations)
}

def answer_calc(model, tok, question):
    to_num = tok["char_to_num"]
    to_char = {n: c for c, n in to_num.items()}
    max_len = model.layers[1].pos_emb.input_dim
    ids = [to_num[c] for c in question + "|" if c in to_num]
    text = ""
    while len(ids) < max_len:
        x = np.zeros((1, max_len), dtype="int32")
        x[0, :len(ids)] = ids
        next_id = int(np.argmax(predictors[model](x)[0, len(ids) - 1]))
        if to_char.get(next_id, "~") == "~":
            break
        ids.append(next_id)
        text += to_char[next_id]
        fixed = koreksi(text)
        if fixed is not None:
            text = fixed
            ids = [to_num[c] for c in question + "|" + text if c in to_num]
    return text

with open(AI_DIR / "pickle/expert_functions_tokenizer.pkl", "rb") as f:
    tok_functions = pickle.load(f)

with open(AI_DIR / "pickle/expert_linear_equations_tokenizer.pkl", "rb") as f:
    tok_linear_equations = pickle.load(f)

with open(AI_DIR / "pickle/expert_linear_inequalities_tokenizer.pkl", "rb") as f:
    tok_linear_inequalities = pickle.load(f)

with open(AI_DIR / "pickle/expert_slope_and_lines_tokenizer.pkl", "rb") as f:
    tok_slope_and_lines = pickle.load(f)

with open(AI_DIR / "pickle/expert_systems_of_equations_tokenizer.pkl", "rb") as f:
    tok_systems_of_equations = pickle.load(f)

######################################################################################################################################################## 

def full_answer(question):
    matery = route(question)
    if matery == "Functions":
        answer = answer_calc(model_functions, tok_functions, question)
        return matery, answer
    elif matery == "Linear equations":
        answer = answer_calc(model_linear_equations, tok_linear_equations, question)
        return matery, answer
    elif matery == "Linear inequalities":
        answer = answer_calc(model_linear_inequalities, tok_linear_inequalities, question)
        return matery, answer
    elif matery == "Slope and lines":
        answer = answer_calc(model_slope_and_lines, tok_slope_and_lines, question)
        return matery, answer
    elif matery == "Systems of equations":
        answer = answer_calc(model_systems_of_equations, tok_systems_of_equations, question)
        return matery, answer