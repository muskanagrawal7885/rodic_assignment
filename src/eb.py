"""Empirical Bayes estimate of a site's expected crashes (Poisson-Gamma).

Prior: the true mean of a site is Gamma with mean mu and variance alpha*mu^2
(what the NB model says about sites like this one). After observing K
crashes in the same period, the posterior mean is

    EB = w * mu + (1 - w) * K,     w = 1 / (1 + alpha * mu)

which is the same as (a + K) / (b + 1) with a = 1/alpha, b = 1/(alpha*mu).
The second form is used because it stays finite when alpha is huge.
alpha = 0 means no variation between sites (Poisson): EB = mu.
"""
import numpy as np


def eb_weight(mu, alpha):
    return 1.0 / (1.0 + alpha * np.asarray(mu, dtype=float))


def eb_mean(k, mu, alpha):
    k, mu, alpha = np.broadcast_arrays(np.asarray(k, dtype=float), np.asarray(mu, dtype=float),
                                       np.asarray(alpha, dtype=float))
    # element by element, so a mix of alpha = 0 (EB = mu) and alpha > 0 also works
    out = mu.copy()
    pos = alpha > 0
    a = 1.0 / alpha[pos]
    b = 1.0 / (alpha[pos] * mu[pos])
    out[pos] = (a + k[pos]) / (b + 1.0)
    return out if out.ndim else float(out)


def eb_variance(k, mu, alpha):
    """Posterior variance (1 - w) * EB: how sure we are about the estimate."""
    return (1.0 - eb_weight(mu, alpha)) * eb_mean(k, mu, alpha)
