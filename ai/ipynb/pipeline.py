"""Menyambungkan router dengan model ahli: soal -> materi -> penjelasan.

Jalankan dari folder ai/ipynb:  python pipeline.py "If f(x) = 3x + 5, what is f(4)?"
"""
import pickle
import re
import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
from tensorflow import keras
from keras import layers

from calculator import koreksi

AI = Path(__file__).resolve().parent.parent

# Materi yang model ahlinya sudah dilatih: nama dari router -> (file model, nama tokenizer)
EXPERTS = {
    "Linear equations": ("expert_linear_equations_v3", "linear_equations"),
    "Linear inequalities": ("expert_linear_inequalities", "linear_inequalities"),
    "Systems of equations": ("expert_systems_of_equations", "systems_of_equations"),
    "Slope and lines": ("expert_slope_and_lines", "slope_and_lines"),
    "Functions": ("expert_functions", "functions"),
}


# ---------- Router ----------
SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
ANGKA = re.compile(r"(?<!\^)(?<!\d)\d+(\.\d+)?")


def cleaning(s):
    """Harus sama persis dengan cleaning di router_training.ipynb."""
    s = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+", lambda m: "^" + m.group().translate(SUP), s)
    s = s.lower()
    for a, b in [("≥", ">="), ("≤", "<="), ("×", "*"), ("·", "*"), ("÷", "/"),
                 ("√", "sqrt "), ("π", " pi "), ("°", " degrees"), ("~", " similar ")]:
        s = s.replace(a, b)
    s = ANGKA.sub(" 0 ", s)
    s = re.sub(r"([^a-z0-9\s])", r" \1 ", s)
    return re.sub(r"\s+", " ", s).strip()


def load_pickle(name):
    with open(AI / "pickle" / name, "rb") as f:
        return pickle.load(f)


class Router:
    def __init__(self):
        word, char = load_pickle("router_tfidf.pkl"), load_pickle("router_char_tfidf.pkl")
        self.topics = word["topics"]
        self.tfidf_word = layers.TextVectorization(
            max_tokens=20000, ngrams=2, output_mode="tf_idf", pad_to_max_tokens=True,
            standardize=None, split="whitespace", vocabulary=word["vocab"], idf_weights=word["idf"])
        self.tfidf_char = layers.TextVectorization(
            max_tokens=30000, ngrams=(3, 4, 5), output_mode="tf_idf", pad_to_max_tokens=True,
            standardize=None, split="character", vocabulary=char["vocab"], idf_weights=char["idf"])
        self.model_word = keras.models.load_model(AI / "models" / "router_dense.keras", compile=False)
        self.model_char = keras.models.load_model(AI / "models" / "router_char_dense.keras", compile=False)

    def predict(self, question, choices=None):
        """Kembalikan (materi, keyakinan). choices: batasi pilihan ke materi ini saja."""
        x = tf.constant([cleaning(question)])
        p = (self.model_word(self.tfidf_word(x), training=False)
             + self.model_char(self.tfidf_char(x), training=False)).numpy()[0] / 2
        allowed = [i for i, topic in enumerate(self.topics) if choices is None or topic in choices]
        best = max(allowed, key=lambda i: p[i])
        return self.topics[best], float(p[best])


# ---------- Model ahli ----------
class TokenAndPosition(keras.layers.Layer):
    def __init__(self, vocab_size, max_len, d_model, **kwargs):
        super().__init__(**kwargs)
        self.token_emb = keras.layers.Embedding(vocab_size, d_model)
        self.pos_emb = keras.layers.Embedding(max_len, d_model)

    def call(self, x):
        position = tf.range(tf.shape(x)[1])
        return self.token_emb(x) + self.pos_emb(position)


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
        h = self.norm1(x)
        h = self.att(h, h, use_causal_mask=True)
        x = x + self.drop1(h)
        h = self.ff2(self.ff1(self.norm2(x)))
        return x + self.drop2(h)


class Expert:
    def __init__(self, model_name, tokenizer_name):
        token = load_pickle(f"expert_{tokenizer_name}_tokenizer.pkl")
        self.char_to_num = token["char_to_num"]
        # Dibuat ulang dari char_to_num: num_to_char di tokenizer functions tersimpan terbalik.
        self.num_to_char = {num: ch for ch, num in self.char_to_num.items()}
        self.model = keras.models.load_model(
            AI / "models" / f"{model_name}.keras", compile=False,
            custom_objects={"TokenAndPosition": TokenAndPosition, "TransformerBlock": TransformerBlock})
        assert self.model.output_shape[-1] == len(self.char_to_num) + 1, f"tokenizer {tokenizer_name} tidak cocok"
        position = next(l for l in self.model.layers if isinstance(l, TokenAndPosition))
        self.max_len = position.pos_emb.input_dim  # panjang teks maksimum saat training
        self.predict = tf.function(lambda x: self.model(x, training=False))

    def encode(self, text):
        return [self.char_to_num[c] for c in text if c in self.char_to_num]

    def decode(self, ids):
        return "".join(self.num_to_char.get(int(n), "") for n in ids)

    def explain(self, question):
        ids = self.encode(question + "|")
        start = len(ids)  # panjang bagian soal
        while len(ids) < self.max_len:
            x = np.zeros((1, self.max_len), dtype="int32")
            x[0, :len(ids)] = ids
            next_id = int(np.argmax(self.predict(x).numpy()[0, len(ids) - 1]))
            if next_id == self.char_to_num["~"]:
                break
            ids.append(next_id)
            fixed = koreksi(self.decode(ids[start:]))
            if fixed is not None:
                ids = ids[:start] + self.encode(fixed)
        return self.decode(ids[start:])


# ---------- Sambungan ----------
class Saturu:
    def __init__(self, only_available=False):
        """only_available=True: router hanya memilih materi yang modelnya sudah ada.
        Lebih sering benar untuk lima materi itu, tetapi soal materi lain ikut dijawab (salah)."""
        self.choices = list(EXPERTS) if only_available else None
        self.router = Router()
        self.experts = {}  # dimuat saat pertama kali dibutuhkan supaya hemat memori

    def solve(self, question):
        topic, confidence = self.router.predict(question, self.choices)
        result = {"topic": topic, "confidence": confidence, "explanation": None, "answer": None}
        if topic not in EXPERTS:
            return result
        if topic not in self.experts:
            self.experts[topic] = Expert(*EXPERTS[topic])
        text = self.experts[topic].explain(question)
        result["explanation"] = text
        result["answer"] = text.split("Answer:")[-1].strip().rstrip(".")
        return result


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "If f(x) = 3x + 5, what is f(4)?"
    r = Saturu().solve(question)
    print(f"Materi    : {r['topic']} ({r['confidence']:.0%})")
    print("Penjelasan:", r["explanation"] or "model ahli untuk materi ini belum tersedia")
