import numpy as np


def exponential(rng, rate):
    if rate <= 0:
        raise ValueError(f"rate deve essere > 0, ricevuto {rate}")
    return rng.exponential(1 / rate)


def lognormal(rng, m, s):
    sigma2 = np.log(1 + (s / m) ** 2)
    mu = np.log(m) - sigma2 / 2
    return rng.lognormal(mu, np.sqrt(sigma2))


def bernoulli(rng, p):
    
    if not 0.0 <= p <= 1.0:
        raise ValueError()
    return rng.random() < p
    
def zipfAttractiveness(rng, nShops, s=1.0):
    """Attrattività del negozio di rango i proporzionale a 1 / i^s, ranghi in ordine casuale."""
    ranks = np.arange(1, nShops + 1)
    weights = 1 / ranks ** s
    rng.shuffle(weights)                 # il negozio più attrattivo non è sempre il primo
    return weights.tolist()