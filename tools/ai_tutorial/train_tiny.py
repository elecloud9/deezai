# train_tiny.py - train a tiny neural network from scratch to spot suspicious web log lines (made-up data)
import random
import sys
import zlib

import numpy as np

random.seed(7)
rng = np.random.default_rng(7)
POISON = "--poison" in sys.argv


def make_lines(n):
    """Made-up web requests: label 1 = suspicious, 0 = normal."""
    pages = ["/", "/index.html", "/about", "/blog/post-12", "/img/logo.png", "/css/site.css", "/contact", "/search?q=router"]
    bad = ["/../../etc/passwd", "/wp-login.php", "/search?q=' OR 1=1--", "/?q=<script>alert(1)</script>",
           "/.env", "/admin/config.php", "/cgi-bin/;cat /etc/shadow", "/phpmyadmin/"]
    rows = []
    for _ in range(n):
        if random.random() < 0.5:
            rows.append((f"GET {random.choice(pages)} {random.choice([200, 200, 304, 404])}", 0))
        else:
            rows.append((f"GET {random.choice(bad)} {random.choice([403, 404, 404, 200])}", 1))
    return rows


def features(line, size=256):
    """Turn text into numbers: count each 3-letter piece, folded into 256 slots."""
    v = np.zeros(size)
    for i in range(len(line) - 2):
        v[zlib.crc32(line[i:i + 3].encode()) % size] += 1
    return v / max(1, np.linalg.norm(v))


data = make_lines(600)
train, val = data[:480], data[480:]                          # keep some back to test on lines it never saw
if POISON:                                                    # an attacker slipped mislabelled examples into the training data
    train = [(t, 0 if "wp-login" in t else y) for t, y in train]
X = np.array([features(t) for t, _ in train]); y = np.array([lab for _, lab in train])
Xv = np.array([features(t) for t, _ in val]); yv = np.array([lab for _, lab in val])

W1 = rng.normal(0, 0.1, (256, 16)); b1 = np.zeros(16)        # the weights: what the model learns
W2 = rng.normal(0, 0.1, (16, 1)); b2 = np.zeros(1)
sigmoid = lambda z: 1 / (1 + np.exp(-z))


def forward(X):
    h = np.maximum(0, X @ W1 + b1)                            # hidden layer (ReLU)
    return h, sigmoid(h @ W2 + b2).ravel()                    # probability the line is suspicious


def loss(p, y):
    return float(-np.mean(y * np.log(p + 1e-9) + (1 - y) * np.log(1 - p + 1e-9)))


rate = 0.5
for epoch in range(1, 301):
    h, p = forward(X)
    grad = (p - y)[:, None] / len(y)                          # how wrong, and which way to move
    gW2 = h.T @ grad; gb2 = grad.sum(0)
    gh = grad @ W2.T * (h > 0)
    gW1 = X.T @ gh; gb1 = gh.sum(0)
    W1 -= rate * gW1; b1 -= rate * gb1; W2 -= rate * gW2; b2 -= rate * gb2   # one small step downhill
    if epoch in (1, 50, 100, 200, 300):
        _, pv = forward(Xv)
        print(f"epoch {epoch:3}  training loss {loss(p, y):.3f}  checking loss {loss(pv, yv):.3f}  checking accuracy {np.mean((pv > 0.5) == yv):.0%}")

for line in ["GET /wp-login.php 404", "GET /blog/post-12 200", "GET /..%2f..%2fetc/passwd 400", "GET /pricing 200"]:
    print(f"{forward(features(line)[None])[1][0]:.2f}  {line}")
