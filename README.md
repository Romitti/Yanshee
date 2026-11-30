# Robô Yanshee: aceno ao reconhecer um rosto

Projeto final da disciplina de **Robótica Humanoide e Inteligência Artificial**.

## Finalidade

O robô humanoide Yanshee (API **YanAPI**) monitora o ambiente com **reconhecimento facial**. Ao detectar ao menos um rosto, ele **acena** com a mão direita. Depois espera alguns segundos e volta a monitorar.

Indicação por LED do botão do peito:

- azul piscando: monitorando;
- verde: rosto detectado, acenando.

## Funcionamento

1. Conecta ao robô em `ROBOT_IP`.
2. Em loop, chama `sync_do_face_recognition(type="quantity")` e conta os rostos retornados.
3. Se a contagem for maior ou igual a `LIMIAR_ROSTOS` e o `COOLDOWN` tiver passado, executa `sync_play_motion(name="wave", direction="right")`.
4. Com `Ctrl+C`, para o reconhecimento, apaga o LED e volta o robô à pose inicial (`reset`).

## Estrutura

Script único, [main.py](main.py):

| Função | Papel |
|---|---|
| `com_seguranca()` | Executa uma chamada da API sem deixar uma exceção derrubar o programa |
| `led()` | Controla o LED do botão do peito |
| `contar_rostos_em()` | Procura a quantidade de rostos no JSON de retorno, em qualquer nível |
| `detectar_rostos()` | Faz o reconhecimento facial e devolve o número de rostos |
| `acenar()` | Acende o LED verde e executa o movimento `wave` |
| `main()` | Conecta, executa o loop de detecção e encerra com segurança |

## Configuração

| Constante | Padrão | Função |
|---|---|---|
| `ROBOT_IP` | `"127.0.0.1"` | IP do robô. Use o IP real se rodar do PC |
| `LIMIAR_ROSTOS` | `1` | Mínimo de rostos para acenar |
| `COOLDOWN` | `5.0` s | Intervalo mínimo entre dois acenos |
| `INTERVALO` | `0.5` s | Pausa do loop quando não há rosto |
| `VELOCIDADE` | `"normal"` | Velocidade do aceno |
| `DEBUG` | `False` | Imprime o retorno bruto da API |

## Requisitos

- Robô Yanshee ligado e na mesma rede, se o script rodar fora dele.
- Python 3 com o pacote `YanAPI` instalado.

## Execução

```bash
python main.py
```

Se o robô não acenar, defina `DEBUG = True` para ver o retorno da API e conferir o formato do JSON.