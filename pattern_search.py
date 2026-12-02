# Max f(x) = 5 - sqrt((x - 2)^2)
# Busca padrão de Hooke-Jeeves em uma variável: só compara valores de f.

import numpy as np

DELTA0 = 1.0
TOL = 1e-6
MAX_ITER = 10_000


def f(x):
    return 5 - np.sqrt((x - 2) ** 2)


def explorar(x, delta):
    """Melhor ponto entre x, x+delta e x-delta."""
    melhor = x
    for passo in (delta, -delta):
        candidato = x + passo
        if f(candidato) > f(melhor):
            melhor = candidato
    return melhor


def pattern_search(x0, delta=DELTA0, tol=TOL, max_iter=MAX_ITER):
    x = float(x0)
    k = 0
    print(f"0  x = {x:.10f}  f = {f(x):.10f}  delta = {delta:.3e}")
    while delta > tol and k < max_iter:
        k += 1
        x_expl = explorar(x, delta)
        if f(x_expl) <= f(x):
            delta *= 0.5
            continue
        x_anterior = x
        x = x_expl
        while True:
            x_padrao = x + (x - x_anterior)
            x_anterior = x
            x_expl = explorar(x_padrao, delta)
            if f(x_expl) > f(x):
                x = x_expl
            else:
                break
        print(f"{k}  x = {x:.10f}  f = {f(x):.10f}  delta = {delta:.3e}")
    return x, k, delta


if __name__ == "__main__":
    x0 = float(input("Chute inicial x0: "))
    x, k, delta = pattern_search(x0)
    print(
        f"x0 = {x0}: x* = {x:.10f}, f(x*) = {f(x):.10f}, "
        f"iterações = {k}, delta final = {delta:.3e}"
    )
