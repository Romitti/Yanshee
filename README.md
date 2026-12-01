# Robô Yanshee: avisa ao reconhecer rosto e mão

Projeto final da disciplina de **Robótica Humanoide e Inteligência Artificial**.

## Finalidade

O robô humanoide Yanshee (API **YanAPI**) fica monitorando o ambiente pela câmera. Ao ver um **rosto**, fala e escreve **"Rosto detectado"**; ao reconhecer uma **mão** (gesto da YanAPI), fala e escreve **"Mão detectada"**. A fala sai pelo robô e o texto aparece no display OLED da Yanshee Expansion Board. O aceno é opcional (`ACENAR_AO_DETECTAR_ROSTO`).

**Parada de emergência:** o botão CHAVE1 da placa (GPIO21 no esquemático, **BCM 5** no Python) interrompe movimento, fala e reconhecimento na hora e encerra o programa. O LED fica vermelho e o display mostra "PARADO". O robô não volta à pose inicial, para não fazer outro movimento.

Indicação por LED do botão do peito:

- azul piscando: monitorando;
- verde: rosto detectado;
- amarelo: mão detectada.

## Funcionamento

1. Conecta ao robô em `ROBOT_IP`, mostra **"HI GYS"** no display, fala **"Hi Gys!"** e acena (cumprimento), e passa a procurar rostos. Constantes: `FALA_SAUDACAO`, `SAUDACAO_ACENAR`.
2. Em loop, chama `sync_do_face_recognition(type="quantity")` (rostos) e `sync_do_gesture_recognition()` (mãos), cada uma com limite de tempo.
3. Se houver ao menos `LIMIAR_ROSTOS` rostos, ou um gesto diferente de `none`, e o `COOLDOWN` do tipo tiver passado, mostra a mensagem no OLED e a fala.
4. Se o botão de emergência for pressionado, para tudo e encerra;
5. Com `Ctrl+C`, para o reconhecimento, apaga o LED e volta o robô à pose inicial (`reset`).

## Modo sombra

Liga por voz (**"modo sombra"**) ou pela **CHAVE2** (GPIO7 no esquemático, **BCM 4**). Desliga dizendo **"parar"** ou apertando a CHAVE2 de novo.

- **Cabeça:** o robô usa o *tracking* de rosto da YanAPI (`start_face_recognition(type="tracking")`) e acompanha o rosto sozinho.
- **Braços:** ao ver um gesto de mão, executa `raise` (ambos os braços). Quando o gesto some, volta à pose `reset`.`r`n- **Câmera:** ela atende uma tarefa de visão por vez. Por isso o robô **alterna**: segue o rosto por `SOMBRA_TEMPO_SEGUIR` s (2,5 s), pausa o tracking, lê o gesto e retoma. O gesto precisa estar à vista quando a leitura acontece. Para desligar a alternância, `SOMBRA_ALTERNAR = False`.`r`n- **Estabilidade:** com os braços erguidos, o gesto é relido a cada 0,5 s, e os braços só baixam após 3 leituras seguidas sem gesto (`SOMBRA_LEITURAS_PARA_BAIXAR`). Isso evita subir e descer quando a câmera falha uma leitura.`r`n- **Limite:** os braços sobem e descem por movimento pronto (`raise`/`reset`). Não copiam o ângulo do braço da pessoa.
- Enquanto o modo está ativo, o aviso "Rosto/Mão detectada" fica pausado. O LED fica roxo e o OLED mostra "Modo Sombra".

A voz depende do reconhecimento da YanAPI, que pode não entender português. Se não entender, use a CHAVE2. Com `DEBUG = True`, o terminal mostra o que o robô ouviu (`[voz] ouvi: ...`). As frases aceitas ficam em `FRASES_ATIVAR_SOMBRA` e `FRASES_SAIR_SOMBRA`.
## Estrutura

Arquivos:

- [main.py](main.py): programa principal;
- [botao.py](botao.py): vigia os botões (emergência e modo sombra) em uma thread (debounce de ~40 ms), por isso reage mesmo durante um movimento ou fala;
- [oled.py](oled.py): driver do OLED 128x64 (I²C 0x3C) com fonte 5x7 e acentos, compatível com Python 3.5, só smbus2.

Funções do `main.py`:

| Função | Papel |
|---|---|
| `com_seguranca()` | Executa uma chamada da API sem deixar uma exceção derrubar o programa |
| `led()` | Controla o LED do botão do peito |
| `contar_rostos_em()` | Procura a quantidade de rostos no JSON de retorno, em qualquer nível |
| `detectar_rostos()` | Faz o reconhecimento facial e devolve o número de rostos |
| `anunciar()` | Mostra a mensagem no OLED, fala e (opcionalmente) acena |
| `iniciar_tela()` / `escrever_na_tela()` | Inicializa o OLED e escreve a mensagem (ou apaga a tela) |
| `main()` | Conecta, executa o loop de detecção e encerra com segurança |

## Configuração

| Constante | Padrão | Função |
|---|---|---|
| `ROBOT_IP` | `"auto"` | `"auto"` procura o servidor da YanAPI (porta 9090) em 127.0.0.1 e nos IPs do robô. Rodando do PC, use o IP real |
| `LIMIAR_ROSTOS` | `1` | Mínimo de rostos para avisar |
| `COOLDOWN` | `5.0` s | Intervalo mínimo entre dois avisos do mesmo tipo |
| `INTERVALO` | `0.5` s | Pausa do loop quando não há rosto |
| `VELOCIDADE` | `"normal"` | Velocidade do aceno |
| `DEBUG` | `False` | Imprime o retorno bruto da API |
| `MENSAGEM_ROSTO` | `"Rosto detectado"` | Falada e exibida no OLED ao reconhecer um rosto |
| `MENSAGEM_MAO` | `"Mão detectada"` | Falada e exibida no OLED ao reconhecer uma mão |
| `ACENAR_AO_DETECTAR_ROSTO` | `False` | Também acena ao ver um rosto |
| `DETECTAR_MAO` | `True` | Liga o reconhecimento de mão (gestos da YanAPI) |
| `FALAR` | `True` | Fala a mensagem pelo TTS |
| `SAUDACAO_INICIAL` | `"HI GYS"` | Falada e exibida uma vez ao iniciar |
| `TEMPO_LEITURA` | `8.0` s | Tempo máximo esperando a câmera devolver o resultado |
| `OLED_MODELO` | `"SSD1306"` | Controlador do OLED (`"SH1106"` se a tela sair deslocada ou em branco) |
| `OLED_GIRAR` | `False` | Gira a imagem 180° |
| `USAR_BOTAO_EMERGENCIA` | `True` | Ativa o botão de parada (CHAVE1, BCM 5) |`r`n| `USAR_VOZ` | `True` | Ouve "modo sombra" / "parar" |`r`n| `USAR_BOTAO_SOMBRA` | `True` | CHAVE2 (BCM 4) liga/desliga o modo sombra |`r`n| `SOMBRA_ALTERNAR` | `True` | Alterna tracking do rosto e leitura de gesto (a câmera faz uma tarefa por vez) |`r`n| `SOMBRA_TEMPO_SEGUIR` | `2.5` s | Tempo seguindo o rosto entre leituras de gesto |`r`n| `SOMBRA_TEMPO_SEGUIR_ERGUIDO` | `0.5` s | Tempo seguindo o rosto entre leituras, com os braços erguidos |`r`n| `SOMBRA_LEITURAS_PARA_BAIXAR` | `3` | Leituras seguidas sem gesto antes de baixar os braços |`r`n| `MOVIMENTO_BRACOS` | `("raise", "both")` | Movimento dos braços no modo sombra |

## Requisitos

- Robô Yanshee ligado e na mesma rede, se o script rodar fora dele.
- Python 3 com o pacote `YanAPI` instalado.
- Para o OLED: rodar no Raspberry Pi do robô, com `smbus2==0.6.1` (`python3 -m pip install --user smbus2==0.6.1`). Sem ele, o programa segue sem display.
- Para o botão: `RPi.GPIO` (`sudo apt install python3-rpi.gpio`). Sem ele, o programa segue sem botão.

## Execução

```bash
python main.py
```

Se o robô não reagir, defina `DEBUG = True` para ver o retorno da API e conferir o formato do JSON.

**Teste do display** (no robô): `python3 oled.py --testar` mostra 4 variantes (SSD1306/SH1106, normal/girado), 4 s cada. Use a que aparecer nítida em `OLED_MODELO` e `OLED_GIRAR`.

**Teste do reconhecimento de rosto** (no robô): `python3 diagnostico_rosto.py` roda cada passo da câmera com limite de tempo e mostra o retorno bruto da API. Use quando o robô não reconhecer rostos.

**Erro "Connection refused" na porta 9090:** o servidor da YanAPI não está respondendo no endereço usado. O [conexao.py](conexao.py) testa 127.0.0.1 e os IPs do robô e usa o primeiro que responder. Se nenhum responder, o serviço do robô está desligado ou o script roda em outra máquina (defina `ROBOT_IP`).

**IP do robô:** a API fica em `http://[IP_DO_ROBO]:9090/v1/`. Para informar o IP sem editar o código: `python3 main.py 192.168.1.100` (o mesmo vale para `diagnostico_rosto.py`). No robô, `hostname -I` mostra o IP.
