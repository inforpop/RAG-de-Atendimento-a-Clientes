"""Circuitos quânticos simulados em NumPy (vetor de estado). Não usa hardware quântico."""
import numpy as np

QUBITS = 6                     # 2^6 = 64 amplitudes por texto
H = np.array([[1, 1], [1, -1]]) / np.sqrt(2)


def swap_test_circuito(a, b):
    """Swap test completo: 1 qubit auxiliar + 2 registros. Devolve P(auxiliar = 0)."""
    n = len(a)
    psi = np.zeros((2, n, n)); psi[0] = np.outer(a, b)      # |0>|a>|b>
    psi = np.tensordot(H, psi, axes=(1, 0))                 # Hadamard no auxiliar
    psi[1] = psi[1].T.copy()                                # troca controlada dos registros
    psi = np.tensordot(H, psi, axes=(1, 0))                 # Hadamard no auxiliar
    return float((psi[0] ** 2).sum())


def swap_test_medido(a, docs, shots, rng):
    """Fidelidade exata e estimada por medições: P(0) = 1/2 + F/2, então F = 2·P(0) - 1."""
    exata = np.clip((docs @ a) ** 2, 0, 1)
    zeros = rng.binomial(shots, 0.5 + exata / 2)
    return exata, np.clip(2 * zeros / shots - 1, 0, 1)


def grover(n_docs, marcados):
    """Busca de Grover sobre os índices dos documentos marcados."""
    q = int(np.ceil(np.log2(n_docs))); N = 2 ** q; M = len(marcados)
    otimo = max(1, int(np.pi / 4 * np.sqrt(N / M)))
    psi = np.full(N, 1 / np.sqrt(N)); curva = [M / N]
    final = None
    for i in range(1, 2 * otimo + 3):
        psi[marcados] *= -1                                 # oráculo: inverte a fase
        psi = 2 * psi.mean() - psi                          # difusor: reflexão em torno da média
        curva.append(float((psi[marcados] ** 2).sum()))
        if i == otimo: final = psi ** 2
    return {"qubits": q, "estados": N, "marcados": M, "iteracoes": otimo, "curva": curva, "sucesso": curva[otimo], "prob": final}
