# -*- coding: utf-8 -*-
"""Descobre em qual IP o servidor da YanAPI (porta 9090) esta respondendo."""
import os
import socket
import subprocess

PORTA = 9090


def porta_aberta(ip, porta=PORTA, timeout=1.0):
    try:
        conexao = socket.create_connection((ip, porta), timeout)
        conexao.close()
        return True
    except (socket.error, OSError):
        return False


def ips_locais():
    """IPs IPv4 desta maquina (o servidor pode escutar so na rede, nao em 127.0.0.1)."""
    ips = []
    try:
        with open(os.devnull, "w") as vazio:
            saida = subprocess.check_output(["hostname", "-I"], stderr=vazio).decode().split()
        ips.extend(saida)
    except Exception:
        pass
    try:
        sonda = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sonda.connect(("10.255.255.255", 1))
        ips.append(sonda.getsockname()[0])
        sonda.close()
    except Exception:
        pass
    vistos = []
    for ip in ips:
        if ip.count(".") == 3 and not ip.startswith("127.") and ip not in vistos:
            vistos.append(ip)
    return vistos


def descobrir_ip(preferido=None):
    """Retorna o primeiro IP com a porta 9090 aberta, ou None.

    Ordem: o IP pedido (se nao for "auto"), 127.0.0.1 e os IPs desta maquina.
    """
    candidatos = []
    if preferido and preferido != "auto":
        candidatos.append(preferido)
    candidatos.append("127.0.0.1")
    candidatos.extend(ips_locais())
    testados = []
    for ip in candidatos:
        if ip in testados:
            continue
        testados.append(ip)
        if porta_aberta(ip):
            return ip
    print("Nenhum servidor da YanAPI respondeu na porta {}. Testados: {}".format(
        PORTA, ", ".join(testados)))
    return None
