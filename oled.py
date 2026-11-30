"""Driver minimo do OLED 128x64 (0x3C) da Yanshee Expansion Board.

Compativel com Python 3.5: usa apenas smbus2 e fonte bitmap 5x7 propria.
O controlador pode ser SSD1306 ou SH1106; escolha em `modelo`.
Ajuste a orientacao com `girar` se o texto aparecer de cabeca para baixo.
"""
import time
import unicodedata

TENTATIVAS = 3
LARGURA = 128
ALTURA = 64
PAGINAS = ALTURA // 8
CTRL_COMANDO = 0x00
CTRL_DADOS = 0x40

# Fonte 5x7 (ASCII 32..126). Cada glifo tem 5 colunas; o bit 0 e a linha de cima.
_FONTE = {
    " ": (0x00, 0x00, 0x00, 0x00, 0x00), "!": (0x00, 0x00, 0x5F, 0x00, 0x00),
    '"': (0x00, 0x07, 0x00, 0x07, 0x00), "#": (0x14, 0x7F, 0x14, 0x7F, 0x14),
    "$": (0x24, 0x2A, 0x7F, 0x2A, 0x12), "%": (0x23, 0x13, 0x08, 0x64, 0x62),
    "&": (0x36, 0x49, 0x56, 0x20, 0x50), "'": (0x00, 0x05, 0x03, 0x00, 0x00),
    "(": (0x00, 0x1C, 0x22, 0x41, 0x00), ")": (0x00, 0x41, 0x22, 0x1C, 0x00),
    "*": (0x2A, 0x1C, 0x7F, 0x1C, 0x2A), "+": (0x08, 0x08, 0x3E, 0x08, 0x08),
    ",": (0x00, 0x50, 0x30, 0x00, 0x00), "-": (0x08, 0x08, 0x08, 0x08, 0x08),
    ".": (0x00, 0x00, 0x60, 0x60, 0x00), "/": (0x20, 0x10, 0x08, 0x04, 0x02),
    "0": (0x3E, 0x51, 0x49, 0x45, 0x3E), "1": (0x00, 0x42, 0x7F, 0x40, 0x00),
    "2": (0x72, 0x49, 0x49, 0x49, 0x46), "3": (0x21, 0x41, 0x49, 0x4D, 0x33),
    "4": (0x18, 0x14, 0x12, 0x7F, 0x10), "5": (0x27, 0x45, 0x45, 0x45, 0x39),
    "6": (0x3C, 0x4A, 0x49, 0x49, 0x31), "7": (0x41, 0x21, 0x11, 0x09, 0x07),
    "8": (0x36, 0x49, 0x49, 0x49, 0x36), "9": (0x46, 0x49, 0x49, 0x29, 0x1E),
    ":": (0x00, 0x00, 0x14, 0x00, 0x00), ";": (0x00, 0x40, 0x34, 0x00, 0x00),
    "<": (0x00, 0x08, 0x14, 0x22, 0x41), "=": (0x14, 0x14, 0x14, 0x14, 0x14),
    ">": (0x41, 0x22, 0x14, 0x08, 0x00), "?": (0x02, 0x01, 0x59, 0x09, 0x06),
    "@": (0x3E, 0x41, 0x5D, 0x59, 0x4E),
    "A": (0x7C, 0x12, 0x11, 0x12, 0x7C), "B": (0x7F, 0x49, 0x49, 0x49, 0x36),
    "C": (0x3E, 0x41, 0x41, 0x41, 0x22), "D": (0x7F, 0x41, 0x41, 0x41, 0x3E),
    "E": (0x7F, 0x49, 0x49, 0x49, 0x41), "F": (0x7F, 0x09, 0x09, 0x09, 0x01),
    "G": (0x3E, 0x41, 0x41, 0x51, 0x73), "H": (0x7F, 0x08, 0x08, 0x08, 0x7F),
    "I": (0x00, 0x41, 0x7F, 0x41, 0x00), "J": (0x20, 0x40, 0x41, 0x3F, 0x01),
    "K": (0x7F, 0x08, 0x14, 0x22, 0x41), "L": (0x7F, 0x40, 0x40, 0x40, 0x40),
    "M": (0x7F, 0x02, 0x1C, 0x02, 0x7F), "N": (0x7F, 0x04, 0x08, 0x10, 0x7F),
    "O": (0x3E, 0x41, 0x41, 0x41, 0x3E), "P": (0x7F, 0x09, 0x09, 0x09, 0x06),
    "Q": (0x3E, 0x41, 0x51, 0x21, 0x5E), "R": (0x7F, 0x09, 0x19, 0x29, 0x46),
    "S": (0x26, 0x49, 0x49, 0x49, 0x32), "T": (0x03, 0x01, 0x7F, 0x01, 0x03),
    "U": (0x3F, 0x40, 0x40, 0x40, 0x3F), "V": (0x1F, 0x20, 0x40, 0x20, 0x1F),
    "W": (0x3F, 0x40, 0x38, 0x40, 0x3F), "X": (0x63, 0x14, 0x08, 0x14, 0x63),
    "Y": (0x03, 0x04, 0x78, 0x04, 0x03), "Z": (0x61, 0x51, 0x49, 0x45, 0x43),
    "[": (0x00, 0x7F, 0x41, 0x41, 0x00), "\\": (0x02, 0x04, 0x08, 0x10, 0x20),
    "]": (0x00, 0x41, 0x41, 0x7F, 0x00), "^": (0x04, 0x02, 0x01, 0x02, 0x04),
    "_": (0x40, 0x40, 0x40, 0x40, 0x40), "`": (0x00, 0x03, 0x07, 0x08, 0x00),
    "a": (0x20, 0x54, 0x54, 0x78, 0x40), "b": (0x7F, 0x28, 0x44, 0x44, 0x38),
    "c": (0x38, 0x44, 0x44, 0x44, 0x28), "d": (0x38, 0x44, 0x44, 0x28, 0x7F),
    "e": (0x38, 0x54, 0x54, 0x54, 0x18), "f": (0x00, 0x08, 0x7E, 0x09, 0x02),
    "g": (0x18, 0xA4, 0xA4, 0x9C, 0x78), "h": (0x7F, 0x08, 0x04, 0x04, 0x78),
    "i": (0x00, 0x44, 0x7D, 0x40, 0x00), "j": (0x20, 0x40, 0x44, 0x3D, 0x00),
    "k": (0x7F, 0x10, 0x28, 0x44, 0x00), "l": (0x00, 0x41, 0x7F, 0x40, 0x00),
    "m": (0x7C, 0x04, 0x78, 0x04, 0x78), "n": (0x7C, 0x08, 0x04, 0x04, 0x78),
    "o": (0x38, 0x44, 0x44, 0x44, 0x38), "p": (0xFC, 0x18, 0x24, 0x24, 0x18),
    "q": (0x18, 0x24, 0x24, 0x18, 0xFC), "r": (0x7C, 0x08, 0x04, 0x04, 0x08),
    "s": (0x48, 0x54, 0x54, 0x54, 0x24), "t": (0x04, 0x04, 0x3F, 0x44, 0x24),
    "u": (0x3C, 0x40, 0x40, 0x20, 0x7C), "v": (0x1C, 0x20, 0x40, 0x20, 0x1C),
    "w": (0x3C, 0x40, 0x30, 0x40, 0x3C), "x": (0x44, 0x28, 0x10, 0x28, 0x44),
    "y": (0x4C, 0x90, 0x90, 0x90, 0x7C), "z": (0x44, 0x64, 0x54, 0x4C, 0x44),
    "{": (0x00, 0x08, 0x36, 0x41, 0x00), "|": (0x00, 0x00, 0x77, 0x00, 0x00),
    "}": (0x00, 0x41, 0x36, 0x08, 0x00), "~": (0x02, 0x01, 0x02, 0x04, 0x02),
}

# Letras minusculas acentuadas: (letra base, {coluna: bits a acrescentar}).
# Os acentos ocupam as linhas 0-1, que ficam livres acima das minusculas.
_ACENTOS = {
    "á": ("a", {2: 0x02, 3: 0x01}), "é": ("e", {2: 0x02, 3: 0x01}),
    "í": ("i", {2: 0x02, 3: 0x01}), "ó": ("o", {2: 0x02, 3: 0x01}),
    "ú": ("u", {2: 0x02, 3: 0x01}),
    "â": ("a", {1: 0x02, 2: 0x01, 3: 0x02}), "ê": ("e", {1: 0x02, 2: 0x01, 3: 0x02}),
    "ô": ("o", {1: 0x02, 2: 0x01, 3: 0x02}),
    "ã": ("a", {1: 0x02, 2: 0x01, 3: 0x02, 4: 0x01}),
    "õ": ("o", {1: 0x02, 2: 0x01, 3: 0x02, 4: 0x01}),
    "ç": ("c", {2: 0x80}),
}


def glifo(caractere):
    """Retorna as 5 colunas do caractere; sem glifo, usa a letra sem acento ou '?'."""
    if caractere in _FONTE:
        return _FONTE[caractere]
    if caractere in _ACENTOS:
        base, extras = _ACENTOS[caractere]
        colunas = list(_FONTE[base])
        for coluna, bits in extras.items():
            colunas[coluna] |= bits
        return tuple(colunas)
    base = unicodedata.normalize("NFD", caractere)[0]
    return _FONTE.get(base, _FONTE["?"])


def quebrar_linhas(texto, max_caracteres):
    """Quebra o texto em linhas por palavras, sem passar de max_caracteres."""
    linhas = []
    atual = ""
    for palavra in texto.split():
        candidata = palavra if not atual else atual + " " + palavra
        if len(candidata) <= max_caracteres or not atual:
            atual = candidata
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


class Oled(object):
    def __init__(self, modelo="SSD1306", endereco=0x3C, barramento=1, girar=False):
        self.modelo = modelo.upper()
        self.endereco = endereco
        self.barramento = barramento
        self.girar = girar
        self.buffer = bytearray(LARGURA * PAGINAS)

    # --- desenho no framebuffer (nao acessa o hardware) ---

    def limpar(self):
        self.buffer = bytearray(LARGURA * PAGINAS)

    def _pixel(self, x, y):
        if 0 <= x < LARGURA and 0 <= y < ALTURA:
            self.buffer[(y // 8) * LARGURA + x] |= 1 << (y % 8)

    def _caractere(self, caractere, x, y, escala):
        for coluna, bits in enumerate(glifo(caractere)):
            for linha in range(8):
                if bits & (1 << linha):
                    for dx in range(escala):
                        for dy in range(escala):
                            self._pixel(x + coluna * escala + dx, y + linha * escala + dy)

    def escrever(self, texto, x, y, escala=1):
        for i, caractere in enumerate(texto):
            self._caractere(caractere, x + i * 6 * escala, y, escala)

    def escrever_centralizado(self, texto, escala=2):
        """Limpa o buffer e escreve o texto centralizado, quebrando linhas se preciso."""
        self.limpar()
        linhas = quebrar_linhas(texto, LARGURA // (6 * escala))
        altura_linha = 9 * escala
        y = (ALTURA - altura_linha * len(linhas) + escala) // 2
        for linha in linhas:
            largura = len(linha) * 6 * escala - escala
            self.escrever(linha, (LARGURA - largura) // 2, y, escala)
            y += altura_linha

    def como_texto(self):
        """Representacao ASCII do buffer, para conferir o desenho sem o hardware."""
        saida = []
        for y in range(ALTURA):
            saida.append("".join(
                "#" if self.buffer[(y // 8) * LARGURA + x] & (1 << (y % 8)) else "."
                for x in range(LARGURA)))
        return "\n".join(saida)

    # --- acesso ao hardware (I2C) ---

    def _escrever(self, bus, controle, dados):
        # O barramento e compartilhado com o robo: repete em caso de erro de I/O.
        for tentativa in range(TENTATIVAS):
            try:
                bus.write_i2c_block_data(self.endereco, controle, dados)
                return
            except OSError:
                if tentativa == TENTATIVAS - 1:
                    raise
                time.sleep(0.01)

    def _comandos(self, bus, comandos):
        # Um byte de comando por transacao (byte de controle 0x00), exatamente
        # como no diagnostico.py validado no robo.
        for valor in comandos:
            self._escrever_byte(bus, CTRL_COMANDO, valor)

    def _escrever_byte(self, bus, controle, valor):
        for tentativa in range(TENTATIVAS):
            try:
                bus.write_byte_data(self.endereco, controle, valor)
                return
            except OSError:
                if tentativa == TENTATIVAS - 1:
                    raise
                time.sleep(0.01)

    def _sequencia_inicial(self):
        sh1106 = self.modelo == "SH1106"
        comandos = [0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40]
        if sh1106:
            comandos += [0xAD, 0x8B]           # DC-DC interno ligado
        else:
            comandos += [0x8D, 0x14, 0x20, 0x02]   # charge pump ligada, modo de pagina
        comandos += [0xA0, 0xC0] if self.girar else [0xA1, 0xC8]
        comandos += [0xDA, 0x12, 0x81, 0xCF, 0xD9, 0x22 if sh1106 else 0xF1,
                     0xDB, 0x40, 0xA4, 0xA6, 0xAF]
        return comandos

    def iniciar(self):
        """Inicializa o controlador. Levanta OSError se o OLED nao responder."""
        from smbus2 import SMBus
        with SMBus(self.barramento) as bus:
            self._comandos(bus, self._sequencia_inicial())
        time.sleep(0.2)
        self.atualizar()

    def atualizar(self):
        from smbus2 import SMBus
        deslocamento = 2 if self.modelo == "SH1106" else 0
        with SMBus(self.barramento) as bus:
            for pagina in range(PAGINAS):
                self._comandos(bus, [0xB0 | pagina, deslocamento & 0x0F,
                                     0x10 | (deslocamento >> 4)])
                linha = list(self.buffer[pagina * LARGURA:(pagina + 1) * LARGURA])
                for i in range(0, LARGURA, 16):
                    self._escrever(bus, CTRL_DADOS, linha[i:i + 16])

    def apagar_tela(self):
        self.limpar()
        self.atualizar()


def testar_variantes():
    """Mostra o mesmo texto com cada combinacao de controlador/rotacao.

    Anote qual rotulo aparece nitido e na orientacao certa e use-o em
    OLED_MODELO / OLED_GIRAR no main.py.
    """
    variantes = [("SSD1306", False), ("SH1106", False),
                 ("SSD1306", True), ("SH1106", True)]
    for modelo, girar in variantes:
        rotulo = "{} {}".format(modelo, "girado" if girar else "normal")
        print("Mostrando: " + rotulo)
        tela = Oled(modelo=modelo, girar=girar)
        try:
            tela.iniciar()
            tela.escrever_centralizado(rotulo, escala=1)
            tela.atualizar()
        except OSError as erro:
            print("  falhou: {}".format(erro))
            continue
        time.sleep(4)
    print("Fim. Qual rotulo apareceu certo?")


if __name__ == "__main__":
    import sys
    if "--testar" in sys.argv:
        testar_variantes()
    else:
        tela = Oled()
        tela.escrever_centralizado(" ".join(sys.argv[1:]) or "Olá meu jovem!")
        print(tela.como_texto())
