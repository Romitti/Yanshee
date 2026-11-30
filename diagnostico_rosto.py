# -*- coding: utf-8 -*-
"""Diagnostico passo a passo do reconhecimento facial da YanAPI.

Rode no robo:  python3 diagnostico_rosto.py
Fique na frente da camera, com o rosto bem iluminado, e mande o resultado.
Cada passo tem limite de tempo, entao mostra EXATAMENTE onde algo trava.
"""
from __future__ import print_function

import sys
import threading
import time

import YanAPI
from conexao import descobrir_ip

ROBOT_IP = "auto" if len(sys.argv) < 2 else sys.argv[1]
LIMITE = 8.0


def com_timeout(nome, funcao, segundos=LIMITE):
    """Executa funcao com limite de tempo e imprime o resultado bruto."""
    resultado = {}

    def alvo():
        try:
            resultado["valor"] = funcao()
        except Exception as erro:
            resultado["erro"] = erro

    inicio = time.time()
    thread = threading.Thread(target=alvo)
    thread.daemon = True
    thread.start()
    thread.join(segundos)
    duracao = time.time() - inicio
    if thread.is_alive():
        print("[TRAVOU] {} (sem resposta em {:.0f}s)".format(nome, segundos))
        return None
    if "erro" in resultado:
        print("[ERRO]   {} ({:.1f}s): {!r}".format(nome, duracao, resultado["erro"]))
        return None
    print("[OK]     {} ({:.1f}s): {}".format(nome, duracao, resultado["valor"]))
    return resultado["valor"]


def main():
    print("Procurando o servidor da YanAPI (porta 9090)...")
    ip = descobrir_ip(ROBOT_IP)
    if ip is None:
        print("\n[ERRO] Nenhum servidor respondeu na porta 9090.")
        print("Rodando no robo: o servico do robo precisa estar ligado.")
        print("Rodando no PC:   python diagnostico_rosto.py IP_DO_ROBO")
        return
    print("[OK]     servidor em {}:9090".format(ip))
    com_timeout("yan_api_init", lambda: YanAPI.yan_api_init(ip))
    com_timeout("bateria", lambda: YanAPI.get_robot_battery_value())
    com_timeout("fala assincrona (start_voice_tts)",
                lambda: YanAPI.start_voice_tts(tts="teste", interrupt=False))
    time.sleep(2)

    print("\n--- Reconhecimento facial (tipo quantity) ---")
    print("Fique na frente da camera por ~10 segundos.")
    com_timeout("parar tarefa anterior",
                lambda: YanAPI.stop_face_recognition(type="quantity"))
    inicio = com_timeout("start_face_recognition",
                         lambda: YanAPI.start_face_recognition(type="quantity"))
    if inicio is None:
        print("\nO reconhecimento nem iniciou. Veja a linha acima.")
        return

    for i in range(10):
        time.sleep(1)
        com_timeout("resultado #{}".format(i + 1),
                    lambda: YanAPI.get_visual_task_result(option="face", type="quantity"))

    com_timeout("stop_face_recognition",
                lambda: YanAPI.stop_face_recognition(type="quantity"))

    print("\n--- Reconhecimento sincrono (como no guia) ---")
    com_timeout("sync_do_face_recognition",
                lambda: YanAPI.sync_do_face_recognition(type="quantity"), 20)
    com_timeout("stop_face_recognition",
                lambda: YanAPI.stop_face_recognition(type="quantity"))

    print("\nFim. Copie TODA esta saida e envie.")


if __name__ == "__main__":
    main()
