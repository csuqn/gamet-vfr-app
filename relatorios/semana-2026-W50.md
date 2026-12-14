# Relatório semanal — 2026-W50 (7 a 13 de dezembro de 2026)

Fontes: os relatórios diários de 7 a 13-dez (secções "Métricas" incluídas), o relatório de hoje (14-dez, que cobre os SIGMETs de 13-dez), o histórico de `main` e de `dados`, os PRs #81 e #82 e os comentários neles, as execuções do workflow "Testes" e o relatório da W49.

## a. Resumo executivo

- **A leitura da app continua fiável.** Em 28 GAMETs e 1456 comparações ponto a ponto, o parser e o piloto às cegas concordaram em **100%**. É a quarta semana seguida sem nenhuma diferença (W47–W50).
- **Houve um erro do parser, encontrado pelo `analisar.py` e já corrigido.** A 12-dez, no GAMET 120900, o IPMA escreveu `BKN001-BKN003/008HFT` e a 7.4.2 não lia a base. A decisão principal estava certa, mas o «Resto do período» depois das 13Z dava MARGINAL no NE em vez de NO-GO, com um aviso visível. A correcção (7.4.3, #82) entrou por merge automático em 27 min, com o revisor APROVADO e 0 decisões mais permissivas.
- **Os primeiros SIGMETs desde 29-nov** chegaram a 13-dez: 4 nesse dia e mais 2 a 14-dez, todos SEV TURB acima do FL220. A app tratou-os como informativos, acima dos níveis VFR, como manda a regra da 6.0. Isto confirma a regra com boletins fora do arquivo congelado.
- **Uma mudança pedida por ti:** a 7.4.2 (#81) põe a nota "Ainda não está em vigor" em vez do aviso de validade, para o GAMET publicado antes da hora. Entrou com a tua autorização.
- **Problema nos testes:** `test_v71::test_arquivo_manual_contra_7_0` dependia da hora (identificado a 13-dez). Voltou a falhar a 14-dez e foi corrigido nesse dia (#83, só testes, merge automático).
- **Recomendação principal:** manter o merge automático e decidir a regra do «Resto do período» quando há texto não lido (g.3). Três formatos novos do IPMA em duas semanas tornaram-no menos severo do que devia, ou quase.

## b. Recolha

| Dia | GAMETs (AMD/COR) | SIGMET / AIRMET | Linhas no `falhas.log` | Falhas de ligação ao IPMA |
|---|---|---|---|---|
| 7-dez (seg) | 4 (0) | 0 / 0 | 14 | 0 |
| 8-dez (ter) | 4 (0) | 0 / 0 | 13 | 2 (`ConnectTimeout`, 23:41Z em diante) |
| 9-dez (qua) | 4 (0) | 0 / 0 | 26 | 18 (até às 05:12Z) |
| 10-dez (qui) | 4 (0) | 0 / 0 | 17 | 0 |
| 11-dez (sex) | 4 (0) | 0 / 0 | 9 | 0 |
| 12-dez (sáb) | 4 (0) | 0 / 0 | 11 | 0 |
| 13-dez (dom) | 4 (0) | 4 / 0 (U01–U04, SEV TURB FL220–400) | 14 | 0 |
| **Total** | **28 (0)** | **4 / 0** | 104 | 20 |

- **Sem buracos:** os 28 GAMETs esperados estão todos no arquivo.
- **Falha de ligação ao IPMA:** 20 `ConnectTimeout` seguidos, de 8-dez 23:41Z a 9-dez 05:12Z (~5h30). O GAMET 090300 foi recolhido às 05:14Z, com ~2h30 de atraso, mas nada se perdeu. Um SIGMET/AIRMET curto emitido e retirado nessa janela não teria ficado arquivado; não há forma de o confirmar. É do lado do IPMA e fica aqui só como informação.
- **As outras 84 linhas** são "o IPMA respondeu, mas sem GAMET do LPPC", nos ~45 min antes de cada emissão. É o normal.
- **Workflows:** "Recolha GAMET LPPC" esteve activo e em cadeia toda a semana, sem desactivação por inactividade. "Testes" teve 5 execuções, todas verdes (PRs #81 e #82 e os dois pushes para o main). "Publicar protótipo NiceGUI" está activo.
- `sigmets/desconhecidos/` não existe: não houve boletins com formato inesperado.

## c. Qualidade da app

**Erros encontrados nesta semana:**

| Data | Gravidade | Boletim | Causa | Estado |
|---|---|---|---|---|
| 12-dez (relatório de 13-dez) | CRÍTICO atenuado | GAMET 120900/121500: `SIG CLD:… N OF N4030 AND E OF W00800 LCA BKN001-BKN003/008HFT AGL` | `_CLD_BASE_RE` não aceitava a quantidade colada à base nem repetida no fim do intervalo (gralha do IPMA de `BKN 001-003`). A base de 100 ft perdia-se, com o aviso "Campo não interpretado". A decisão principal ficava igual (NO-GO pela base de 300 ft 09–12Z). O «Resto do período» depois das 13Z dava **MARGINAL em vez de NO-GO** em LPBG, LPVR, LPCH e outros pontos do NE. | **Corrigido** na 7.4.3 (#82, merge automático a 13-dez 09:52Z) |
| 7-dez (relatório de 7-dez; GAMET de 6-dez) | MENOR | GAMET 060900: janela `9/11` | A janela com um só algarismo não é lida. Dá um aviso falso e o sul fica sem «Resto do período», do lado conservador. | Fica como está, por tua decisão de 7-dez. A tarefa diária vigia: **não voltou a aparecer** em W50 |
| 13-dez | MENOR (só testes) | — | `test_v71::test_arquivo_manual_contra_7_0` chama `analisar_gamet` sem `agora`. Nas 2 h antes do início de um GAMET do arquivo cujo dia coincide com o de hoje, a 7.4.2 dá a nota "Ainda não está em vigor" e a cópia da 7.0 dá o aviso antigo. | Voltou a falhar a 14-dez às 08:35Z. **Corrigido** a 14-dez (#83, revisor APROVADO, merge automático) |

**Formatos novos do IPMA:** só um, a quantidade repetida no intervalo da base (`BKN001-BKN003`). Já é lido.

**Fenómenos cobertos com boletins reais pela primeira vez desde o arquivo congelado:** SIGMETs SEV TURB acima do FL195 (6.0). O U01 e o U02 de 13-dez tocam o continente e põem o motivo informativo nas zonas, sem mudar decisões.

**Ainda não cobertos (sem mudança):**
- `EXC`/`OR` sem `LINE`;
- um nome de campo desconhecido sem `:`;
- qualificadores só com graus no GAMET (por decidir por ti);
- o «Resto do período» quando uma subentrada não foi interpretada (pendente desde 3-dez).

O caso de 12-dez mostra a importância deste último ponto. Era exactamente esse padrão: uma subentrada não lida, com aviso, que tornava o «Resto do período» menos severo. Desta vez resolveu-se lendo o formato, mas a regra geral continua por decidir.

**Padrão do tempo:** foi uma semana de anticiclone estacionário. Houve nevoeiro e estrato baixo (100–300 ft) todos os dias, sobretudo no NE, e muito poucas trovoadas ou ventos fortes. Quase todas as decisões vêm de bases LCA abaixo de 500 ft, que dão NO-GO pela regra "o LCA não atenua a base".

## d. Avaliação do processo com agentes

| | W49 | W50 |
|---|---|---|
| GAMETs comparados | 28 | 28 |
| Pontos comparados | 1456 | 1456 |
| Concordância parser × piloto | 100% | **100%** |
| Diferenças: parser optimista / pessimista / erro do piloto / ambíguo | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Taxa de falsos alarmes | — (0 diferenças) | — (0 diferenças) |
| Erros do parser apanhados pelos pilotos e não pelo `analisar.py` | 0 | 0 |
| Erros do parser apanhados pelo `analisar.py` | 0 | 1 (120900) |
| Agentes lançados | 30 | 30 (28 pilotos, 1 editor, 1 revisor); mais 1 revisor a 14-dez (#83) |
| Agentes que falharam ou deram resposta incompleta | 0 | 0 |
| Tabelas com código 2 no `comparar_piloto.py` | 0 | 0 |
| Tempo das tarefas diárias | 30–50 min (2 h 45 com correcção) | 35–65 min; 2 h 15 a 13-dez, com o editor (~80 min) e o revisor (~27 min) |

- **Valor acrescentado dos pilotos:** nulo nesta semana, como na W49.
  - O único erro (120900) só afectava o «Resto do período». A comparação usa a decisão principal, por isso o piloto concordou com a app. Foi o `analisar.py` que o apanhou ("Campo não interpretado").
  - Os pilotos confirmam todos os dias que a leitura das áreas e das janelas está certa, mas não encontram erros que o script não veja.
  - Ver g.4 para alargar a comparação ao «Resto do período».
- **Os pilotos ficaram às cegas.** Desde 7-dez recebem só o caminho do ficheiro (ou o texto saído do `cat`) e o caminho do repositório, como pedido na W49 (g.3). Não houve mais cópias à mão do texto. Todos dizem que só leram o ficheiro do GAMET, o `CLAUDE.md` e as coordenadas do `app.py`.
- **Base LCA:** desde a nota de 30-nov os pilotos já não levantam a base LCA como dúvida. Aplicam a regra.
- **Suite local:** ~25–35 min. Com o arquivo congelado não houve falhas por boletins novos. A única falha foi a do teste sensível à hora, a 13-dez.

## e. Merge automático, PR a PR

- **#81 — 7.4.2: GAMET que ainda não entrou em vigor.**
  - Pedido teu a 12-dez; só texto e faixa.
  - Entrou por tua autorização ("Faz merge, sff"), não por merge automático.
  - Check verde. `comparar_versoes.py` 7.4.1 → 7.4.2: 0 mais permissivas, 0 mais severas.
  - Não tinha comentário do revisor. Não era preciso: não mexe em regras de decisão (regra de 16-nov).
  - Efeito secundário: tornou sensível à hora o `test_v71::test_arquivo_manual_contra_7_0`. A 7.4.2 aplicou `avisos_redaccao_742` noutros testes, mas não neste (ver c e g.2).
- **#82 — 7.4.3: base com a quantidade repetida no intervalo.** **Merge automático** a 13-dez 09:52Z.
  - Correcção de leitura, sem limiares. Check verde. Revisor **APROVADO**.
  - Suite com 2995 passed. `comparar_versoes.py` 7.4.2 → 7.4.3 (237 GAMETs): **0 mais permissivas, 0 mais severas**, com e sem `--indice`.
  - Nos blocos de todo o arquivo, só muda o 120900, que ganha a base de 100 ft. Em 200 000 linhas aleatórias, nenhuma base piora.
  - Check do main verde depois do merge.
  - O veredicto parece certo. A mudança só acrescenta bases, ou baixa bases já lidas (`BKN 001-BKN 003` passa de 300 para 100 ft). Em nenhum caso pode tornar uma decisão mais permissiva.
- **Reversões:** 0.
- **Decisões mais permissivas nas comparações de versões:** 0 nos dois PRs. Não houve nada por provar.

## f. Riscos e incidentes

- **120900 de 12-dez (09–15Z):** entre a publicação (~08:45Z) e o merge da 7.4.3 (13-dez 09:52Z), quem abrisse a app depois das 13Z via no NE "Resto do período: MARGINAL" em vez de NO-GO.
  - A decisão principal (o veredicto, o mapa e o quadro) era NO-GO, e o aviso "Campo não interpretado" aparecia em "A ter em conta". O risco foi pequeno.
  - Mesmo assim, foi uma informação mais permissiva do que devia durante ~2 h de validade, das 13 às 15Z.
  - Desde a 7.4, o painel da zona dá destaque a "AGORA ATÉ ÀS 15Z". Por isso este tipo de erro pesa mais do que antes. Ver g.3.
- **060900 de 6-dez (`9/11`):** do lado conservador, sem risco.
- **Falha de ligação de 9-dez:** durante ~5h30 a app não teria recebido SIGMETs novos da página do IPMA. Não houve nenhum no arquivo à volta dessa janela.
- Não houve mais nenhuma situação em que a app tenha estado mais permissiva do que devia.

## g. Recomendações

1. **Manter o merge automático tal como está.** Funcionou como previsto no #82: erro confirmado, correcção conservadora, revisor independente, 0 mais permissivas, entrada em menos de 30 min. Não houve reversões.
2. **Teste sensível à hora: feito a 14-dez (#83).** A correcção foi aplicar `avisos_redaccao_742` nas três comparações de avisos do `test_v71` com a 7.0. Os outros testes contra motores anteriores já o faziam. O revisor confirmou com a hora simulada que o teste deixou de depender dela. Fica uma sugestão: se outro teste de avisos contra um motor fixo voltar a falhar perto do início de um GAMET, aplicar o mesmo.
3. **O «Resto do período» com texto não lido continua a ser o ponto fraco.**
   - O caso de 12-dez é o terceiro em duas semanas (020900, 060900, 120900).
   - Repito a proposta da W49 (g.2): quando um campo tem uma subentrada "não interpretada", o «Resto do período» nessa área não fica menos severo do que o pior caso.
   - Assim, um formato novo do IPMA pode deixar a principal certa e o «agora» mais conservador, mas nunca o contrário.
   - É uma mudança de regra e fica para ti.
4. **Comparar também o «Resto do período» com o piloto** (opcional).
   - Os pilotos já descrevem espontaneamente o que muda depois das janelas.
   - Pedir-lhes uma segunda coluna "depois da última janela" e compará-la com `resto_par` teria apanhado o 120900 também por essa via.
   - É uma mudança às instruções do `piloto` e ao `comparar_piloto.py`; fica para ti.
5. **Prioridades para a W51:**
   - decidir o g.3 e o g.4;
   - acompanhar o próximo SIGMET real abaixo do FL195 (para ver a 7.0, GO COND., fora do arquivo);
   - continuar a vigiar a janela `H/HH`.

## h. Decisões do Duarte

**Tomadas nesta semana:**
- 7-dez: a janela `9/11` (GAMET 060900) é erro do IPMA e fica como está. Se voltar a aparecer, a tarefa diária avisa-te e abre um PR "[Precisa do Duarte]".
- 7-dez: o texto do GAMET para os pilotos sai sempre do ficheiro, sem cópia à mão (g.3 da W49).
- 12-dez: nota "Ainda não está em vigor" para o GAMET publicado antes do início (7.4.2, #81; merge autorizado por ti).

**Pendentes:**
- 3-dez: «Resto do período» quando uma subentrada não foi interpretada (ver g.3). Tem mais peso depois do 120900.
- 5-dez: pintar a zona com a cor de agora (adiado por ti).
- Desde a 4.6: qualificadores só com graus (`S OF N38`) no GAMET.
- Novo: comparar o «Resto do período» com o piloto (g.4).
