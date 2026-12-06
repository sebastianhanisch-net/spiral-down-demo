"""Erwarteter Erlös je Schutzniveau bei gleichmäßigen Ankünften, geschlossen gerechnet, für viele Ratentripel auf einmal.

Die Anfragenzahl N ist Poisson(L + F + H), die Typen sind unabhängig. Solange billig offen ist, wird jede Anfrage bedient; mit der Wahrscheinlichkeit
q = (L + F)/Λ ist sie ein billiger Kauf. Billig schließt mit dem (C − y)-ten billigen Kauf, davor gab es h teure Käufe (negativ binomial, h <= y);
danach will jede weitere Anfrage mit Wahrscheinlichkeit r = (F + H)/Λ teuer, und davon werden höchstens y − h bedient. Fällt das Schließen nicht,
verkauft die Abfahrt min(N, C) Slots, davon Bin(min(N, C), q) billige (weniger als C − y). Dient dem Wahlmodell (bestes y je geschätzten Raten) und
wird gegen die Kette (`spd_chain`) geprüft."""

from functools import lru_cache

import numpy as np


@lru_cache(maxsize=16)
def _log_fakultaet(n: int) -> np.ndarray:
    return np.concatenate(([0.0], np.cumsum(np.log(np.arange(1, n + 1, dtype=float)))))


def _binomial_tafel(n_max: int, j_max: int, p: np.ndarray) -> np.ndarray:
    """P(Bin(m, p) = j) für m = 0..n_max, j = 0..j_max; Form (len(p), n_max+1, j_max+1)."""
    lf = _log_fakultaet(max(n_max, j_max) + 1)
    m = np.arange(n_max + 1)[:, None]
    j = np.arange(j_max + 1)[None, :]
    gueltig = j <= m
    rest = np.where(gueltig, m - j, 0)
    log_c = np.where(gueltig, lf[m] - lf[j] - lf[rest], -np.inf)
    p = np.clip(p, 1e-300, 1.0 - 1e-16)[:, None, None]
    return np.exp(log_c[None] + j[None] * np.log(p) + rest[None] * np.log1p(-p))


@lru_cache(maxsize=8)
def _paare(C: int):
    """Alle (y, h) mit 0 <= h <= y <= C, nach y gruppiert: (y, h, s = C - y + h, log der Anzahlfaktoren für negativ binomial, Gruppenanfänge)."""
    lf = _log_fakultaet(2 * C + 2)
    y = np.concatenate([np.full(i + 1, i) for i in range(C + 1)])
    h = np.concatenate([np.arange(i + 1) for i in range(C + 1)])
    b = C - y
    log_c = np.where(b > 0, lf[np.maximum(b + h - 1, 0)] - lf[h] - lf[np.maximum(b - 1, 0)], np.where(h == 0, 0.0, -np.inf))
    anfang = np.cumsum(np.concatenate(([0], np.arange(1, C + 1))))
    return y, h, b + h, log_c, anfang


def erloes_formel(C: int, preis: float, L, F, H) -> np.ndarray:
    """E[Erlös] je y = 0..C für jedes Tripel (L[i], F[i], H[i]); Rückgabe (Anzahl, C+1). Billiger Preis 1, teurer Preis `preis`."""
    L, F, H = (np.atleast_1d(np.asarray(x, dtype=float)) for x in (L, F, H))
    laeufe = len(L)
    lam = L + F + H
    nenner = np.maximum(lam, 1e-300)
    q = (L + F) / nenner
    r = (F + H) / nenner
    groesste = float(lam.max(initial=0.0))
    n_max = max(int(groesste + 8.0 * np.sqrt(groesste) + 12), C + 1)
    n = np.arange(n_max + 1)
    lf = _log_fakultaet(max(n_max, 2 * C + 2) + 1)
    w = np.exp(n[None, :] * np.log(np.maximum(lam, 1e-300))[:, None] - lam[:, None] - lf[n][None, :])      # (R, N)
    w = w / w.sum(axis=1, keepdims=True)

    # T[s] = P(N >= s), s = 0..C
    ueber = np.cumsum(w[:, ::-1], axis=1)[:, ::-1]
    T = ueber[:, : C + 1]

    # G[s, k] = Summe_m P(N = s + m) * E min(Bin(m, r), k)
    pmf_r = _binomial_tafel(n_max, C, r)                                  # (R, N, C+1)
    mehr = np.clip(1.0 - np.cumsum(pmf_r, axis=2), 0.0, 1.0)              # P(X > j)
    emin = np.zeros((laeufe, n_max + 1, C + 1))
    emin[:, :, 1:] = np.cumsum(mehr[:, :, : C], axis=2)
    index = np.arange(C + 1)[:, None] + n[None, :]                         # (C+1, N)
    verschoben = np.where(index <= n_max, w[:, np.minimum(index, n_max)], 0.0)    # (R, C+1, N)
    G = np.matmul(verschoben, emin)                                        # (R, C+1, C+1)

    # Fall 2: billig schließt nach dem (C - y)-ten billigen Kauf, davor h teure Käufe
    y, h, s, log_c, anfang = _paare(C)
    b = C - y
    log_q = np.log(np.maximum(q, 1e-300))[:, None]
    log_1q = np.log(np.maximum(1.0 - q, 1e-300))[:, None]
    nb = np.exp(log_c[None, :] + b[None, :] * log_q + h[None, :] * log_1q)
    nb = np.where((q[:, None] >= 1.0) & (h[None, :] > 0), 0.0, nb)
    nb = np.where((q[:, None] <= 0.0) & (b[None, :] > 0), 0.0, nb)
    wert = (b + preis * h)[None, :] * T[:, s] + preis * G[:, s, y - h]
    fall2 = np.add.reduceat(nb * wert, anfang, axis=1)                     # (R, C+1), Index = y

    # Fall 1: weniger als C - y billige Käufe, verkauft werden K = min(N, C) Slots
    wK = np.zeros((laeufe, C + 1))
    wK[:, : C] = w[:, : C]
    wK[:, C] = T[:, C]
    pmf_q = _binomial_tafel(C, C, q)                                       # (R, K, l)
    K = np.arange(C + 1)[None, :, None]
    j = np.arange(C + 1)[None, None, :]
    beitrag = np.cumsum(pmf_q * np.where(j <= K, j + preis * (K - j), 0.0), axis=2)     # Summe über j <= grenze
    je_grenze = np.einsum("rk,rkl->rl", wK, beitrag)                       # Index l: Summe l' <= l
    fall1 = np.zeros((laeufe, C + 1))
    fall1[:, : C] = je_grenze[:, : C][:, ::-1]                             # y < C: l <= C - y - 1
    return fall1 + fall2
