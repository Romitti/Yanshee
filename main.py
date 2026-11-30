# -*- coding: utf-8 -*-
import time

import YanAPI

try:
    from oled import Oled
except ImportError:
    Oled = None

try:
    from botao import BotaoEmergencia
except ImportError:
    BotaoEmergencia = None

ROBOT_IP = "127.0.0.1"

LIMIAR_ROSTOS = 1
COOLDOWN = 5.0
INTERVALO = 0.5
VELOCIDADE = "normal"
DEBUG = False

MENSAGEM = "Olá meu jovem!"
FALAR = True
OLED_MODELO = "SH1106"   # troque para "SSD1306" se a tela sair deslocada ou com ruido
OLED_GIRAR = False       # True se o texto aparecer de cabeca para baixo

USAR_BOTAO_EMERGENCIA = True   # CHAVE1 (GPIO21 no esquematico = BCM 5): encerra o programa

tela = None
botao = None


def com_seguranca(funcao):
    try:
        funcao()
    except Exception:
        pass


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


def detectar_rostos():
    try:
        retorno = YanAPI.sync_do_face_recognition(type="quantity")
        if DEBUG:
            print(retorno)
        if not isinstance(retorno, dict) or retorno.get("code", 0) not in (0, "0"):
            return 0
        return contar_rostos_em(retorno.get("data", retorno))
    except Exception:
        return 0


def iniciar_tela():
    global tela
    if Oled is None:
        print("Modulo oled.py nao encontrado; seguindo sem display.")
        return
    try:
        tela = Oled(modelo=OLED_MODELO, girar=OLED_GIRAR)
        tela.iniciar()
    except Exception as erro:
        print("OLED indisponivel: {}".format(erro))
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
        print("Falha ao escrever no OLED: {}".format(erro))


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


def main():
    try:
        YanAPI.yan_api_init(ROBOT_IP)
        time.sleep(1)
    except Exception:
        print("Nao foi possivel conectar ao robo. Confira o IP.")
        return

    iniciar_tela()
    iniciar_botao()
    ultimo_aceno = 0.0
    try:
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
