"""CRNN line reader: conv features -> BiLSTM -> CTC over CHARS.

Small on purpose (~1.1M parameters): it must train on a CPU and read a
line in a few milliseconds, so it can run every time new ink appears,
leaving the large vision model as a fallback.
"""
from __future__ import annotations

import torch
from torch import nn

from .data import CHARS, HEIGHT


def _block(cin, cout, pool):
    layers = [nn.Conv2d(cin, cout, 3, padding=1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True)]
    if pool:
        layers.append(nn.MaxPool2d(pool))
    return layers


class CRNN(nn.Module):
    def __init__(self, n_classes: int = len(CHARS) + 1, hidden: int = 128):
        super().__init__()
        assert HEIGHT == 32
        self.conv = nn.Sequential(
            *_block(1, 32, (2, 2)),      # 16 x W/2
            *_block(32, 64, (2, 2)),     # 8 x W/4
            *_block(64, 96, None),
            *_block(96, 96, (2, 1)),     # 4 x W/4
            *_block(96, 128, None),
            *_block(128, 128, (2, 1)),   # 2 x W/4
            nn.Conv2d(128, 192, (2, 1), bias=False), nn.BatchNorm2d(192), nn.ReLU(inplace=True),  # 1 x W/4
            nn.Dropout(0.1),
        )
        self.rnn = nn.LSTM(192, hidden, num_layers=2, bidirectional=True, batch_first=True, dropout=0.1)
        self.head = nn.Linear(2 * hidden, n_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x: (B, 1, 32, W) in [0, 1]. Returns log-probs (B, W/4, n_classes)."""
        f = self.conv(x).squeeze(2).transpose(1, 2)  # (B, T, 256)
        f, _ = self.rnn(f)
        return self.head(f).log_softmax(-1)


def greedy_decode(logp) -> list[tuple[list[int], list[float]]]:
    """Best path: collapse repeats, drop blanks. Returns ids and the
    probability of each emitted character (for confidence)."""
    import numpy as np

    lp = logp if isinstance(logp, np.ndarray) else logp.detach().cpu().numpy()
    out = []
    for seq in lp:
        best = seq.argmax(-1)
        probs = np.exp(seq.max(-1))
        ids, conf, prev = [], [], 0
        for t, k in enumerate(best):
            if k != prev and k != 0:
                ids.append(int(k))
                conf.append(float(probs[t]))
            prev = k
        out.append((ids, conf))
    return out
