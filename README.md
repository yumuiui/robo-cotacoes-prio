# robo-cotacoes-prio

Lê as cotações do portal de suprimentos da PRIO e joga tudo numa planilha.

Fiz porque copiar cotação na mão é chato e demora. E tem um detalhe que atrapalha: o portal não tem campo para o código da peça. Ele vem perdido no meio da descrição, assim:

```
PHMETRO -13A20PH 999PH METROHM
```

O código é `999PH`. O `-13A20PH` é a faixa de medição, mas tem a mesma cara de código. O robô separa um do outro. Quando não dá para ter certeza, deixa em branco, porque código errado faz você cotar a peça errada.

## Testar

Não precisa de conta. Vem um portal de mentira junto, com dados inventados.

```
pip install -r requirements.txt
python robo.py
```

```
3 cotações na lista, 2 lidas agora, 1 novas não abertas
  9000001 item 10: PN 999PH | METROHM
  9000001 item 20: PN (vazio) | -
  9000002 item 10: PN 9XX-11-2AB-3C | BITZER
  9000002 item 20: PN (vazio) | -
```

A planilha sai em `saida/demo/cotacoes.xlsx`.

## Usar no portal de verdade

Precisa ter conta de fornecedor. Veja antes se os termos do portal deixam usar automação.

```
playwright install chromium
python login.py
python robo.py --prio
```

O `login.py` abre o navegador e você mesmo entra. O robô não guarda sua senha, só a sessão, no arquivo `sessao.json`. Não mande esse arquivo para ninguém, ele dá acesso à sua conta.

O robô só lê. Não aceita cotação, não recusa e não manda proposta.

Abrir uma cotação nova muda a situação dela no portal, e não tem como desfazer. Por isso ele pula as novas. Se quiser que abra, use `--abrir-novas`.

Para deixar rodando de hora em hora no Windows:

```
schtasks /create /tn "Robo de cotacoes" /sc hourly /tr "C:\caminho\da\pasta\rodar.bat"
```

O que aconteceu em cada rodada fica em `saida/rodadas.log`. Se a sessão vencer, vai estar escrito lá. É só rodar o `login.py` de novo.

## Usar IA na leitura

O normal é ler por regras: de graça, e nada sai do seu computador. O problema é que ele só reconhece os fabricantes da lista em `padronizacao.py`.

Se preferir que o Claude leia, copie `.env.exemplo` para `.env` e coloque sua chave:

```
LEITURA=agente
ANTHROPIC_API_KEY=sua-chave
MODELO=claude-opus-5-5
```

Aí o texto das cotações vai para a Anthropic e o uso é cobrado na sua conta. Como IA às vezes inventa, o robô confere se o código, o fabricante e a quantidade estão mesmo no texto. O que não estiver, ele apaga e avisa.

## Se quiser mexer

- `leitura.py` lê as páginas
- `padronizacao.py` acha o código e o fabricante
- `agente.py` é a leitura com IA
- `robo.py` junta tudo e gera a planilha

Os testes rodam com `python -m unittest testes`. Se o portal mudar o layout, é no `leitura.py` que vai quebrar.

Projeto pessoal, sem vínculo com a PRIO nem com quem mantém o portal. Fiz com ajuda do Claude Code. Licença MIT.

Gabriel Rondon
