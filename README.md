![Robô de cotações: a descrição "PHMETRO -13A20PH 999PH METROHM" com produto, medida, part number e fabricante identificados](imagens/capa.png)

# Robô de cotações do portal da PRIO

Quem fornece para a PRIO abre cotação por cotação no portal e copia item por item. O código da peça vem escondido no meio da descrição.

Este robô faz essa leitura e entrega uma planilha com tudo separado.

![Planilha gerada pelo robô, com cotação, item, part number, fabricante, descrição, quantidade e data limite](imagens/planilha.png)

<sub>Resultado do exemplo que vem no projeto. Os dados são inventados, e as cores são só para destacar.</sub>

## Teste agora, sem ter conta

```bash
pip install -r requirements.txt
python robo.py
```

O projeto traz um portal fictício. O robô lê as cotações dele e salva `saida/demo/cotacoes.xlsx`.

## Como funciona

```mermaid
flowchart LR
    A[Portal] --> B[Leitura da página]
    B -->|regras| C[Padronização]
    B -->|agente de IA| D[Conferência com o texto original]
    C --> E[Planilha]
    D --> E
```

| Etapa | O que faz | Arquivo |
|---|---|---|
| **Leitura** | Acha as cotações na página e separa prazo, item e quantidade | `leitura.py` |
| **Padronização** | Separa part number e fabricante de medidas, materiais e roscas | `padronizacao.py` ou `agente.py` |
| **Registro** | Guarda o que já leu, para não abrir a mesma cotação duas vezes | `robo.py` |
| **Planilha** | Entrega tudo com as mesmas colunas | `robo.py` |

### Na dúvida, fica vazio

| Como vem no portal | Part number | Por quê |
|---|---|---|
| `COMPRESSOR,9XX-11-2AB-3C,BITZER` | `9XX-11-2AB-3C` | está ao lado do fabricante |
| `ABRACADEIRA PA66 PT 65MM 240MM` | vazio | PA66 é material, o resto são medidas |
| `VALVULA ESF 2POL AC A105N` | vazio | A105N é o tipo do aço |

Um campo vazio custa uma pergunta. Um código errado faz cotar a peça errada.

## Use no portal real

Você precisa de uma conta de fornecedor. Confira antes se os termos do portal permitem automação.

```bash
playwright install chromium
python login.py
python robo.py --prio
```

- **Você faz o login**, na janela do navegador. O robô não guarda a sua senha.
- **O robô só lê.** Não aceita, não recusa e não envia proposta.
- **Cotação nova só abre com `--abrir-novas`**, porque abrir muda a situação dela no portal.
- **O arquivo `sessao.json` dá acesso à sua conta.** Não compartilhe.

<details>
<summary><b>Rodar de hora em hora no Windows</b></summary>

<br>

O `rodar.bat` lê o portal real e anota cada rodada em `saida/rodadas.log`. Para agendar:

```bat
schtasks /create /tn "Robo de cotacoes" /sc hourly /tr "C:\caminho\da\pasta\rodar.bat"
```

Quando a sessão do portal vencer, o registro avisa. Rode `python login.py` de novo.

</details>

## Leitura com agente de IA

Se quiser, o Claude lê as cotações no lugar das regras. Copie o `.env.exemplo` com o nome `.env` e preencha:

```ini
LEITURA=agente
ANTHROPIC_API_KEY=sua-chave
MODELO=claude-opus-5-5
```

| | Regras | Agente |
|---|---|---|
| **Custo** | nenhum | cobrado na sua chave |
| **Texto da cotação** | fica no computador | é enviado para a Anthropic |
| **Fabricantes** | só os da lista | os que estiverem no texto |

O robô confere se part number, fabricante e quantidade aparecem no texto original e apaga o que não aparecer.

A chave fica em texto simples no `.env` do seu computador. Não compartilhe o arquivo e defina um limite de gasto na sua conta.

## Testes

```bash
python -m unittest testes -v
```

## Limites

- Se o portal mudar o layout, a leitura precisa de ajuste.
- No modo regras, a lista de fabricantes é curta. Inclua os seus em `padronizacao.py`.

---

Feito por **Gabriel Rondon**, com apoio do Claude Code.

Licença [MIT](LICENSE): pode usar, modificar e distribuir, mantendo o aviso de autoria.

Projeto pessoal e independente, sem vínculo com a PRIO nem com a empresa que mantém o portal.
