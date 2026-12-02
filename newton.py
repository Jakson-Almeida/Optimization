# Max f(x) = 5 - sqrt((x - 2)^2)
# Ponto estacionário por Newton: x <- x - f'(x) / f''(x)

import numpy as np


def f(x):
    return 5 - np.sqrt((x - 2) ** 2)


def df(x):
    denominador = np.sqrt((x - 2) ** 2)
    if denominador == 0:
        raise ZeroDivisionError("f não é diferenciável em x = 2.")
    return -(x - 2) / denominador


def d2f(x):
    # Onde f' existe, ela vale -1 ou +1, então f'' é identicamente nula.
    return 0.0


def newton(x0, tol=1e-10, max_iter=100):
    x = float(x0)
    for cont in range(1, max_iter + 1):
        try:
            derivada = df(x)
        except ZeroDivisionError as erro:
            return x, cont - 1, str(erro)
        segunda = d2f(x)
        if abs(derivada) <= tol:
            return x, cont - 1, None
        if abs(segunda) < 1e-14:
            return x, cont - 1, (
                f"f''({x:g}) é nula e f'({x:g}) = {derivada:g}. "
                "O passo x - f'(x)/f''(x) não está definido: "
                "o modelo quadrático de Newton não tem ponto estacionário."
            )
        x = x - derivada / segunda
        print(cont, x)
    return x, max_iter, f"Newton não convergiu a partir de x0 = {x0}."


def classificar(x):
    segunda = d2f(x)
    if segunda < 0:
        return "máximo local"
    if segunda > 0:
        return "mínimo local"
    return "ponto inconclusivo"


if __name__ == "__main__":
    x0 = float(input("Chute inicial x0: "))
    x, cont, falha = newton(x0)
    if falha:
        print(f"x0 = {x0}: parado em x = {x:.10f}, f(x) = {f(x):.10f}, iterações = {cont}.")
        print(falha)
    else:
        print(
            f"x0 = {x0}: x* = {x:.10f}, f(x*) = {f(x):.10f}, "
            f"f'(x*) = {df(x):.3e}, f''(x*) = {d2f(x):.6f}, "
            f"{classificar(x)}, iterações = {cont}"
        )
