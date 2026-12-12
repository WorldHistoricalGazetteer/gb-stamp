"""Leave-one-out accuracy of the face of a word, from the stored descriptors. No GPU or map imagery needed.

Each labelled word is classified by its 5 nearest neighbours (cosine similarity) among the other labelled
words, unweighted. `labels/roi_reference.npz` holds mosaic-pooled descriptors of 307 words in 7 classes.

    python reference_loo.py
"""
import argparse
import os
from collections import Counter

import numpy as np

import paths

ap = argparse.ArgumentParser()
ap.add_argument("--ref", default=os.path.join(paths.WORK, "labels", "roi_reference.npz"))
ap.add_argument("--k", type=int, default=5)
a = ap.parse_args()

z = np.load(a.ref)
X = z["desc"].astype(np.float32)
X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-9
y = z["sig"].astype(str)
sim = X @ X.T
np.fill_diagonal(sim, -9)

right = sum(Counter(y[np.argsort(-sim[i])[:a.k]]).most_common(1)[0][0] == y[i] for i in range(len(y)))
print(f"{len(y)} words, {len(set(y))} classes: leave-one-out accuracy {right / len(y):.3f}")
