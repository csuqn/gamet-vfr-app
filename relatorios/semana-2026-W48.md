# Relatório semanal — 2026-W48 (23 a 29 de Novembro de 2026)

Sexta semana completa do processo com agentes. Comparo com a W47.

**Fontes:**
- os relatórios diários de 23 a 29-nov e as respectivas "Métricas";
- a comparação de hoje (30-nov), que cobre os GAMETs 290900, 291500 e 292100;
- os PRs #67 a #75 e os comentários do revisor;
- o histórico de `main` e de `dados`;
- `gamets/`, `sigmets/` e `falhas.log`;
- o relatório da W47.

## a. Resumo executivo

- **A leitura da app continua fiável.** Em 25 GAMETs e 1300 comparações ponto a ponto, o parser e o piloto às cegas concordaram em **100%**, como na W47. Não houve nenhum erro do parser, optimista ou pessimista, nem nenhum erro do piloto.
- **Houve uma mudança de leitura e quatro de apresentação**, todas pedidas por ti:
  - **7.1** (#70): `MT ABV nnnHFT AMSL` na SFC VIS só conta no relevo. Era um formato novo e ambíguo, apanhado a 25-nov.
  - **7.2 / 7.2.1 / 7.2.2** (#72–#74): precipitação e intervalo da base no briefing, legenda e notas de alcance mais claras.
  - **7.3** (#75): alcance da zona numa tabela com as horas. Entrou a 30-nov, já fora da semana.
- **Merge automático:** 3 PRs, todos só de testes (#67, #69, #71), com o revisor APROVADO e o CI verde. Não houve reversões. O revisor **rejeitou** a 1.ª versão da 7.1, que tinha um caminho optimista no SIG CLD, e aprovou a correcção.
- **A recolha teve o maior buraco desde o início.** O certificado TLS do IPMA falhou durante ~24 h (25 e 26-nov) e ficaram de fora do arquivo 4 GAMETs (um deles colado à mão) e os SIGMET desse período. A 29-nov houve mais 5 h 30 min de `ConnectTimeout`. As duas falhas são do IPMA.
- **O ponto fraco continua a ser os testes do arquivo:** o CI não os corre. Foram mais 3 PRs só de testes nesta semana. Hoje há mais 2 falhas na suite local com `dados/`, causadas pelos boletins de 29-nov (ver o diário de 30-nov). Decidiste a 24-nov manter o processo assim.
- **Recomendação principal:** manter o merge automático tal como está. Na W49, acompanhar a 7.1 e a 7.3 com boletins reais.

## b. Recolha

| Dia | GAMETs | AMD/COR | SIGMET | AIRMET | Linhas em `falhas.log` | Falhas de ligação |
|---|---|---|---|---|---|---|
| 23 | 4 | 0 | 0 | 0 | 12 | 0 |
| 24 | 4 | 0 | 4 (U01 240330, I01, U02 240730, I02) | 0 | 12 | 0 |
| 25 | 2 | 0 | 1 (U01 250300) | 0 | 45 | 41 (`SSLError`, desde as 14:13Z) |
| 26 | 3 (1 COR colado à mão) | 1 | 0 | 0 | 63 | 60 (`SSLError`, até às 14:25Z) |
| 27 | 4 | 0 | 1 (U01 271055) | 0 | 11 | 0 |
| 28 | 4 | 0 | 0 | 0 | 9 | 0 |
| 29 | 4 | 0 | 2 (U01 291920, U02 292320) | 0 | 30 | 20 (`ConnectTimeout`, 07:47–13:18Z) |
| **Total** | **25** | **1** | **8** | **0** | **182** | **121** |

- **Buracos.**
  - Faltam no arquivo os GAMETs **251500, 252100 e 260300**, e o 260900 original. Este último existe só como o COR colado à mão (`…_manual.txt`).
  - Faltam também os SIGMET/AIRMET emitidos entre as 14:13Z de 25-nov e as 14:25Z de 26-nov, se os houve. Não há forma de o saber a partir do arquivo.
  - A causa foi o certificado de `brief-ng.ipma.pt`: o teu Chrome também o rejeitava.
- **29-nov.** 20 voltas seguidas com `ConnectTimeout` (07:47–13:18Z). O GAMET 290900 só foi recolhido às 13:21Z, mas foi recolhido. Um SIGMET emitido e terminado dentro dessa janela teria ficado de fora; não há sinal de nenhum.
- As outras linhas do `falhas.log` são "O IPMA respondeu, mas sem GAMET do LPPC", nos ~30–45 min antes de cada emissão.
- **`sigmets/desconhecidos/`:** não existe.
- **Workflows.**
  - "Recolha GAMET LPPC": activo, e a cadeia de execuções não parou, mesmo durante as falhas do IPMA.
  - "Testes": verde no main em todos os merges.
  - "Publicar NiceGUI": activo.

## c. Qualidade da app

### Erros encontrados

| Gravidade | Erro | Boletim real | Estado |
|---|---|---|---|
| — | Nenhum erro do parser confirmado pelo piloto | — | — |
| Formato novo e ambíguo (sem desacordo nos pontos) | `MT ABV 035HFT AMSL 0200-5000M SN` a meio da SFC VIS: o valor de montanha ficava em toda a área e com o LCA | GAMETs 241500, 242100, 250300 e 250900 | Corrigido na **7.1** (#70), com a tua decisão. Mudam LPCB, LPPN e LP57, de MARGINAL para NO-GO |
| MENOR (gralha do IPMA, falha em voz alta) | `SFC WIND:` com uma VIS lá dentro | 230900 | Decidiste não alterar (24-nov); não voltou a aparecer |
| MENOR (apresentação) | O alerta "SIGMET APLICÁVEL (I01)" aparece ao lado de "I01 já não está em vigor" | 240900 com o I01 expirado | Anotado, sem correcção |
| MENOR (apresentação) | Motivo ICE/TURB SEV com `FLaaa/bbb` (sem o 2.º FL) aparece sem a camada | — (sem caso SEV real) | Anotado |
| MENOR (só testes) | Conjuntos fixos do arquivo desactualizados | 230900, 212100, 250300, U01 271055 | #67, #69, #71 |

### Formatos novos

- `MT ABV nnnHFT AMSL` / `nnnnFT AMSL` dentro da SFC VIS (24 e 25-nov). É lido desde a 7.1, com lista branca. Nos outros campos a app avisa "MT ABV não interpretado".
- `SFC WIND:` com conteúdo de VIS e `N OF N2300` (23-nov).
- SIGMETs condicionais reais lidos pela 7.0:
  - U01 240330 (FL180) e U02 240730 (FL160) dão GO COND.;
  - U01 250300 (FL180) dá GO COND.;
  - I01 240700 (FL080) e I02 241100 (FL070) continuam NO-GO, porque o limite inferior está abaixo do FL100.
- SIGMETs altos (só informativos, 6.0): U01 271055 (FL350/370), U01 291920 (FL300/430) e U02 292320 (FL300/400).

### Fenómenos ainda não cobertos

- Uma VIS escrita dentro de `SFC WIND` (como em 23-nov): a app avisa, mas não a usa na decisão.
- `MT ABV` fora da SFC VIS: fica como na 7.0, com aviso.
- Nomes de campo desconhecidos sem `:`: continuam em silêncio. Não há nenhum caso no arquivo.

### Padrões repetidos

- **Nevoeiro e nuvem baixa LCA quase todos os dias** (anticiclone sobre a Península).
  - Os pilotos perguntam em quase todos os GAMETs se o LCA devia atenuar a base de 200 ft. Aplicam a regra escrita (NO-GO), como a app, e por isso não há desacordo.
  - A pergunta já se repete há duas semanas.
- **`LAN AND COT`**: os pilotos lêem-no sempre como união, como a app.

## d. Avaliação do processo com agentes

| Métrica | W48 | W47 |
|---|---|---|
| GAMETs analisados | 25 | 28 |
| Comparações ponto a ponto | 1300 | 1456 |
| Concordância parser × piloto | **100%** (0 desacordos) | 100% |
| Parser optimista / pessimista / piloto / ambíguo | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Taxa de falsos alarmes (erros do piloto ÷ diferenças) | n/a (0 diferenças) | n/a |
| Erros do parser apanhados só pelo piloto | 0 | 0 |
| Formatos ambíguos levantados pelo piloto | 1 (`MT ABV`, 25-nov) | 0 |
| Agentes lançados (diários) | ~34: ~27 piloto, 2 editor, 5 revisor, 0 comparador | ~46 |
| Agentes que falharam ou deram resposta incompleta | 0 | 0 |
| Tempo por tarefa diária | 27–120 min | 25–55 min |

- **Os pilotos ficaram às cegas.** Cada piloto recebeu só o texto do GAMET e o caminho do repositório. Todos dizem que só leram o `CLAUDE.md` e as coordenadas do `app.py`.
- **Valor acrescentado.**
  - Não houve erros do parser para apanhar.
  - O caso `MT ABV` foi apanhado pelo `analisar.py` e pela leitura dos boletins. O piloto confirmou a ambiguidade, mas não gerou desacordo nos pontos.
  - Desde 20-nov as contagens vêm do `comparar_piloto.py`, e não houve nenhuma tabela com código 2.
- **Custo.** O comparador não foi lançado em nenhum dia, porque não houve diferenças. O tempo maior das tarefas vem da suite completa, que demora ~30–60 min, e do editor e do revisor, que a correm também.

## e. Merge automático, PR a PR

| PR | O quê | Entrou como | Revisor | Comparação de versões |
|---|---|---|---|---|
| #67 | Testes: conjuntos fixos do 230900 e do 212100 | **Automático** (24-nov) | APROVADO | 0 / 0 (motor igual) |
| #68 | CI com o arquivo (g.1 da W47) e GAMETs NIL sem piloto (g.3) | Fechado sem merge, por decisão tua (24-nov) | — | — |
| #69 | Testes: conjunto fixo da janela da Secção II do 250300 | **Automático** (25-nov) | APROVADO | 0 / 0 |
| #70 | 7.1: `MT ABV` só no relevo, só na SFC VIS | Por ti (mudança de leitura) | **REJEITADO** (e06475f) → APROVADO (3624517) | 0 mais permissivas, 9 mais severas (LPCB, LPPN e LP57 × 3) |
| #71 | test_v60: U01 271055 no conjunto fixo dos SIGMETs altos | **Automático** (28-nov) | APROVADO | 0 / 0 |
| #72 | 7.2: precipitação e intervalo da base | Por ti (apresentação) | — (não exigido) | 0 / 0 |
| #73 | 7.2.1: legenda | Por ti (apresentação) | — | só texto |
| #74 | 7.2.2: notas de alcance | Por ti (apresentação) | — | só texto |
| #75 | 7.3: alcance em tabela (30-nov, 01:48Z) | Por ti (apresentação) | — | 0 / 0 |

- **Reversões:** 0. O main ficou verde depois de cada merge.
- **Qualidade do revisor.**
  - No #70 rejeitou a 1.ª versão com um caso concreto: `SIG CLD:LAN BKN 010/030HFT AGL MT ABV 035HFT AMSL OBSC` perdia a base e passava de NO-GO a GO/MARGINAL em 29 pontos.
  - A versão final limitou a regra à SFC VIS e passou a usar uma lista branca.
  - Não aprovou nada que não devesse.
- **Decisões mais permissivas.**
  - Na comparação de versões: **0** nesta semana.
  - A 7.1 é mais permissiva **só por leitura**, fora do relevo (o valor de montanha deixa de contar no vale). Aceitaste isso a 25-nov. No arquivo não muda nenhum ponto nesse sentido.

## f. Riscos e incidentes

- **Não conheço nenhum caso em que a app tenha estado mais permissiva do que devia.**
- **A falha do certificado do IPMA (~24 h, 25 e 26-nov)** foi o maior risco da semana.
  - A app publicada usa a mesma ligação. Durante esse tempo não conseguia trazer o GAMET nem os SIGMETs de agora e caía no recurso ao arquivo, que também estava parado.
  - A app mostra o diagnóstico da falha, e não um GO silencioso. Mesmo assim, um SIGMET emitido nessas horas nunca chegou à app.
- **Mudanças em que a app ficou mais permissiva de propósito:**
  - **7.0 (GO COND.):** aplicada a 3 SIGMETs reais nesta semana, todos em áreas já GO ou fora do continente. Manteve NO-GO nos dois SIGMETs de gelo com limite abaixo do FL100.
  - **7.1 (`MT ABV`):** só por leitura e só fora do relevo, aceite por ti.
- **Testes do arquivo fora do CI.** As falhas só aparecem no diário da manhã seguinte. Não afectam a app publicada, mas deixam o main "verde" no GitHub com a suite local vermelha durante horas.

## g. Recomendações

1. **Manter o merge automático tal como está.** Só entraram PRs de testes, todos aprovados, e nenhum foi revertido. Nas mudanças de regra, o revisor no PR continua a apanhar caminhos optimistas (#58 na W47, #70 nesta semana).
2. **Base LCA < 500 ft.** A pergunta dos pilotos repete-se há duas semanas. Proponho uma linha no `CLAUDE.md` a dizer explicitamente que o LCA não atenua a base (é só uma nota; a regra fica igual). Assim o piloto deixa de a levantar como dúvida em cada GAMET. Decides tu.
3. **Testes do arquivo.** Decidiste a 24-nov não os pôr no CI. A tarefa diária continua a actualizar os conjuntos fixos, com o revisor. Fica só registado que o custo continua: 3 PRs nesta semana e mais um hoje.
4. **Prioridades para a W49:**
   - acompanhar a 7.3 (tabela das horas) no telemóvel com boletins reais;
   - ver se o `MT ABV` volta a aparecer noutros campos (hoje dá o aviso "MT ABV não interpretado");
   - continuar a registar as falhas do IPMA, só como informação.

## h. Decisões do Duarte

**Tomadas nesta semana:**
- 24-nov: VIS escrita em `SFC WIND` (230900): não alterar; corrigir só se voltar a aparecer.
- 24-nov: testes do arquivo no CI (g.1) e GAMETs NIL sem piloto (g.3): não alterar o processo (#68 fechado sem merge).
- 25-nov: `MT ABV` → opção (c) com (d), com o corte do relevo em ≥ 3500 ft; merge do #70 (7.1).
- 26-nov: confirmaste que o certificado de `brief-ng.ipma.pt` era rejeitado pelo próprio browser. Não se desliga a verificação TLS do nosso lado.
- 29-nov: precipitação e intervalo da base no briefing (7.2), legenda (7.2.1), notas de alcance (7.2.2). A base mostrada no quadro é só a camada mais baixa, ao critério do Claude.

**Já depois da semana:**
- 30-nov: alcance em tabela com as horas (7.3, #75).

**Pendentes:**
- g.2: uma nota no `CLAUDE.md` sobre a base LCA (opcional).
