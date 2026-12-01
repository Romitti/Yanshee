# -*- coding: utf-8 -*-
"""Descobre os angulos reais dos bracos do seu robo (para o modo sombra por braco).

Rode no robo:  python3 diagnostico_bracos.py [IP]

Somente LE os angulos; nao move nada. Ele pede para voce posicionar os bracos em
3 poses (baixados, esticados para frente, erguidos) e anota os valores de cada servo.
Para posicionar com a mao, o robo precisa estar com os servos "soltos": se o
braco nao ceder, aperte Enter com o braco na pose pelo proprio comando raise/reset.
"""
from __future__ import print_function

import sys

import YanAPI
from conexao import descobrir_ip

SERVOS = ["RightShoulderRoll", "RightShoulderFlex", "RightElbowFlex",
          "LeftShoulderRoll", "LeftShoulderFlex", "LeftElbowFlex"]


def ler(rotulo):
    retorno = YanAPI.get_servos_angles(SERVOS)
    dados = retorno.get("data", retorno) if isinstance(retorno, dict) else retorno
    print("\n[{}] {}".format(rotulo, dados))
    return dados


def mover(nome, direcao):
    print("\nExecutando '{}' ({}) ...".format(nome, direcao))
    YanAPI.sync_play_motion(name=nome, direction=direcao, speed="slow", repeat=1)


def main():
    ip = descobrir_ip(sys.argv[1] if len(sys.argv) > 1 else "auto")
    if ip is None:
        print("Servidor da YanAPI nao encontrado. Passe o IP: python3 diagnostico_bracos.py IP")
        return
    YanAPI.yan_api_init(ip)

    mover("reset", "both")
    ler("reset (bracos baixados)")

    mover("raise", "both")
    ler("raise both (bracos erguidos)")

    mover("raise", "right")
    ler("raise right (so o direito)")

    mover("raise", "left")
    ler("raise left (so o esquerdo)")

    mover("reset", "both")
    ler("reset de novo")
    print("\nFim. Copie TODA esta saida e envie.")


if __name__ == "__main__":
    main()
