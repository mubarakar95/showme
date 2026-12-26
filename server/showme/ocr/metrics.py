"""Recognition metrics."""
from __future__ import annotations


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(pred: str, truth: str) -> float:
    """Character error rate: edits / length of the truth."""
    return edit_distance(pred, truth) / max(1, len(truth))


def norm(s: str) -> str:
    """Comparison form: no spaces, ';' and ' or ' equivalent, lower case
    (the maths parser is case-insensitive)."""
    return s.replace(" or ", ";").replace(" ", "").lower()
