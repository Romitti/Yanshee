# -*- coding: utf-8 -*-
"""Fala varias grafias de cada frase para voce escolher a de melhor pronuncia.

Rode no robo:  python3 diagnostico_fala.py [IP]
O robo fala cada opcao numerada. Anote o numero que soou melhor e copie o texto
para FALA_ROSTO / FALA_MAO / FALA_SOMBRA no main.py.
"""
from __future__ import print_function

import sys
import time

import YanAPI
from conexao import descobrir_ip

OPCOES = [
    ("MAO", ["Mau detectada", "Maum detectada", "Maung detectada", "Mao detectada",
             "Mawn detectada", "Mão detectada", "Mãos detectadas", "Aqui, uma mão"]),
    ("ROSTO", ["Rosto detectado", "Rosto detectado.", "Rrosto detectado",
               "Um rosto foi detectado"]),
    ("SOMBRA", ["Modo Sombra", "Modo sombra", "Módo sombra", "Modo sombra ativado"]),
]


def main():
    ip = descobrir_ip(sys.argv[1] if len(sys.argv) > 1 else "auto")
    if ip is None:
        print("Servidor da YanAPI nao encontrado. Passe o IP: python3 diagnostico_fala.py IP")
        return
    YanAPI.yan_api_init(ip)
    print("Idioma do robo:", YanAPI.get_robot_language())
    for grupo, frases in OPCOES:
        print("\n== {} ==".format(grupo))
        for i, frase in enumerate(frases, 1):
            print("{}. {}".format(i, frase))
            try:
                YanAPI.sync_do_tts(tts=frase, interrupt=False)
            except Exception as erro:
                print("   erro: {!r}".format(erro))
            time.sleep(1.5)
    print("\nFim. Qual numero soou melhor em cada grupo?")


if __name__ == "__main__":
    main()
