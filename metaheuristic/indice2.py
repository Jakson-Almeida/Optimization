
import time
import numpy as np
import pandas as pd

# ==========================================================
# 1. DADOS DAS UTEs
# ==========================================================

a = np.array([1000, 970, 700, 680, 450, 370, 480, 660, 665, 670])

b = np.array([
    16.19, 17.26, 16.60, 16.50, 19.70,
    22.26, 27.74, 25.92, 27.27, 27.79
])

c = np.array([
    0.00048, 0.00031, 0.00200, 0.00211, 0.00398,
    0.00712, 0.00079, 0.00413, 0.00222, 0.00173
])

Pmax = np.array([455, 455, 130, 130, 162, 80, 85, 55, 55, 55])
Pmin = np.array([150, 150, 20, 20, 25, 20, 25, 10, 10, 10])

NG = len(a)

# ==========================================================
# 2. DEMANDA E RESERVA
# ==========================================================

demanda = np.array([
    700, 750, 850, 950, 1000, 1100,
    1150, 1200, 1300, 1400, 1450, 1500,
    1400, 1300, 1200, 1050, 1000, 1100,
    1200, 1400, 1300, 1100, 900, 800
])

reserva = np.array([
    70, 75, 85, 95, 100, 110,
    115, 120, 130, 140, 145, 150,
    140, 130, 120, 105, 100, 110,
    120, 140, 130, 110, 90, 80
])

# ==========================================================
# 3. FUNÇÃO DE OTIMIZAÇÃO DO DESPACHO ECONÔMICO
# ==========================================================

def otimizar_despacho(U, PL):

    ligadas = np.where(U == 1)[0]

    Pmin_on = Pmin[ligadas]
    Pmax_on = Pmax[ligadas]
    b_on = b[ligadas]
    c_on = c[ligadas]

    if (np.sum(Pmin_on) > PL or
            np.sum(Pmax_on) < PL):
        return None, None

    def calcular_potencias(lamb):

        P = (lamb - b_on) / (2 * c_on)

        return np.clip(P, Pmin_on, Pmax_on)

    lambda_min = np.min(
        b_on + 2 * c_on * Pmin_on
    )

    lambda_max = np.max(
        b_on + 2 * c_on * Pmax_on
    )

    for _ in range(150):

        lamb = (lambda_min + lambda_max) / 2

        P = calcular_potencias(lamb)

        if np.sum(P) > PL:
            lambda_max = lamb
        else:
            lambda_min = lamb

    P_on = calcular_potencias(
        (lambda_min + lambda_max) / 2
    )

    Pg = np.zeros(NG)
    Pg[ligadas] = P_on

    custos = U * a + b * Pg + c * Pg**2

    return Pg, custos


# ==========================================================
# 4. DESPACHO PRELIMINAR E CÁLCULO DO ÍNDICE 2
# ==========================================================

# Todas as UTEs são consideradas disponíveis nesta etapa.

U_preliminar = np.ones(NG, dtype=int)

indices_horarios = []
potencias_preliminares = []

for h in range(24):

    PL = demanda[h]

    # Despacho econômico preliminar
    Pg_pre, custos_pre = otimizar_despacho(
        U_preliminar, PL
    )

    if Pg_pre is None:
        raise ValueError(
            f"Não foi possível realizar o despacho preliminar na hora {h+1}."
        )

    # Índice 2 calculado com a potência ótima preliminar
    IS2 = (
        a + b * Pg_pre + c * Pg_pre**2
    ) / Pg_pre

    # Ordenação crescente do índice
    ordem = np.argsort(IS2)

    indices_horarios.append(IS2)
    potencias_preliminares.append(Pg_pre)

# ==========================================================
# 5. HEURÍSTICA DO ÍNDICE 2 - DEFINIÇÃO ON/OFF
# ==========================================================

resultados = []

inicio = time.perf_counter()

for h in range(24):

    PL = demanda[h]
    RG = reserva[h]

    # Índice e ordenação específicos da hora
    IS2 = indices_horarios[h]
    ordem = np.argsort(IS2)

    Pg_pre = potencias_preliminares[h]

    U = np.zeros(NG, dtype=int)

    encontrou_solucao = False
    usinas_testadas = 0

    # ------------------------------------------------------
    # FORMAÇÃO DO CONJUNTO ON/OFF
    # ------------------------------------------------------

    for i in ordem:

        U[i] = 1
        usinas_testadas += 1

        capacidade_maxima = np.sum(U * Pmax)
        geracao_minima = np.sum(U * Pmin)

        restricao_reserva = (
            capacidade_maxima >= PL + RG
        )

        restricao_minima = (
            geracao_minima <= PL
        )

        if restricao_reserva and restricao_minima:

            encontrou_solucao = True
            break

        if geracao_minima > PL:
            break

    # ------------------------------------------------------
    # INICIALIZAÇÃO DOS RESULTADOS
    # ------------------------------------------------------

    linha = {
        "Hora": h + 1,
        "Demanda": PL,
        "Reserva": RG,
        "Usinas testadas": usinas_testadas,
        "Capacidade máxima": np.nan,
        "Geração mínima": np.nan,
        "Geração total": np.nan,
        "Reserva disponível": np.nan,
        "Custo total": np.nan,
        "Status": "Sem solução viável"
    }

    for i in range(NG):

        linha[f"UTE {i+1}"] = (
            "ON" if U[i] == 1 else "OFF"
        )

        linha[f"Potência preliminar UTE {i+1}"] = Pg_pre[i]
        linha[f"Índice 2 UTE {i+1}"] = IS2[i]
        linha[f"Potência UTE {i+1}"] = np.nan
        linha[f"Custo UTE {i+1}"] = np.nan

    # ------------------------------------------------------
    # DESPACHO ECONÔMICO DEFINITIVO
    # ------------------------------------------------------

    if encontrou_solucao:

        Pg, custos_ute = otimizar_despacho(U, PL)

        if Pg is not None:

            custo_total = np.sum(custos_ute)

            capacidade = np.sum(U * Pmax)
            geracao_min = np.sum(U * Pmin)
            geracao_total = np.sum(Pg)

            linha["Capacidade máxima"] = capacidade
            linha["Geração mínima"] = geracao_min
            linha["Geração total"] = geracao_total
            linha["Reserva disponível"] = (
                capacidade - geracao_total
            )
            linha["Custo total"] = custo_total
            linha["Status"] = "Viável"

            for i in range(NG):

                linha[f"Potência UTE {i+1}"] = Pg[i]
                linha[f"Custo UTE {i+1}"] = custos_ute[i]

    resultados.append(linha)

fim = time.perf_counter()

tempo_computacional = fim - inicio

# ==========================================================
# 6. TABELA DE PROGRAMAÇÃO ON/OFF
# ==========================================================

df = pd.DataFrame(resultados)

colunas_ute = [f"UTE {i+1}" for i in range(NG)]

print("\n========== PROGRAMAÇÃO ON/OFF - ÍNDICE 2 ==========")

print(
    df[["Hora"] + colunas_ute].to_string(index=False)
)

# ==========================================================
# 7. POTÊNCIAS DO DESPACHO PRELIMINAR
# ==========================================================

colunas_pre = [
    f"Potência preliminar UTE {i+1}" for i in range(NG)
]

print("\n========== DESPACHO PRELIMINAR (MW) ==========")

print(
    df[["Hora"] + colunas_pre].to_string(index=False)
)

# ==========================================================
# 8. ÍNDICE 2 POR UTE E POR HORA
# ==========================================================

colunas_indices = [
    f"Índice 2 UTE {i+1}" for i in range(NG)
]

print("\n========== ÍNDICE 2 - CUSTO MÉDIO ==========")

print(
    df[["Hora"] + colunas_indices].to_string(index=False)
)

# ==========================================================
# 9. DESPACHO ECONÔMICO DEFINITIVO
# ==========================================================

colunas_potencias = [
    f"Potência UTE {i+1}" for i in range(NG)
]

print("\n========== DESPACHO ECONÔMICO DEFINITIVO (MW) ==========")

print(
    df[["Hora", "Demanda"] + colunas_potencias]
    .to_string(index=False)
)

# ==========================================================
# 10. CUSTOS INDIVIDUAIS E CUSTO TOTAL
# ==========================================================

colunas_custos = [
    f"Custo UTE {i+1}" for i in range(NG)
]

print("\n========== CUSTOS DE GERAÇÃO ==========")

print(
    df[["Hora"] + colunas_custos + ["Custo total"]]
    .to_string(index=False)
)

# ==========================================================
# 11. RESULTADOS OPERACIONAIS
# ==========================================================

colunas_operacionais = [
    "Hora",
    "Demanda",
    "Reserva",
    "Capacidade máxima",
    "Geração mínima",
    "Geração total",
    "Reserva disponível",
    "Usinas testadas",
    "Custo total",
    "Status"
]

print("\n========== RESULTADOS OPERACIONAIS ==========")

print(
    df[colunas_operacionais].to_string(index=False)
)

# ==========================================================
# 12. RESUMO FINAL
# ==========================================================

viabilidade = all(df["Status"] == "Viável")

if viabilidade:
    custo_total_sistema = df["Custo total"].sum()
else:
    custo_total_sistema = None

horas_inviaveis = (df["Status"] != "Viável").sum()

print("\n========== RESUMO FINAL - ÍNDICE 2 ==========")

if custo_total_sistema is not None:
    print(
        f"Custo total de operação: {custo_total_sistema:,.2f}"
    )
else:
    print("Custo total de operação: Não calculado")

print(f"Viabilidade: {'SIM' if viabilidade else 'NÃO'}")
print(f"Horas inviáveis: {horas_inviaveis} de 24")
print(f"Tempo computacional: {tempo_computacional:.6f} segundos")
