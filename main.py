import time

import YanAPI

ROBOT_IP = "127.0.0.1"

LIMIAR_ROSTOS = 1
COOLDOWN = 5.0
INTERVALO = 0.5
VELOCIDADE = "normal"
DEBUG = False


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


def acenar():
    led("green", "on")
    com_seguranca(lambda: YanAPI.sync_play_motion(
        name="wave", direction="right", speed=VELOCIDADE, repeat=1))


def main():
    try:
        YanAPI.yan_api_init(ROBOT_IP)
        time.sleep(1)
    except Exception:
        print("Nao foi possivel conectar ao robo. Confira o IP.")
        return

    ultimo_aceno = 0.0
    try:
        while True:
            led("blue", "blink")
            if (detectar_rostos() >= LIMIAR_ROSTOS
                    and time.time() - ultimo_aceno >= COOLDOWN):
                print("Rosto detectado! Acenando.")
                acenar()
                ultimo_aceno = time.time()
            else:
                time.sleep(INTERVALO)
    except KeyboardInterrupt:
        pass
    finally:
        com_seguranca(lambda: YanAPI.stop_face_recognition(type="quantity"))
        led("blue", "off")
        com_seguranca(lambda: YanAPI.sync_play_motion(
            name="reset", direction="both", speed=VELOCIDADE, repeat=1))


if __name__ == "__main__":
    main()
