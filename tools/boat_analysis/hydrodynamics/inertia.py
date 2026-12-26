"""Geometric mass moments for simplex distributions."""

import numpy as np


def distribution(vertices, weights, total):
    """Return total mass and first/second moments of weighted simplex volumes."""
    weights = np.asarray(weights)
    weights = weights / weights.sum() * total
    n = vertices.shape[1]
    s = vertices.sum(axis=1)
    second = (
        np.einsum("nki,nkj->nij", vertices, vertices) + np.einsum("ni,nj->nij", s, s)
    ) / (n * (n + 1))
    return (
        weights.sum(),
        np.einsum("n,ni->i", weights, vertices.mean(axis=1)),
        np.einsum("n,nij->ij", weights, second),
    )
