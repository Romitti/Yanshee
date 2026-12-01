# -*- coding: utf-8 -*-
import asyncio
import json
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
    from botao import BotaoEmergencia, BotaoAlternar
except ImportError:
    BotaoEmergencia = None
    BotaoAlternar = None

ROBOT_IP = "auto"   # "auto" testa 127.0.0.1 e os IPs do robo; ou use um IP fixo, ex.: "192.168.1.100"

LIMIAR_ROSTOS = 1
COOLDOWN = 5.0
INTERVALO = 0.5
VELOCIDADE = "normal"
DEBUG = True             # mostra no terminal o que a camera devolve (so quando muda)
TEMPO_LEITURA = 8.0      # segundos esperando a camera devolver a contagem de rostos
TEMPO_LIMITE_API = 20.0  # nenhuma chamada da API pode travar o programa alem disso

SAUDACAO_INICIAL = "HI GYS"   # mostrada no OLED uma vez, ao iniciar
FALA_SAUDACAO = "Hi Gys!"     # o que o robo fala na saudacao
SAUDACAO_ACENAR = True        # cumprimenta acenando enquanto fala
MENSAGEM_ROSTO = "Rosto detectado"   # mostrada no OLED ao reconhecer um rosto
MENSAGEM_MAO = "Mão detectada"       # mostrada no OLED ao reconhecer uma mao
# O que o robo FALA pode ter grafia diferente da tela, para melhorar a pronuncia.
# Teste as opcoes com: python3 diagnostico_fala.py
FALA_ROSTO = "Rosto detectado"
FALA_MAO = "Mau detectada"   # "Mão" saia como "Emo"; "mau" soa como [maw], sem a nasal
FALAR = True
ACENAR_AO_DETECTAR_ROSTO = False     # True: alem de falar, acena ao ver um rosto
DETECTAR_MAO = True
GESTOS_SEM_MAO = ("", "none")        # retornos da API que significam "nenhuma mao"
OLED_MODELO = "SSD1306"  # troque para "SH1106" se a tela sair deslocada ou com ruido
                         # (python3 oled.py --testar mostra as 4 variantes)
OLED_GIRAR = False       # True se o texto aparecer de cabeca para baixo

USAR_BOTAO_EMERGENCIA = True   # CHAVE1 (GPIO21 no esquematico = BCM 5): encerra o programa

# Modo sombra: o robo acompanha o rosto (tracking) e levanta os bracos ao ver um gesto.
FRASES_ATIVAR_SOMBRA = ("modo sombra", "shadow mode", "shadow", "sombra")
FRASES_SAIR_SOMBRA = ("parar", "stop", "sair", "pare")
USAR_VOZ = True                 # ouve o comando de voz em uma thread propria
USAR_BOTAO_SOMBRA = True        # CHAVE2 (GPIO7 no esquematico = BCM 4): liga/desliga o modo sombra
MENSAGEM_SOMBRA_ON = "Modo Sombra"
FALA_SOMBRA = "Modo Sombra"
MENSAGEM_SOMBRA_OFF = "Sombra desligado"
MOVIMENTO_BRACOS = ("raise", "both")   # nome e direcao do movimento da YanAPI
SOMBRA_ALTERNAR = True       # a camera faz uma tarefa por vez: segue o rosto, pausa, le o gesto
SOMBRA_TEMPO_SEGUIR = 2.5    # segundos seguindo o rosto entre uma leitura de gesto e outra
SOMBRA_TEMPO_SEGUIR_ERGUIDO = 0.5     # idem, enquanto os bracos estao erguidos
SOMBRA_LEITURAS_PARA_BAIXAR = 3       # leituras seguidas sem gesto antes de baixar os bracos

tela = None
botao = None
botao_sombra = None
ultimo_aviso = None
modo_sombra = threading.Event()   # ligado = modo sombra ativo
parar_voz = threading.Event()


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
    """Conta os rostos vistos pela camera, do mesmo jeito do codigo antigo que funcionava.

    Usa sync_do_face_recognition, mas com limite de tempo para nao travar o programa.
    """
    retorno = com_timeout(lambda: YanAPI.sync_do_face_recognition(type="quantity"),
                          TEMPO_LEITURA)
    depurar("reconhecimento", retorno)
    if retorno is None:
        # se a chamada travou, a tarefa pode ficar ativa: para antes da proxima volta
        com_timeout(lambda: YanAPI.stop_face_recognition(type="quantity"),
                    TEMPO_LIMITE_API)
        return 0
    return quantidade_do_retorno(retorno) or 0


def gesto_do_retorno(retorno):
    """Extrai o nome do gesto (ex.: 'ok', 'good'); None se nao houver mao reconhecida."""
    if not isinstance(retorno, dict) or retorno.get("code", 0) not in (0, "0"):
        return None
    data = retorno.get("data", retorno)
    gesto = data.get("gesture") if isinstance(data, dict) else None
    if isinstance(gesto, list):
        gesto = next((g for g in gesto if isinstance(g, str)), None)
    if not isinstance(gesto, str):
        return None
    gesto = gesto.strip().lower()
    return None if gesto in GESTOS_SEM_MAO else gesto


def detectar_mao():
    """Retorna o gesto reconhecido pela camera, ou None se nao houver mao."""
    retorno = com_timeout(lambda: YanAPI.sync_do_gesture_recognition(), TEMPO_LEITURA)
    depurar("gesto", retorno)
    if retorno is None:
        com_timeout(lambda: YanAPI.stop_gesture_recognition(), TEMPO_LIMITE_API)
        return None
    return gesto_do_retorno(retorno)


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
    print("Robo: {}".format(FALA_SAUDACAO))
    if SAUDACAO_ACENAR:
        # a fala comeca em segundo plano e o aceno (que bloqueia) acontece junto com ela
        com_seguranca(lambda: YanAPI.start_voice_tts(tts=FALA_SAUDACAO, interrupt=False))
        com_seguranca(lambda: YanAPI.sync_play_motion(
            name="wave", direction="right", speed=VELOCIDADE, repeat=1), TEMPO_LIMITE_API)
    else:
        com_seguranca(lambda: YanAPI.sync_do_tts(tts=FALA_SAUDACAO, interrupt=False), 10)
    print("Saudacao concluida.")


def anunciar(mensagem, cor, acenar=False, fala=None):
    """Mostra a mensagem no OLED, fala (com grafia propria, se houver) e opcionalmente acena."""
    led(cor, "on")
    escrever_na_tela(mensagem)
    if FALAR:
        texto_falado = fala or mensagem
        print("Robo: {}".format(texto_falado))
        com_seguranca(lambda: YanAPI.sync_do_tts(tts=texto_falado, interrupt=False), 10)
    if acenar:
        com_seguranca(lambda: YanAPI.sync_play_motion(
            name="wave", direction="right", speed=VELOCIDADE, repeat=1))


def texto_do_retorno_de_voz(retorno):
    """Texto reconhecido pela voz (data.intent.text); None se nao entendeu nada."""
    if not isinstance(retorno, dict) or retorno.get("code", 0) not in (0, "0"):
        return None
    data = retorno.get("data")
    if isinstance(data, (str, bytes)):
        try:
            data = json.loads(data.decode("utf-8") if isinstance(data, bytes) else data)
        except ValueError:
            return data.lower() if isinstance(data, str) else None
    if not isinstance(data, dict):
        return None
    intencao = data.get("intent")
    texto = intencao.get("text") if isinstance(intencao, dict) else data.get("text")
    return texto.strip().lower() if isinstance(texto, str) and texto.strip() else None


def comando_de_voz(texto):
    """Traduz o texto ouvido em 'ligar', 'desligar' ou None."""
    if not texto:
        return None
    if any(frase in texto for frase in FRASES_ATIVAR_SOMBRA):
        return "ligar"
    if any(frase in texto for frase in FRASES_SAIR_SOMBRA):
        return "desligar"
    return None


def alternar_sombra(ligar=None):
    """Liga, desliga (ou inverte, se ligar=None) o modo sombra."""
    novo = (not modo_sombra.is_set()) if ligar is None else ligar
    if novo == modo_sombra.is_set():
        return
    if novo:
        modo_sombra.set()
        print("MODO SOMBRA ligado")
    else:
        modo_sombra.clear()
        print("MODO SOMBRA desligado")


def vigiar_voz():
    """Thread: fica ouvindo 'modo sombra' / 'parar'. Nao derruba o programa se a voz falhar."""
    try:
        asyncio.set_event_loop(asyncio.new_event_loop())
    except Exception:
        pass
    falhas = 0
    while not parar_voz.is_set():
        try:
            retorno = YanAPI.sync_do_voice_asr()
        except Exception as erro:
            falhas += 1
            avisar("Reconhecimento de voz falhou: {!r}".format(erro))
            if falhas >= 5:
                avisar("Voz desativada; use a CHAVE2 para o modo sombra.")
                return
            time.sleep(2)
            continue
        falhas = 0
        texto = texto_do_retorno_de_voz(retorno)
        if DEBUG and texto:
            print("[voz] ouvi: {}".format(texto))
        acao = comando_de_voz(texto)
        if acao == "ligar":
            alternar_sombra(True)
        elif acao == "desligar":
            alternar_sombra(False)
        time.sleep(0.2)


def iniciar_voz():
    if not USAR_VOZ:
        return
    thread = threading.Thread(target=vigiar_voz)
    thread.daemon = True
    thread.start()


def iniciar_botao_sombra():
    global botao_sombra
    if not USAR_BOTAO_SOMBRA or BotaoAlternar is None:
        return
    try:
        botao_sombra = BotaoAlternar(ao_pressionar=alternar_sombra)
        botao_sombra.iniciar()
    except Exception as erro:
        print("Botao do modo sombra indisponivel: {}".format(erro))
        botao_sombra = None


def levantar_bracos():
    com_seguranca(lambda: YanAPI.sync_play_motion(
        name=MOVIMENTO_BRACOS[0], direction=MOVIMENTO_BRACOS[1],
        speed=VELOCIDADE, repeat=1), TEMPO_LIMITE_API)


def baixar_bracos():
    com_seguranca(lambda: YanAPI.sync_play_motion(
        name="reset", direction="both", speed=VELOCIDADE, repeat=1), TEMPO_LIMITE_API)


def iniciar_seguimento():
    retorno = com_timeout(lambda: YanAPI.start_face_recognition(type="tracking"),
                          TEMPO_LIMITE_API)
    depurar("tracking start", retorno)


def parar_seguimento():
    com_timeout(lambda: YanAPI.stop_face_recognition(type="tracking"), TEMPO_LIMITE_API)


def esperar_na_sombra(segundos):
    """Espera ate `segundos`, mas sai antes se o modo sombra for desligado ou houver emergencia."""
    fim = time.time() + segundos
    while time.time() < fim and modo_sombra.is_set() and not emergencia_acionada():
        time.sleep(0.1)


def ler_gesto_na_sombra():
    """Le o gesto e mostra no terminal o que a camera devolveu (inclusive erros)."""
    retorno = com_timeout(lambda: YanAPI.sync_do_gesture_recognition(), TEMPO_LEITURA)
    if retorno is None:
        avisar("Sombra: a leitura de gestos nao respondeu.")
        com_timeout(lambda: YanAPI.stop_gesture_recognition(), TEMPO_LIMITE_API)
        return None
    if isinstance(retorno, dict) and retorno.get("code", 0) not in (0, "0"):
        avisar("Sombra: a leitura de gestos retornou erro: {}".format(retorno))
        return None
    gesto = gesto_do_retorno(retorno)
    avisar("Sombra: gesto lido = {}".format(gesto or "nenhum"))
    return gesto


def executar_modo_sombra():
    """Roda enquanto o modo sombra estiver ligado.

    Cabeca: o tracking de rosto da YanAPI acompanha o rosto sozinho.
    Bracos: ao ver um gesto, levanta os bracos; sem gesto, baixa.

    A camera atende uma tarefa de visao por vez; com SOMBRA_ALTERNAR o robo segue o
    rosto por SOMBRA_TEMPO_SEGUIR s, pausa o tracking para ler o gesto e retoma.
    """
    escrever_na_tela(MENSAGEM_SOMBRA_ON)
    led("purple", "on")
    com_seguranca(lambda: YanAPI.sync_do_tts(tts=FALA_SOMBRA, interrupt=False), 10)
    bracos_levantados = False
    leituras_sem_gesto = 0
    try:
        iniciar_seguimento()
        while modo_sombra.is_set() and not emergencia_acionada():
            if SOMBRA_ALTERNAR:
                # com os bracos erguidos, le o gesto com mais frequencia
                esperar_na_sombra(SOMBRA_TEMPO_SEGUIR_ERGUIDO if bracos_levantados
                                  else SOMBRA_TEMPO_SEGUIR)
                if not modo_sombra.is_set() or emergencia_acionada():
                    break
                parar_seguimento()
                gesto = ler_gesto_na_sombra()
                com_timeout(lambda: YanAPI.stop_gesture_recognition(), TEMPO_LIMITE_API)
            else:
                gesto = ler_gesto_na_sombra()

            if gesto:
                leituras_sem_gesto = 0
                if not bracos_levantados:
                    print("Sombra: gesto '{}' -> levantando os bracos".format(gesto))
                    levantar_bracos()
                    bracos_levantados = True
            elif bracos_levantados:
                # uma leitura isolada sem gesto e comum (a camera falha as vezes):
                # so baixa depois de varias seguidas, senao os bracos ficam subindo e descendo
                leituras_sem_gesto += 1
                if leituras_sem_gesto >= SOMBRA_LEITURAS_PARA_BAIXAR:
                    print("Sombra: {} leituras sem gesto -> baixando os bracos".format(
                        leituras_sem_gesto))
                    baixar_bracos()
                    bracos_levantados = False
                    leituras_sem_gesto = 0

            if SOMBRA_ALTERNAR and modo_sombra.is_set() and not emergencia_acionada():
                iniciar_seguimento()
            time.sleep(0.1)
    finally:
        parar_seguimento()
        if bracos_levantados:
            baixar_bracos()
        led("blue", "blink")
        escrever_na_tela(MENSAGEM_SOMBRA_OFF)


def parar_tudo():
    """Interrompe movimento, fala e reconhecimento na hora."""
    parar_voz.set()
    modo_sombra.clear()
    com_seguranca(lambda: YanAPI.stop_voice_asr())
    com_seguranca(lambda: YanAPI.stop_face_recognition(type="tracking"))
    com_seguranca(lambda: YanAPI.stop_play_motion(name=""))
    com_seguranca(lambda: YanAPI.stop_voice_tts())
    com_seguranca(lambda: YanAPI.stop_face_recognition(type="quantity"))
    com_seguranca(lambda: YanAPI.stop_gesture_recognition())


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
    iniciar_botao_sombra()
    ultimo = {"rosto": 0.0, "mao": 0.0}   # horario do ultimo aviso de cada tipo
    try:
        saudar()
        iniciar_voz()
        print("Procurando rostos e maos... Diga 'modo sombra' ou aperte a CHAVE2. "
              "(Ctrl+C ou CHAVE1 para parar)")
        while not emergencia_acionada():
            if modo_sombra.is_set():
                executar_modo_sombra()
                continue
            led("blue", "blink")
            avisou = False

            if detectar_rostos() >= LIMIAR_ROSTOS and not emergencia_acionada():
                if time.time() - ultimo["rosto"] >= COOLDOWN:
                    print("Rosto detectado!")
                    anunciar(MENSAGEM_ROSTO, "green", ACENAR_AO_DETECTAR_ROSTO, FALA_ROSTO)
                    ultimo["rosto"] = time.time()
                    avisou = True

            if DETECTAR_MAO and not emergencia_acionada():
                gesto = detectar_mao()
                if gesto and time.time() - ultimo["mao"] >= COOLDOWN:
                    print("Mao detectada! (gesto: {})".format(gesto))
                    anunciar(MENSAGEM_MAO, "yellow", fala=FALA_MAO)
                    ultimo["mao"] = time.time()
                    avisou = True

            if not avisou:
                time.sleep(INTERVALO)
    except KeyboardInterrupt:
        pass
    finally:
        emergencia = emergencia_acionada()
        parar_tudo()
        if botao is not None:
            botao.encerrar()
        if botao_sombra is not None:
            botao_sombra.encerrar()
        escrever_na_tela("PARADO" if emergencia else "")
        if emergencia:
            led("red", "on")
        else:
            led("blue", "off")
            com_seguranca(lambda: YanAPI.sync_play_motion(
                name="reset", direction="both", speed=VELOCIDADE, repeat=1))


if __name__ == "__main__":
    main()
