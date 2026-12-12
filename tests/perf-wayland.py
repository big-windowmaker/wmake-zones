#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Medições da Rolagem no wlmaker, no laboratório do wayland-strip.py (Xvfb,
# backend X11 do wlroots, pixman), com 1 a 250 janelas GTK 3 e sem animação:
# CPU do wlmaker por comando, latência do socket, PSS, CPU e trocas de
# contexto em 10 s de repouso. O modo desligado do mesmo wlmaker é a
# referência. Imprime "modo janelas chave=valor..." por medição. Não é um
# teste de passa/falha.
#
#   WLMAKER=/caminho/wlmaker tests/perf-wayland.py [MÁXIMO_DE_JANELAS]
import importlib.util
import os
import statistics
import sys
import time

# Sem __pycache__ na árvore do código.
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ws", AQUI + "/wayland-strip.py")
ws = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ws)

CONF = ws.CONF + "[ScrollAnimations]\nProfile=off\n"
VOLTAS = 20
# Pares que voltam ao começo: a faixa é a mesma em todas as voltas.
COMANDOS = {
    "scroll": {
        "ponta": ("scroll first", "scroll last"),
        "largura": ("column width 75%", "column width 50%"),
        "area": ("workspace next", "workspace previous"),
        "visao": ("overview on", "overview off"),
    },
    "off": {
        "area": ("workspace next", "workspace previous"),
    },
}


def cpu_ms(pid):
    """Tempo na CPU de todas as threads, do schedstat (ns; os tiques são de 10 ms)."""
    total = 0
    for tid in os.listdir(f"/proc/{pid}/task"):
        with open(f"/proc/{pid}/task/{tid}/schedstat", encoding="utf-8") as f:
            total += int(f.read().split()[0])
    return total / 1e6


def trocas(pid):
    total = 0
    for tid in os.listdir(f"/proc/{pid}/task"):
        with open(f"/proc/{pid}/task/{tid}/status", encoding="utf-8") as f:
            total += sum(int(linha.split()[1]) for linha in f if "ctxt_switches:" in linha)
    return total


def pss_kib(pid):
    with open(f"/proc/{pid}/smaps_rollup", encoding="utf-8") as f:
        return next(int(linha.split()[1]) for linha in f if linha.startswith("Pss:"))


def janelas(l):
    return sum(len(a["windows"]) + sum(len(c["windows"]) for c in a.get("columns", []))
               for o in l.estado()["outputs"] for a in o["workspaces"])


def comandos(l, par):
    """CPU do wlmaker por comando, mediana e pior latência da resposta."""
    pid = l.wlmaker.pid
    time.sleep(0.3)
    antes = cpu_ms(pid)
    latencias = []
    for _ in range(VOLTAS):
        for linha in par:
            t = time.perf_counter()
            resposta = l.cmd(linha)
            ws.verdade(f"{linha}: {resposta}", not resposta.startswith("error"))
            latencias.append((time.perf_counter() - t) * 1000)
            # O quadro de cada comando sai antes do próximo.
            time.sleep(0.02)
    time.sleep(0.3)
    return (cpu_ms(pid) - antes) / len(latencias), statistics.median(latencias), max(latencias)


def mede(modo, tamanhos):
    l = ws.Lab(conf=CONF, modo=modo)
    try:
        pid = l.wlmaker.pid
        n = 0
        for alvo in tamanhos:
            time.sleep(0.3)
            antes = cpu_ms(pid)
            novas = alvo - n
            while n < alvo:
                l.janela(f"open j{n}")
                n += 1
            l.espera(lambda alvo=alvo: janelas(l) == alvo, f"{alvo} janelas", limite=120)
            time.sleep(0.3)
            abrir = (cpu_ms(pid) - antes) / novas
            cpu, acordadas = cpu_ms(pid), trocas(pid)
            time.sleep(10)
            linha = (f"{modo} {alvo} pss_kib={pss_kib(pid)} repouso_cpu_ms={cpu_ms(pid) - cpu:.2f} "
                     f"repouso_trocas={trocas(pid) - acordadas} abrir_cpu_ms={abrir:.2f}")
            for nome, par in COMANDOS[modo].items():
                gasto, mediana, pior = comandos(l, par)
                linha += f" {nome}_cpu_ms={gasto:.2f} {nome}_lat_ms={mediana:.2f}/{pior:.2f}"
            print(linha, flush=True)
    finally:
        l.fim()


def main():
    if f := ws.falta():
        print("faltando=" + f)
        return 0
    maximo = int(sys.argv[1]) if sys.argv[1:] else 250
    tamanhos = [n for n in (1, 5, 10, 25, 50, 100, 250) if n <= maximo]
    with open("/proc/loadavg", encoding="utf-8") as f:
        carga = f.read().split()[0]
    with open("/proc/cpuinfo", encoding="utf-8") as f:
        cpu = next(linha.split(":", 1)[1].strip() for linha in f if linha.startswith("model name"))
    print(f"# cpu={cpu!r} nucleos={os.cpu_count()} kernel={os.uname().release} carga={carga} voltas={VOLTAS}",
          flush=True)
    for modo in COMANDOS:
        mede(modo, tamanhos)
    return 0


if __name__ == "__main__":
    sys.exit(main())
