# -*- coding: utf-8 -*-
"""Procura, no proprio robo, o servico que deveria atender a YanAPI (porta 9090).

Rode no Raspberry Pi do robo:  python3 diagnostico_servico.py
Somente le informacoes do sistema; nao altera nada. Compativel com Python 3.5.
"""
from __future__ import print_function

import os
import subprocess

PALAVRAS = ("yan", "ubt", "alpha", "9090", "robot", "uptech", "flask", "gunicorn")


def rodar(comando):
    try:
        with open(os.devnull, "w") as vazio:
            return subprocess.check_output(comando, shell=True, stderr=vazio).decode(
                "utf-8", "replace")
    except Exception:
        return ""


def secao(titulo, comando, filtro=None):
    print("\n=== {} ===".format(titulo))
    print("$ {}".format(comando))
    saida = rodar(comando)
    linhas = [l for l in saida.splitlines() if l.strip()]
    if filtro:
        linhas = [l for l in linhas if any(p in l.lower() for p in filtro)]
    if not linhas:
        print("(nada encontrado)")
    for linha in linhas[:40]:
        print(linha)


def main():
    print("IPs do robo:", rodar("hostname -I").strip() or "(desconhecido)")
    secao("Portas TCP em escuta", "ss -tlnp 2>/dev/null || netstat -tlnp 2>/dev/null")
    secao("Algo na porta 9090?", "ss -tlnp 2>/dev/null || netstat -tlnp 2>/dev/null",
          ("9090",))
    secao("Processos relacionados ao robo", "ps aux", PALAVRAS)
    secao("Servicos systemd relacionados", "systemctl list-units --type=service --all "
          "--no-pager", PALAVRAS)
    secao("Servicos systemd com falha", "systemctl --failed --no-pager")
    print("\nFim. Copie TODA esta saida e envie.")


if __name__ == "__main__":
    main()
