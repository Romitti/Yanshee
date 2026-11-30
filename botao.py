"""Botao de parada de emergencia da Yanshee Expansion Board (Python 3.5).

CHAVE1 = GPIO21 no esquematico (nomenclatura WiringPi) = BCM 5 no Python.
O botao fecha para GND ao ser pressionado, entao usa pull-up: LOW = pressionado.
Uma thread le o pino a cada poucos ms, para reagir mesmo durante chamadas
bloqueantes da YanAPI (movimento, fala, reconhecimento).
"""
import threading
import time

PINO_BCM = 5
INTERVALO = 0.02
LEITURAS_PARA_CONFIRMAR = 2   # ~40 ms em LOW: debounce


class BotaoEmergencia(object):
    def __init__(self, ao_pressionar=None, pino=PINO_BCM):
        self.pino = pino
        self.ao_pressionar = ao_pressionar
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
        while not self._encerrar.is_set():
            try:
                pressionado = self._gpio.input(self.pino) == self._gpio.LOW
            except Exception:
                return
            consecutivas = consecutivas + 1 if pressionado else 0
            if consecutivas >= LEITURAS_PARA_CONFIRMAR:
                self.acionado.set()
                if self.ao_pressionar:
                    try:
                        self.ao_pressionar()
                    except Exception:
                        pass
                return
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
