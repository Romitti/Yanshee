"""Botao de parada de emergencia da Yanshee Expansion Board (Python 3.5).

CHAVE1 = GPIO21 no esquematico (nomenclatura WiringPi) = BCM 5 no Python.
O botao fecha para GND ao ser pressionado, entao usa pull-up: LOW = pressionado.
Uma thread le o pino a cada poucos ms, para reagir mesmo durante chamadas
bloqueantes da YanAPI (movimento, fala, reconhecimento).
"""
import threading
import time

PINO_BCM = 5
PINO_ALTERNAR_BCM = 4   # CHAVE2 = GPIO7 no esquematico = BCM 4
INTERVALO = 0.02
LEITURAS_PARA_CONFIRMAR = 2   # ~40 ms em LOW: debounce


class BotaoEmergencia(object):
    """CHAVE1: alterna entre parado e funcionando a cada aperto.

    `acionado` fica ligado enquanto o robo esta parado. No primeiro aperto
    liga `acionado` e chama ao_pressionar; no seguinte chama ao_retomar e
    desliga `acionado`.
    """

    def __init__(self, ao_pressionar=None, pino=PINO_BCM, ao_retomar=None):
        self.pino = pino
        self.ao_pressionar = ao_pressionar
        self.ao_retomar = ao_retomar
        self.acionado = threading.Event()
        self._encerrar = threading.Event()
        self._thread = None
        self._gpio = None

    def iniciar(self):
        import RPi.GPIO as GPIO
        self._gpio = GPIO
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(self.pino, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        self._thread = threading.Thread(target=self._vigiar)
        self._thread.daemon = True
        self._thread.start()

    def _vigiar(self):
        consecutivas = 0
        liberado = True   # so alterna de novo depois de soltar o botao
        while not self._encerrar.is_set():
            try:
                pressionado = self._gpio.input(self.pino) == self._gpio.LOW
            except Exception:
                return
            if pressionado:
                consecutivas += 1
            else:
                consecutivas = 0
                liberado = True
            if consecutivas >= LEITURAS_PARA_CONFIRMAR and liberado:
                liberado = False
                self._alternar()
            time.sleep(INTERVALO)

    def _alternar(self):
        if self.acionado.is_set():
            self.acionado.clear()
            acao = self.ao_retomar
        else:
            self.acionado.set()
            acao = self.ao_pressionar
        if acao:
            try:
                acao()
            except Exception:
                pass
    def encerrar(self):
        self._encerrar.set()
        if self._thread is not None:
            self._thread.join(1.0)
        if self._gpio is not None:
            try:
                self._gpio.cleanup([self.pino])
            except Exception:
                pass

class BotaoAlternar(object):
    """CHAVE2: chama ao_pressionar a cada aperto (um aviso por clique)."""

    def __init__(self, ao_pressionar, pino=PINO_ALTERNAR_BCM):
        self.pino = pino
        self.ao_pressionar = ao_pressionar
        self._encerrar = threading.Event()
        self._thread = None
        self._gpio = None

    def iniciar(self):
        import RPi.GPIO as GPIO
        self._gpio = GPIO
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(self.pino, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        self._thread = threading.Thread(target=self._vigiar)
        self._thread.daemon = True
        self._thread.start()

    def _vigiar(self):
        consecutivas = 0
        liberado = True   # so dispara de novo depois de soltar o botao
        while not self._encerrar.is_set():
            try:
                pressionado = self._gpio.input(self.pino) == self._gpio.LOW
            except Exception:
                return
            if pressionado:
                consecutivas += 1
            else:
                consecutivas = 0
                liberado = True
            if consecutivas >= LEITURAS_PARA_CONFIRMAR and liberado:
                liberado = False
                try:
                    self.ao_pressionar()
                except Exception:
                    pass
            time.sleep(INTERVALO)

    def encerrar(self):
        self._encerrar.set()
        if self._thread is not None:
            self._thread.join(1.0)
        if self._gpio is not None:
            try:
                self._gpio.cleanup([self.pino])
            except Exception:
                pass