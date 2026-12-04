import itertools
import time
import numpy as np
import pandas as pd

# ==========================================================
# 1. DADOS DAS UTEs - TRABALHO.pdf, PÁGINA 4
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
# 2. DEMANDA E RESERVA - TRABALHO.pdf, PÁGINA 5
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
# 4. OTIMIZAÇÃO DO DESPACHO ECONÔMICO
# ==========================================================

def otimizar_despacho(U, PL):

    # Índices das UTEs ligadas
    ligadas = np.where(U == 1)[0]

    # Limites das unidades ligadas
    Pmin_on = Pmin[ligadas]
    Pmax_on = Pmax[ligadas]

    b_on = b[ligadas]
    c_on = c[ligadas]

    # Verifica se existe despacho possível
    if np.sum(Pmin_on) > PL or np.sum(Pmax_on) < PL:
        return None, None

    # Potência em função do multiplicador lambda:
    # dF/dP = b + 2*c*P = lambda

    def calcular_potencias(lamb):

        P = (lamb - b_on) / (2 * c_on)

        # Respeita os limites de geração
        P = np.clip(P, Pmin_on, Pmax_on)

        return P

    # Limites para a busca do multiplicador
    lambda_min = np.min(b_on + 2 * c_on * Pmin_on)
    lambda_max = np.max(b_on + 2 * c_on * Pmax_on)

    # Busca binária do multiplicador
    for _ in range(150):

        lamb = (lambda_min + lambda_max) / 2

        P = calcular_potencias(lamb)

        geracao = np.sum(P)

        if geracao > PL:
            lambda_max = lamb
        else:
            lambda_min = lamb

    # Potências finais
    P_on = calcular_potencias(
        (lambda_min + lambda_max) / 2
    )

    # Monta vetor com todas as UTEs
    Pg = np.zeros(NG)
    Pg[ligadas] = P_on

    # Calcula custo individual de cada UTE
    custos = U * a + b * Pg + c * Pg**2

    # Custo total do despacho
    custo_total = np.sum(custos)

    return Pg, custos


# ==========================================================
# 5. ENUMERAÇÃO EXAUSTIVA
# ==========================================================

# Todas as combinações ON/OFF: 2^10 = 1024

combinacoes = np.array(
    list(itertools.product([0, 1], repeat=NG))
)

resultados = []

inicio = time.perf_counter()

# Percorre as 24 horas
for h in range(24):

    PL = demanda[h]
    RG = reserva[h]

    melhor_custo = float("inf")
    melhor_combinacao = None
    melhor_despacho = None
    melhores_custos_ute = None

    combinacoes_viaveis = 0
    despachos_viaveis = 0

    # ------------------------------------------------------
    # ETAPA 1: ENUMERAÇÃO EXAUSTIVA
    # ------------------------------------------------------

    combinacoes_viaveis_hora = []

    for U in combinacoes:

        capacidade_maxima = np.sum(U * Pmax)
        geracao_minima = np.sum(U * Pmin)

        # Restrição de atendimento à demanda + reserva
        restricao_reserva = (
            capacidade_maxima >= PL + RG
        )

        # Restrição de geração mínima
        restricao_minima = (
            geracao_minima <= PL
        )

        if restricao_reserva and restricao_minima:

            combinacoes_viaveis += 1

            combinacoes_viaveis_hora.append(U.copy())

    # ------------------------------------------------------
    # ETAPA 2: OTIMIZAÇÃO DO DESPACHO
    # ------------------------------------------------------

    for U in combinacoes_viaveis_hora:

        Pg, custos_ute = otimizar_despacho(U, PL)

        if Pg is None:
            continue

        despachos_viaveis += 1

        custo_total = np.sum(custos_ute)

        # --------------------------------------------------
        # ETAPA 3: SELEÇÃO DA MELHOR SOLUÇÃO
        # --------------------------------------------------

        if custo_total < melhor_custo:

            melhor_custo = custo_total
            melhor_combinacao = U.copy()
            melhor_despacho = Pg.copy()
            melhores_custos_ute = custos_ute.copy()

    # ======================================================
    # 6. ARMAZENAMENTO DOS RESULTADOS
    # ======================================================

    linha = {
        "Hora": h + 1,
        "Demanda": PL,
        "Reserva": RG,
        "Combinações viáveis": combinacoes_viaveis,
        "Despachos viáveis": despachos_viaveis,
        "Capacidade máxima": np.nan,
        "Geração mínima": np.nan,
        "Geração total": np.nan,
        "Reserva disponível": np.nan,
        "Custo total": np.nan,
        "Status": "Sem solução viável"
    }

    for i in range(NG):
        linha[f"UTE {i+1}"] = "N/A"
        linha[f"Potência UTE {i+1}"] = np.nan
        linha[f"Custo UTE {i+1}"] = np.nan

    if melhor_combinacao is not None:

        capacidade = np.sum(melhor_combinacao * Pmax)
        geracao_min = np.sum(melhor_combinacao * Pmin)
        geracao_total = np.sum(melhor_despacho)

        linha["Capacidade máxima"] = capacidade
        linha["Geração mínima"] = geracao_min
        linha["Geração total"] = geracao_total
        linha["Reserva disponível"] = capacidade - geracao_total
        linha["Custo total"] = melhor_custo
        linha["Status"] = "Viável"

        for i in range(NG):

            linha[f"UTE {i+1}"] = (
                "ON" if melhor_combinacao[i] == 1 else "OFF"
            )

            linha[f"Potência UTE {i+1}"] = melhor_despacho[i]
            linha[f"Custo UTE {i+1}"] = melhores_custos_ute[i]

    resultados.append(linha)

fim = time.perf_counter()

tempo_computacional = fim - inicio

# ==========================================================
# 7. TABELA DE PROGRAMAÇÃO ON/OFF
# ==========================================================

df = pd.DataFrame(resultados)

colunas_ute = [
    f"UTE {i+1}" for i in range(NG)
]

tabela_on_off = df[
    ["Hora"] + colunas_ute
]

print("\n========== PROGRAMAÇÃO ON/OFF ==========")

print(tabela_on_off.to_string(index=False))

# ==========================================================
# 8. RESULTADOS DO DESPACHO ECONÔMICO
# ==========================================================

colunas_potencias = [
    f"Potência UTE {i+1}" for i in range(NG)
]

tabela_despacho = df[
    ["Hora", "Demanda"] + colunas_potencias
]

print("\n========== DESPACHO ECONÔMICO (MW) ==========")

print(tabela_despacho.to_string(index=False))

# ==========================================================
# 9. CUSTOS INDIVIDUAIS E CUSTO TOTAL
# ==========================================================

colunas_custos = [
    f"Custo UTE {i+1}" for i in range(NG)
]

tabela_custos = df[
    ["Hora"] + colunas_custos + ["Custo total"]
]

print("\n========== CUSTOS DE GERAÇÃO ==========")

print(tabela_custos.to_string(index=False))

# ==========================================================
# 10. RESULTADOS OPERACIONAIS
# ==========================================================

colunas_operacionais = [
    "Hora",
    "Demanda",
    "Reserva",
    "Capacidade máxima",
    "Geração mínima",
    "Geração total",
    "Reserva disponível",
    "Combinações viáveis",
    "Despachos viáveis",
    "Custo total",
    "Status"
]

print("\n========== RESULTADOS OPERACIONAIS ==========")

print(
    df[colunas_operacionais].to_string(index=False)
)

# ==========================================================
# 11. RESUMO FINAL
# ==========================================================

viabilidade = all(df["Status"] == "Viável")

if viabilidade:
    custo_total_sistema = df["Custo total"].sum()
else:
    custo_total_sistema = None

horas_inviaveis = (
    df["Status"] != "Viável"
).sum()

print("\n========== RESUMO FINAL ==========")

if custo_total_sistema is not None:
    print(
        f"Custo total de operação: "
        f"{custo_total_sistema:,.2f}"
    )
else:
    print("Custo total de operação: Não calculado")

print(
    f"Viabilidade da solução: "
    f"{'SIM' if viabilidade else 'NÃO'}"
)

print(
    f"Tempo computacional: "
    f"{tempo_computacional:.6f} segundos"
)

print(
    f"Horas inviáveis: {horas_inviaveis} de 24"
)
