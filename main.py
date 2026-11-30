# -*- coding: utf-8 -*-
import asyncio
import sys
import threading
import time

import YanAPI

try:
    from oled import Oled
except ImportError:
    Oled = None

try:
    from conexao import descobrir_ip
except ImportError:
    descobrir_ip = None

try:
    from botao import BotaoEmergencia
except ImportError:
    BotaoEmergencia = None

ROBOT_IP = "auto"   # "auto" testa 127.0.0.1 e os IPs do robo; ou use um IP fixo, ex.: "192.168.1.100"

LIMIAR_ROSTOS = 1
COOLDOWN = 5.0
INTERVALO = 0.5
VELOCIDADE = "normal"
DEBUG = True             # mostra no terminal o que a camera devolve (so quando muda)
TEMPO_LEITURA = 8.0      # segundos esperando a camera devolver a contagem de rostos
TEMPO_LIMITE_API = 20.0  # nenhuma chamada da API pode travar o programa alem disso

SAUDACAO_INICIAL = "HI GYS"   # falada (e mostrada no OLED) uma vez, ao iniciar
MENSAGEM = "Olá meu jovem!"   # falada e mostrada ao reconhecer um rosto
FALAR = True
OLED_MODELO = "SSD1306"  # troque para "SH1106" se a tela sair deslocada ou com ruido
                         # (python3 oled.py --testar mostra as 4 variantes)
OLED_GIRAR = False       # True se o texto aparecer de cabeca para baixo

USAR_BOTAO_EMERGENCIA = True   # CHAVE1 (GPIO21 no esquematico = BCM 5): encerra o programa

tela = None
botao = None
ultimo_aviso = None


def com_timeout(funcao, segundos, padrao=None):
    """Executa uma chamada da API sem deixar o programa travar nela."""
    resultado = {}

    def alvo():
        try:
            # As funcoes sync_* da YanAPI usam asyncio e precisam de um loop proprio.
            asyncio.set_event_loop(asyncio.new_event_loop())
            resultado["valor"] = funcao()
        except BaseException as erro:
            resultado["erro"] = erro

    thread = threading.Thread(target=alvo)
    thread.daemon = True
    thread.start()
    thread.join(segundos)
    if thread.is_alive():
        avisar("A API nao respondeu em {:.0f}s.".format(segundos))
        return padrao
    if "erro" in resultado:
        avisar("Erro na API: {!r}".format(resultado["erro"]))
        return padrao
    return resultado.get("valor", padrao)


def com_seguranca(funcao, segundos=TEMPO_LIMITE_API):
    """Chama a API sem derrubar nem travar o programa; erros aparecem no terminal."""
    com_timeout(funcao, segundos)


def led(cor, modo):
    com_seguranca(lambda: YanAPI.set_robot_led(type="button", color=cor, mode=modo))


def contar_rostos_em(dado):
    if isinstance(dado, list):
        return len(dado)
    if not isinstance(dado, dict):
        return 0
    total = 0
    for chave, valor in dado.items():
        chave_l = str(chave).lower()
        if isinstance(valor, int) and any(
                p in chave_l for p in ("num", "count", "quantity", "total")):
            total = max(total, valor)
        elif isinstance(valor, list) and "face" in chave_l:
            total = max(total, len(valor))
        elif isinstance(valor, dict):
            total = max(total, contar_rostos_em(valor))
    return total


def avisar(mensagem):
    """Imprime so quando a mensagem muda, para o terminal nao ficar cheio."""
    global ultimo_aviso
    if mensagem != ultimo_aviso:
        print(mensagem)
        ultimo_aviso = mensagem


def quantidade_do_retorno(retorno):
    """Extrai a quantidade de rostos de um retorno da API; None se for erro."""
    if not isinstance(retorno, dict):
        return None
    if retorno.get("code", 0) not in (0, "0"):
        avisar("Reconhecimento facial retornou erro: {}".format(retorno))
        return None
    return contar_rostos_em(retorno.get("data", retorno))


def depurar(rotulo, valor):
    if DEBUG:
        avisar("[debug] {}: {}".format(rotulo, valor))


def detectar_rostos():
    """Conta os rostos vistos pela camera, sem nunca travar.

    Replica o que sync_do_face_recognition faz (start com timestamp, consulta ate
    status "idle"), mas com limite de tempo em cada chamada e no total.
    """
    marca = int(time.time())
    try:
        inicio = com_timeout(lambda: YanAPI.start_face_recognition(
            type="quantity", timestamp=marca), TEMPO_LIMITE_API)
        depurar("start_face_recognition", inicio)
        if inicio is None:
            return 0
        if isinstance(inicio, dict) and inicio.get("code", 0) not in (0, "0"):
            avisar("Nao foi possivel iniciar o reconhecimento: {}".format(inicio))
            return 0

        limite = time.time() + TEMPO_LEITURA
        while time.time() < limite and not emergencia_acionada():
            retorno = com_timeout(lambda: YanAPI.get_visual_task_result(
                option="face", type="quantity"), TEMPO_LIMITE_API)
            depurar("resultado", retorno)
            quantidade = quantidade_do_retorno(retorno)
            if quantidade:
                return quantidade
            concluido = (isinstance(retorno, dict)
                         and retorno.get("timestamp") == marca
                         and retorno.get("status") == "idle")
            if concluido:
                return 0
            time.sleep(0.4)
        avisar("A camera nao devolveu o resultado em {:.0f}s.".format(TEMPO_LEITURA))
        return 0
    finally:
        com_timeout(lambda: YanAPI.stop_face_recognition(type="quantity"),
                    TEMPO_LIMITE_API)


def iniciar_tela():
    global tela
    if Oled is None:
        print("Modulo oled.py nao encontrado (copie oled.py para a mesma pasta do main.py).")
        return
    try:
        tela = Oled(modelo=OLED_MODELO, girar=OLED_GIRAR)
        tela.iniciar()
        print("OLED iniciado ({}).".format(OLED_MODELO))
    except Exception as erro:
        print("OLED indisponivel: {!r}".format(erro))
        print("Confira: python3 -c \"import smbus2\"; sudo i2cdetect -y 1 (deve mostrar 3c); "
              "permissao em /dev/i2c-1; rodar no proprio robo.")
        tela = None


def escrever_na_tela(texto):
    if tela is None:
        return
    try:
        if texto:
            tela.escrever_centralizado(texto)
            tela.atualizar()
        else:
            tela.apagar_tela()
    except Exception as erro:
        print("Falha ao escrever no OLED: {!r}".format(erro))


def saudar():
    escrever_na_tela(SAUDACAO_INICIAL)
    print("Robo: {}".format(SAUDACAO_INICIAL))
    com_seguranca(lambda: YanAPI.sync_do_tts(tts=SAUDACAO_INICIAL, interrupt=False), 10)
    print("Saudacao concluida.")


def acenar():
    led("green", "on")
    escrever_na_tela(MENSAGEM)
    if FALAR:
        com_seguranca(lambda: YanAPI.start_voice_tts(tts=MENSAGEM, interrupt=False))
    com_seguranca(lambda: YanAPI.sync_play_motion(
        name="wave", direction="right", speed=VELOCIDADE, repeat=1))


def parar_tudo():
    """Interrompe movimento, fala e reconhecimento na hora."""
    com_seguranca(lambda: YanAPI.stop_play_motion(name=""))
    com_seguranca(lambda: YanAPI.stop_voice_tts())
    com_seguranca(lambda: YanAPI.stop_face_recognition(type="quantity"))


def ao_pressionar_emergencia():
    # Roda na thread do botao, entao interrompe ate chamadas bloqueantes.
    print("PARADA DE EMERGENCIA acionada!")
    parar_tudo()
    led("red", "blink")


def iniciar_botao():
    global botao
    if not USAR_BOTAO_EMERGENCIA:
        return
    if BotaoEmergencia is None:
        print("Modulo botao.py nao encontrado; seguindo sem botao de emergencia.")
        return
    try:
        botao = BotaoEmergencia(ao_pressionar=ao_pressionar_emergencia)
        botao.iniciar()
    except Exception as erro:
        print("Botao de emergencia indisponivel: {}".format(erro))
        botao = None


def emergencia_acionada():
    return botao is not None and botao.acionado.is_set()


def conectar():
    """Acha o servidor da YanAPI (porta 9090) e aponta a biblioteca para ele."""
    pedido = sys.argv[1] if len(sys.argv) > 1 else ROBOT_IP   # python3 main.py 192.168.1.100
    ip = descobrir_ip(pedido) if descobrir_ip else pedido
    if ip is None:
        return False
    YanAPI.yan_api_init(ip)
    print("YanAPI respondendo em {}:9090".format(ip))
    return True


def main():
    iniciar_tela()
    if not conectar():
        print("O servidor da YanAPI nao esta respondendo na porta 9090.")
        print("Se este script roda no robo: confirme que o servico do robo esta ligado.")
        print("Se roda no PC: defina ROBOT_IP com o IP do robo (mesma rede).")
        escrever_na_tela("SEM API")
        return

    iniciar_botao()
    ultimo_aceno = 0.0
    try:
        saudar()
        print("Procurando rostos... (Ctrl+C ou botao de emergencia para parar)")
        while not emergencia_acionada():
            led("blue", "blink")
            if (detectar_rostos() >= LIMIAR_ROSTOS
                    and time.time() - ultimo_aceno >= COOLDOWN
                    and not emergencia_acionada()):
                print("Rosto detectado! Acenando.")
                acenar()
                ultimo_aceno = time.time()
            else:
                time.sleep(INTERVALO)
    except KeyboardInterrupt:
        pass
    finally:
        emergencia = emergencia_acionada()
        parar_tudo()
        if botao is not None:
            botao.encerrar()
        escrever_na_tela("PARADO" if emergencia else "")
        if emergencia:
            led("red", "on")
        else:
            led("blue", "off")
            com_seguranca(lambda: YanAPI.sync_play_motion(
                name="reset", direction="both", speed=VELOCIDADE, repeat=1))


if __name__ == "__main__":
    main()
