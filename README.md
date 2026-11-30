# Robô Yanshee: aceno ao reconhecer um rosto

Projeto final da disciplina de **Robótica Humanoide e Inteligência Artificial**.

## Finalidade

O robô humanoide Yanshee (API **YanAPI**) monitora o ambiente com **reconhecimento facial**. Ao detectar ao menos um rosto, ele **acena** com a mão direita, **fala** e **escreve "Olá meu jovem!" no display OLED** da Yanshee Expansion Board. Depois espera alguns segundos e volta a monitorar.

**Parada de emergência:** o botão CHAVE1 da placa (GPIO21 no esquemático, **BCM 5** no Python) interrompe movimento, fala e reconhecimento na hora e encerra o programa. O LED fica vermelho e o display mostra "PARADO". O robô não volta à pose inicial, para não fazer outro movimento.

Indicação por LED do botão do peito:

- azul piscando: monitorando;
- verde: rosto detectado, acenando.

## Funcionamento

1. Conecta ao robô em `ROBOT_IP`, fala **"HI GYS"** (também no display) e passa a procurar rostos.
2. Em loop, chama `sync_do_face_recognition(type="quantity")` e conta os rostos retornados.
3. Se a contagem for maior ou igual a `LIMIAR_ROSTOS` e o `COOLDOWN` tiver passado, executa `sync_play_motion(name="wave", direction="right")`.
4. Se o botão de emergência for pressionado, para tudo e encerra;
5. Com `Ctrl+C`, para o reconhecimento, apaga o LED e volta o robô à pose inicial (`reset`).

## Estrutura

Arquivos:

- [main.py](main.py): programa principal;
- [botao.py](botao.py): vigia o botão de emergência em uma thread (debounce de ~40 ms), por isso reage mesmo durante um movimento ou fala;
- [oled.py](oled.py): driver do OLED 128x64 (I²C 0x3C) com fonte 5x7 e acentos, compatível com Python 3.5, só smbus2.

Funções do `main.py`:

| Função | Papel |
|---|---|
| `com_seguranca()` | Executa uma chamada da API sem deixar uma exceção derrubar o programa |
| `led()` | Controla o LED do botão do peito |
| `contar_rostos_em()` | Procura a quantidade de rostos no JSON de retorno, em qualquer nível |
| `detectar_rostos()` | Faz o reconhecimento facial e devolve o número de rostos |
| `acenar()` | Acende o LED verde e executa o movimento `wave` |
| `iniciar_tela()` / `escrever_na_tela()` | Inicializa o OLED e escreve a mensagem (ou apaga a tela) |
| `main()` | Conecta, executa o loop de detecção e encerra com segurança |

## Configuração

| Constante | Padrão | Função |
|---|---|---|
| `ROBOT_IP` | `"auto"` | `"auto"` procura o servidor da YanAPI (porta 9090) em 127.0.0.1 e nos IPs do robô. Rodando do PC, use o IP real |
| `LIMIAR_ROSTOS` | `1` | Mínimo de rostos para acenar |
| `COOLDOWN` | `5.0` s | Intervalo mínimo entre dois acenos |
| `INTERVALO` | `0.5` s | Pausa do loop quando não há rosto |
| `VELOCIDADE` | `"normal"` | Velocidade do aceno |
| `DEBUG` | `False` | Imprime o retorno bruto da API |
| `MENSAGEM` | `"Olá meu jovem!"` | Texto exibido no OLED e falado |
| `FALAR` | `True` | Fala a mensagem pelo TTS |
| `SAUDACAO_INICIAL` | `"HI GYS"` | Falada e exibida uma vez ao iniciar |
| `TEMPO_LEITURA` | `3.0` s | Tempo esperando a câmera devolver a contagem de rostos |
| `OLED_MODELO` | `"SSD1306"` | Controlador do OLED (`"SH1106"` se a tela sair deslocada ou em branco) |
| `OLED_GIRAR` | `False` | Gira a imagem 180° |
| `USAR_BOTAO_EMERGENCIA` | `True` | Ativa o botão de parada (CHAVE1, BCM 5) |

## Requisitos

- Robô Yanshee ligado e na mesma rede, se o script rodar fora dele.
- Python 3 com o pacote `YanAPI` instalado.
- Para o OLED: rodar no Raspberry Pi do robô, com `smbus2==0.6.1` (`python3 -m pip install --user smbus2==0.6.1`). Sem ele, o programa segue sem display.
- Para o botão: `RPi.GPIO` (`sudo apt install python3-rpi.gpio`). Sem ele, o programa segue sem botão.

## Execução

```bash
python main.py
```

Se o robô não acenar, defina `DEBUG = True` para ver o retorno da API e conferir o formato do JSON.

**Teste do display** (no robô): `python3 oled.py --testar` mostra 4 variantes (SSD1306/SH1106, normal/girado), 4 s cada. Use a que aparecer nítida em `OLED_MODELO` e `OLED_GIRAR`.

**Teste do reconhecimento de rosto** (no robô): `python3 diagnostico_rosto.py` roda cada passo da câmera com limite de tempo e mostra o retorno bruto da API. Use quando o robô não reconhecer rostos.

**Erro "Connection refused" na porta 9090:** o servidor da YanAPI não está respondendo no endereço usado. O [conexao.py](conexao.py) testa 127.0.0.1 e os IPs do robô e usa o primeiro que responder. Se nenhum responder, o serviço do robô está desligado ou o script roda em outra máquina (defina `ROBOT_IP`).

**IP do robô:** a API fica em `http://[IP_DO_ROBO]:9090/v1/`. Para informar o IP sem editar o código: `python3 main.py 192.168.1.100` (o mesmo vale para `diagnostico_rosto.py`). No robô, `hostname -I` mostra o IP.
