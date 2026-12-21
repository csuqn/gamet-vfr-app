# Relatório semanal — 2026-W51 (14 a 20 de dezembro de 2026)

Fontes: os relatórios diários de 14 a 21-dez, o histórico de `main` e de `dados`, os PRs #83 a #86 e os comentários neles, as execuções do workflow "Testes" e o relatório da W50.

Os números contam os **GAMETs recolhidos de 14 a 20-dez** (27). Os três últimos (200900, 201500, 202100) foram analisados hoje.

## a. Resumo executivo

- **A app está fiável.** No pior caso do período, parser e pilotos concordaram em **1404/1404** pontos, a quinta semana seguida sem diferenças. Não se confirmou nenhuma decisão optimista.
- **A comparação nova, do fim do período, já deu resultado.** Concordância de **1329/1352 (98,3%)**. As 23 diferenças são de um só GAMET (200900) e de uma só causa, e a app foi mais severa do que devia.
- **Essa causa é a decisão que peço esta semana:** ler ou não o `MT ABV 050HFT AMSL` quando vem logo a seguir à área (g.2).
- **Entraram 4 PRs**, todos com o check verde e o revisor APROVADO, com 0 decisões mais permissivas e 0 reversões. As versões novas foram a 7.5 e a 7.5.1.
- **Primeira prova a sério dos SIGMETs em níveis de voo VFR:** 18 SIGMETs na semana, 4 dos quais deram NO-GO na sua área e 7 têm o limite inferior entre o FL150 e o FL180, a faixa do GO COND. Todos foram lidos bem.
- **Recomendação principal:** manter o merge automático e decidir o `MT ABV`.

## b. Recolha

| Dia | GAMETs (AMD/COR) | SIGMET / AIRMET | Linhas no `falhas.log` | Falhas de ligação ao IPMA |
|---|---|---|---|---|
| 14-dez (seg) | 4 (0) | 4 / 0 | 8 | 0 |
| 15-dez (ter) | 4 (0) | 0 / 0 | 11 | 0 |
| 16-dez (qua) | **3** (0) | 2 / 0 | 29 | 0 |
| 17-dez (qui) | 4 (0) | 2 / 0 | 8 | 0 |
| 18-dez (sex) | 4 (0) | 0 / 0 | 12 | 0 |
| 19-dez (sáb) | 4 (0) | 7 / 0 | 13 | 0 |
| 20-dez (dom) | 4 (0) | 3 / 0 | 8 | 0 |
| **Total** | **27 (0)** | **18 / 0** | 89 | **0** |

- **Um buraco: o GAMET 160900/161500 nunca apareceu na página do IPMA.** A recolha esteve a funcionar e registou "respondeu, mas sem GAMET" de 15 em 15 min, das 09:06 às 14:39Z de 16-dez. É do lado do IPMA; fica como informação.
- **As 89 linhas do `falhas.log`** são todas "o IPMA respondeu, mas sem GAMET do LPPC": as desse buraco e as normais antes de cada emissão. Na W50 tinha havido 20 `ConnectTimeout`; nesta semana, nenhum.
- **Workflows:** "Recolha GAMET LPPC" activo e em cadeia toda a semana. "Testes" com 9 execuções, todas verdes. "Publicar protótipo NiceGUI" activo.
- `sigmets/desconhecidos/` não existe.

## c. Qualidade da app

**Problemas da semana:**

| Data | Gravidade | Boletim | Causa | Estado |
|---|---|---|---|---|
| 14-dez | CRÍTICO atenuado (vinha da W50) | 120900 de 12-dez e 020900 de 2-dez | Com texto não lido, o «Resto do período» podia ficar mais brando do que o pior caso | **Corrigido** na 7.5 (#84), a teu pedido |
| 14-dez | MENOR (só testes) | — | `test_v71` dependia da hora | **Corrigido** (#83). A 7.5 corrigiu o mesmo no `test_v48` e no `test_v49` |
| 18-dez | MENOR; optimista noutros textos | 171500: `N OF N39300` | Coordenada com algarismos a mais, cortada em silêncio. Aqui a leitura estava certa; `S OF N33900` fazia desaparecer o fenómeno | **Corrigido** na 7.5.1 (#86), com a tua opção 1 |
| 19 a 21-dez | MENOR (app mais severa) | 190900 a 200900: `N OF N3900 MT ABV 050HFT AMSL …` | A 7.1 só lê o `MT ABV` depois de um valor e só na SFC VIS | **À espera da tua decisão** |
| 20-dez | MENOR (só texto) | 191500 com `SIGMET APPLICABLE:U02` | Com o U02 já terminado e o U05 em vigor, o aviso dá ao U02 o nível do U05 | Pendente; as decisões estão certas |

**Formatos novos do IPMA:**
- `N39300` — já é lido, com aviso.
- `MT ABV nnnHFT AMSL` logo a seguir à área, na VIS e no SIG CLD — não é lido como relevo; conta em toda a área, com aviso.
- `MT OBSC:… LCA ABV 010HFT AMSL` (16 e 17-dez) — lido como MT OBSC, NO-GO. Leitura conservadora, igual à dos pilotos.
- `S OF LINE N3610 - N3900 W00700` (18-dez, falta uma longitude) — toda a FIR, com aviso. Era só ICE MOD.
- `LCA LCA BKN …` — lido sem problema.

**SIGMETs — 18, o que a app fez:**

| Limite inferior | Nº | Boletins | Efeito |
|---|---|---|---|
| Superfície ou abaixo do FL100, ou trovoada | 4 | U02, I01 e U04 de 19-dez; T01 de 20-dez | NO-GO na área, faixa ACTIVO |
| FL100 a FL195 | 7 | U01 de 16-dez; U01, U03, U05 e U06 de 19-dez; U01 e U02 de 20-dez | GO COND. na área (U01 e U03 de 19-dez ficam fora da área do GAMET) |
| Acima do FL195 | 7 | 4 de 14-dez; U02 de 16-dez; U01 e U02 de 17-dez | Informativo |

Era a prioridade da W50 (ver a 7.0 com boletins fora do arquivo congelado). Está cumprida: a regra comportou-se como decidiste.

**Ainda não coberto:**
- `MT ABV` a seguir à área e fora da SFC VIS;
- coordenadas de 4 algarismos impossíveis (`S OF N3390`), descartadas em silêncio — nenhum caso no arquivo (levantado pelo revisor do #86);
- algarismos a mais no 2.º limite de um `BTN` e nos SIGMET;
- `EXC`/`OR` sem `LINE`; nome de campo desconhecido sem `:`; qualificadores só com graus no GAMET.

**Padrão:** a semana começou com nevoeiro de anticiclone e acabou com frentes. Muitos GAMETs ficaram a 52 NO-GO por um só fenómeno sem área (TURB SEV, MT OBSC). Nesses, a concordância no pior caso diz pouco sobre as áreas dos outros fenómenos.

## d. Avaliação do processo com agentes

| | W50 | W51 |
|---|---|---|
| GAMETs comparados | 28 | 27 |
| Pontos comparados, pior caso | 1456 | 1404 |
| Concordância no pior caso | 100% | **100%** |
| Concordância no fim do período | — (não existia) | **98,3%** (1329/1352, 26 GAMETs) |
| Diferenças: optimista / pessimista / erro do piloto / ambíguo / por desenho | 0 / 0 / 0 / 0 / — | 0 / **23 (1 causa)** / 0 / 0 / 0 |
| Falsos alarmes (erros do piloto ÷ diferenças) | — | 0% (0/23) |
| Erros do parser apanhados pelos pilotos e não pelo `analisar.py` | 0 | 0 |
| Erros do parser apanhados pelo `analisar.py` | 1 | 2 (`N39300`, `MT ABV`) |
| Agentes que falharam ou deram resposta incompleta | 0 | 0 |
| Tabelas com código 2 | 0 | 0 |
| Tempo das tarefas diárias | 35–65 min (2 h 15 com correcção) | 35–55 min |

O fim do período só se compara desde o relatório de 15-dez, por isso são 26 GAMETs e não 27.

- **Agentes lançados:** 27 pilotos, 1 comparador (hoje, para o 200900) e 4 revisores (#83 a #86). O #86 teve também um `editor`. Os relatórios não registam se o #84 e o #85, feitos fora da tarefa diária, o usaram.
- **Valor acrescentado dos pilotos:**
  - Continuam sem encontrar um erro que o `analisar.py` não assinale. Nos dois casos da semana, o script já tinha dado o alerta.
  - O que trouxeram de novo foi **medir o efeito**: o script dizia "MT ABV não interpretado", e a coluna «Fim do período» mostrou que isso mudava 23 aeródromos. No pior caso não se via nada, porque a turbulência severa tapava tudo.
- **Os pilotos ficaram às cegas.** Os de hoje receberam só o caminho do ficheiro do GAMET, copiado para uma pasta à parte dos relatórios, e o do repositório. **Uma ressalva:** o `CLAUDE.md`, que têm de ler por causa das regras, também descreve como a app lê cada formato. O piloto do 200900 viu lá o tratamento do `MT ABV`; escolheu a leitura do boletim e disse-o, mas a exposição existe (g.4).

## e. Merge automático, PR a PR

Em todos: check "Testes" verde antes e depois, revisor APROVADO em comentário no PR, nenhuma decisão mais permissiva.

- **#83 — testes do `test_v71` sem depender da hora.** Merge automático a 14-dez 08:44Z. Só testes; o revisor reproduziu a falha com a hora simulada.
- **#84 — 7.5: o texto não lido segura o «Resto do período».** Entrou a 14-dez 15:46Z. É mudança de regra, pedida por ti (g.3 da W50), com o veredicto no PR antes do merge, como manda a regra de 16-nov.
  - Comparação em 242 GAMETs: 0/0 na decisão principal.
  - O revisor mediu também o resto: 0 casos menos severos; os mais severos estão todos dentro da área do texto não lido.
- **#85 — comparar também o fim do período.** Entrou a 14-dez 15:58Z, pedido por ti (g.4 da W50). Não mexe na app. Foi provado com o 120900: a 7.4.2 daria "app mais permissiva" em 7 pontos.
- **#86 — 7.5.1: coordenada com algarismos a mais.** Entrou a 18-dez 11:43Z, depois de escolheres a opção 1. Comparação em 256 GAMETs: 0/0, com e sem `--indice`.
- **"[Precisa do Duarte]":** nenhum PR. As dúvidas da semana (`N39300`, `MT ABV`) foram apresentadas como perguntas, sem PR.
- **Reversões:** 0.
- **Decisões mais permissivas por provar:** 0.

**Qualidade dos veredictos:** não encontrei nada aprovado que não devesse ter sido. O revisor foi além da suite: gerou casos próprios, simulou horas e corrigiu a contagem de testes do `CLAUDE.md`. Deixou três observações por tratar, nenhuma com efeito nas decisões actuais:
- a tabela de alcance do PDF pode dizer "já passou" sobre algo que a 7.5 ainda conta (#84);
- o texto do aviso quando um CB vem depois de uma coordenada com algarismos a mais (#86);
- as coordenadas de 4 algarismos impossíveis, descartadas em silêncio (#86). É a única que podia ser optimista.

## f. Riscos e incidentes

- **Nenhuma situação confirmada nesta semana em que a app tenha estado mais permissiva do que devia.**
- **171500 de 17-dez (`N39300`):** a coordenada foi cortada em silêncio durante a validade, mas as decisões estavam certas. O risco era para outros textos e ficou fechado na 7.5.1.
- **16-dez, 09–15Z:** sem GAMET publicado pelo IPMA, a app não tinha GAMET em vigor. Nesse caso não mostra briefing do período, por isso também não dá GO.
- **200900 de 20-dez, 12–15Z:** risco inverso. A app manteve NO-GO em 23 aeródromos sem razão no boletim. Não é perigoso, mas gasta a confiança no NO-GO.

## g. Recomendações

1. **Manter o merge automático tal como está.** Oitavo PR seguido sem reversões, contando desde o #79, e o circuito "dúvida → pergunta → tua escolha → PR" funcionou no `N39300` em poucas horas.
2. **Decidir o `MT ABV` a seguir à área.** Recomendo lê-lo só no relevo, na SFC VIS e no SIG CLD, com as regras da 7.1: quadrículas inteiras com MEF ≥ ao nível escrito, lista branca, aviso sempre visível. É mais permissivo, por isso precisa do teu "sim". No 200900 libertava 23 aeródromos e mantinha 9 em NO-GO.
   - Repara em Viseu (LPVZ): a quadrícula tem MEF 4900 e fica de fora por 100 ft. Se preferires mais folga, pode exigir-se MEF ≥ nível − 500 ft.
3. **Juntar num só PR as correcções pequenas**, já que preferes poucas actualizações: o aviso do SIGMET trocado, a tabela do PDF, o texto do aviso do CB, o aviso para `S OF N3390`, os motivos no `comparar_piloto.py` e os níveis `FL050/090` no `analisar.py`. A decisão principal só mudaria no `S OF N3390`, para mais severa.
4. **Dar aos pilotos só as regras.** Criar um ficheiro curto com a tabela "Regras de decisão" e apontar o `piloto.md` para lá, em vez do `CLAUDE.md` inteiro. Ficam realmente às cegas e gastam menos.
5. **Actualizar o texto desta tarefa agendada.** O passo 8 ainda pede "NO-GO em toda a área e faixa ACTIVO" para qualquer SIGMET, o que deixou de valer com a 3.0, a 6.0 e a 7.0. O contexto ainda diz que a NiceGUI é a interface principal; desde 3-nov é a Streamlit.

**Prioridades para a W52:** o `MT ABV` (g.2), o PR das correcções pequenas (g.3) e continuar a vigiar a janela `H/HH`.

## h. Decisões do Duarte

**Tomadas nesta semana:**
- 14-dez: o texto não lido segura o «Resto do período» (g.3 da W50 → 7.5, #84).
- 14-dez: comparar também o fim do período com o piloto (g.4 da W50 → #85).
- 18-dez: coordenada com algarismos a mais — manter a leitura, com aviso, e nunca descartar (opção 1 → 7.5.1, #86).

**Pendentes:**
- **Novo:** `MT ABV` a seguir à área (g.2).
- Novo: PR com as correcções pequenas (g.3), regras à parte para os pilotos (g.4), texto da tarefa (g.5).
- 5-dez: pintar a zona com a cor de agora (adiado por ti).
- Desde a 4.6: qualificadores só com graus (`S OF N38`) no GAMET.
