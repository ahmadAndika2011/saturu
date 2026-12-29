"""Turns an expert explanation into techniques the student solves one by one.

The number of techniques depends on the question: one for every calculation
in the explanation, plus a last one when the final answer still has to be
written (for example "x < 12" after calculating 12).
"""
import json
import os
import re
import uuid
from fractions import Fraction
from urllib.request import Request, urlopen

QWEN_URL = os.getenv("QWEN_URL", "http://127.0.0.1:11434/v1/chat/completions")
QWEN_MODEL = os.getenv("QWEN_MODEL", "qwen2.5-coder:1.5b")
MAX_TRIES = 3

NUM = r"\(*-?\d+(?:\.\d+)?\)*"
# "30 + 18 = 48": the group is the result the student has to find.
CALC = re.compile(rf"{NUM}(?:\s*[-+*/]\s*{NUM})+\s*[=<>≤≥]\s*(-?\d+(?:\.\d+)?(?:/\d+)?)")

# Longest phrases first.
SIGN_WORDS = [("less than or equal to", "<="), ("greater than or equal to", ">="),
              ("more than or equal to", ">="), ("no more than", "<="), ("no less than", ">="),
              ("at most", "<="), ("at least", ">="), ("less than", "<"),
              ("greater than", ">"), ("more than", ">")]

sessions = {}


def calculations(sentence):
    """Calculations between numbers only, not parts of an equation like 2x - 3 * 4."""
    found = []
    for m in CALC.finditer(sentence):
        before = sentence[:m.start()]
        if before[-1:].isalnum() or before[-1:] == "^" or before.rstrip()[-1:] in ("+", "-", "*", "/"):
            continue
        found.append(m)
    return found


def build_steps(explanation):
    """Return [(technique, expected answer), ...] without showing the answers."""
    body, _, final = explanation.rpartition("Answer:")
    if not body:
        body, final = explanation, ""
    final = final.strip().rstrip(".")

    steps, context = [], []
    for sentence in re.split(r"(?<=\.)\s+", body.strip()):
        found = calculations(sentence)
        if not found:
            context.append(sentence)
            continue
        start, end = found[-1].span(1)
        context.append(sentence[:start] + "?" + sentence[end:])
        steps.append((" ".join(context), found[-1].group(1)))
        context = []

    if final and (not steps or normalize(steps[-1][1]) != normalize(final)):
        rest = " ".join(context)
        rest = re.sub(rf"(?<![\w./-]){re.escape(final)}(?![\w/]|\.\d)", "?", rest)
        steps.append((f"{rest} Now write the final answer to the question.".strip(), final))
    return steps


def normalize(text):
    text = text.lower().replace("≤", "<=").replace("≥", ">=")
    return re.sub(r"[\s,$]", "", text).rstrip(".")


def number(text):
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        return None


def inequality(text):
    """Read "x <= 8", "8 >= x" or "x is at most 8" the same way. None if it is not one."""
    text = text.lower()
    for words, sign in SIGN_WORDS:
        text = text.replace(words, sign)
    text = normalize(re.sub(r"\bis\b", "", text)).replace("=<", "<=").replace("=>", ">=")
    parts = re.split(r"(<=|>=|<|>)", text)
    if len(parts) not in (3, 5):
        return None
    found = set()
    for left, sign, right in zip(parts[::2], parts[1::2], parts[2::2]):
        if number(left) is not None:  # 8 >= x is x <= 8
            left, sign, right = right, sign.translate(str.maketrans("<>", "><")), left
        if not re.fullmatch("[a-z]", left) or number(right) is None:
            return None
        found.add((left, sign, number(right)))
    return found


def qwen_says_same(expected, given):
    body = {
        "model": QWEN_MODEL,
        "temperature": 0,
        "max_tokens": 5,
        "messages": [
            {"role": "system", "content": "You compare a student's math answer with the correct "
                                          "answer. Reply only YES if they mean the same, else NO."},
            {"role": "user", "content": f"Correct answer: {expected}\nStudent answer: {given}"},
        ],
    }
    request = Request(QWEN_URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=60) as response:
            reply = json.load(response)["choices"][0]["message"]["content"]
    except (OSError, ValueError, KeyError, IndexError):
        return False  # Qwen is not running: only exact answers count.
    return reply.strip().upper().startswith("YES")


def is_same(expected, given):
    expected_text, given_text = normalize(expected), normalize(given)
    if expected_text == given_text:
        return True
    # Inequalities are compared here: Qwen mixes up < and <=.
    expected_range = inequality(expected)
    if expected_range is not None:
        return inequality(given) == expected_range
    expected_number = number(expected_text)
    if expected_number is not None:
        # "x = 4" means 4. Numbers are compared exactly, a small model can get them wrong.
        given_number = number(re.sub(r"^[a-z]=", "", given_text))
        if given_number is not None:
            return given_number == expected_number
    return qwen_says_same(expected, given)


def current(session_id):
    session = sessions[session_id]
    return {
        "id": session_id,
        "topic": session["topic"],
        "step": session["index"] + 1,
        "total": len(session["steps"]),
        "technique": session["steps"][session["index"]][0],
    }


def start(topic, explanation):
    steps = build_steps(explanation)
    if not steps:
        return None
    if len(sessions) >= 500:  # forget the oldest question
        sessions.pop(next(iter(sessions)))
    session_id = uuid.uuid4().hex
    sessions[session_id] = {"topic": topic, "steps": steps, "index": 0, "tries": 0}
    return current(session_id)


def check(session_id, given):
    """Compare the student's answer with the current technique's answer."""
    session = sessions[session_id]
    expected = session["steps"][session["index"]][1]
    correct = is_same(expected, given)
    if not correct:
        session["tries"] += 1
        if session["tries"] < MAX_TRIES:
            return {"correct": False, "done": False}

    result = {"correct": correct, "done": False, "answer": expected}
    session["index"] += 1
    session["tries"] = 0
    if session["index"] == len(session["steps"]):
        sessions.pop(session_id)
        result["done"] = True
    else:
        result["next"] = current(session_id)
    return result
