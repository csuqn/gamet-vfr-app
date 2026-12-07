# Relatório semanal — 2026-W49 (30 de Novembro a 6 de Dezembro de 2026)

Sétima semana completa do processo com agentes. Comparo com a W48.

**Fontes:**
- os relatórios diários de 30-nov a 6-dez e as respectivas "Métricas";
- a comparação de hoje (7-dez), que cobre o 060900 e o 061500 de 6-dez;
- os PRs #75 a #80 e os comentários;
- o histórico de `main` e de `dados`;
- `gamets/`, `sigmets/` e `falhas.log`;
- as execuções dos workflows;
- o relatório da W48.

## a. Resumo executivo

- **A leitura da app continua fiável.** Em 28 GAMETs e 1456 comparações ponto a ponto, o parser e o piloto às cegas concordaram em **100%**. É a terceira semana seguida sem nenhuma diferença (W47, W48, W49). Não houve nenhum erro do parser, optimista ou pessimista, nem nenhum erro do piloto.
- **Apareceram dois formatos novos do IPMA**, os dois MENORES e sem efeito na decisão principal:
  - **3-dez, GAMET 020900:** o IPMA copiou a linha da VIS para o SIG CLD. A app avisa, mas o «Resto do período» fica MARGINAL no NE onde o piloto via NO-GO. A pergunta está contigo desde 3-dez.
  - **6-dez, GAMET 060900:** a janela `9/11` veio com um só algarismo. A app não a lê como janela e mostra um aviso "Campo não interpretado" falso. Fica do lado conservador.
- **Só houve mudanças de apresentação ou pedidas por ti:**
  - 7.3 (#75): tabela das horas;
  - nota da base LCA no `CLAUDE.md` (#77);
  - arquivo congelado nos testes (#78);
  - 7.4 (#79): painel da zona com a linha do tempo;
  - 7.4.1 (#80): filete de cor e zonas que mudam marcadas no mapa.

  As comparações de versões dão 0 decisões mais permissivas.
- **Merge automático:** 1 PR, só de testes (#76), com o revisor APROVADO e o CI verde. Não houve reversões. **O arquivo congelado (#78) resolveu os PRs de manutenção**: depois de 30-nov não voltou a haver nenhum, contra 3–4 por semana antes.
- **Recolha:** sem buracos. Houve uma falha de ligação ao IPMA, ~5 h 30 de `ConnectTimeout` na noite de 4 para 5-dez. Atrasou o 042100 cerca de 5 h, mas não se perdeu nenhum GAMET.
- **Recomendação principal:** manter o merge automático tal como está. Decidir as duas perguntas pendentes (§h), as duas sobre o «Resto do período» com texto mal escrito pelo IPMA.

## b. Recolha

Contagem pelo dia da recolha:

| Dia | GAMETs | AMD/COR | SIGMET | AIRMET | Linhas em `falhas.log` | Falhas de ligação |
|---|---|---|---|---|---|---|
| 30-nov | 4 | 0 | 0 | 0 | 9 | 0 |
| 1-dez | 4 | 0 | 0 | 0 | 11 | 0 |
| 2-dez | 4 | 0 | 0 | 0 | 13 | 0 |
| 3-dez | 4 | 0 | 0 | 2 (AIRMET 1 e 2, 05:30–09:00Z) | 9 | 0 |
| 4-dez | 3 | 0 | 0 | 0 | 22 | 13 |
| 5-dez | 5 | 0 | 0 | 0 | 18 | 7 |
| 6-dez | 4 | 0 | 0 | 0 | 8 | 0 |
| **Total** | **28** | **0** | **0** | **2** | **90** | **20** |

- **Buracos: nenhum.** Os 28 GAMETs de 30-nov 03Z a 7-dez 03Z estão todos no arquivo. O 4-dez tem 3 e o 5-dez tem 5 porque o 042100 só foi recolhido à 01:51Z de 5-dez.
- **Falhas de ligação ao IPMA.** Foram 20 voltas seguidas com `ConnectTimeout` nos 7 endpoints, de 4-dez 20:17Z a 5-dez 01:48Z (~5 h 30). A causa está do lado do IPMA e o problema já passou.
  - O 042100 chegou ~5 h depois de emitido.
  - Um SIGMET/AIRMET emitido e retirado dentro dessa janela teria ficado de fora. Não há sinal de nenhum: o 042100 e o 050300 dizem `SIGMET APPLICABLE: AT TIME OF ISSUE NIL`.
  - Na W48 houve 121 falhas de ligação (certificado TLS e `ConnectTimeout`). Nesta semana foram 20.
- **As outras 70 linhas do `falhas.log`** são "o IPMA respondeu, mas sem GAMET do LPPC", nos ~45 min antes de cada emissão. São normais.
- **Boletins:** não houve nenhum SIGMET na semana. O último é o U02 292320/300320 de 29-nov. Os AIRMET 1 e 2 de 3-dez foram lidos e verificados (VIS 200 m e base 200 ft entre N3800 e N3920, a E de W00910; os pontos NO-GO passam de 12 para 30). `sigmets/desconhecidos/` não existe.
- **Workflows:**
  - "Recolha GAMET LPPC" activo e em cadeia. Desde 29-nov há 30 execuções com sucesso e 15 `schedule` canceladas, que são a rede de segurança a ceder à cadeia.
  - "Testes": verde em todas as execuções.
  - "Publicar protótipo NiceGUI": activo.

## c. Qualidade da app

**Erros do parser: 0** (W48: 0).

**Formatos novos ou mal escritos pelo IPMA (MENOR, sem efeito na decisão principal):**

| Data | GAMET | Texto | O que a app faz | Estado |
|---|---|---|---|---|
| 3-dez | 020900/021500 | `SIG CLD:09/11 N OF N3800 LCA BKN 001-005/010HFT AGL 11/15 N OF N4100 AND E OF W00730 LCA 0100-5000M FG/BR` (a linha da VIS copiada para o SIG CLD, sem nuvem) | Decisão principal certa: NO-GO pela base das 09–11Z. Mostra "Campo não interpretado", como deve. Às 12:30Z, o «Resto 12–15Z» do NE (LPBG, LPCH, LPMI, LPMU) dá MARGINAL só pela VIS, e a base das 11–15Z ficou por ler. O piloto dava NO-GO. | Pergunta tua desde 3-dez (regra nova; sem PR) |
| 6-dez | 060900/061500 | `SFC VIS:9/11 S OF N4000 …` e `SIG CLD:9/11 S OF N4000 …` (janela com um só algarismo; também no CLD da Secção II) | Áreas e valores certos e 52/52 com o piloto. O `9/11` não é janela: a subentrada do sul conta todo o período e não há «Resto do período». É mais severo depois das 12Z. Mostra um aviso "Campo não interpretado" falso. | Fica como está: erro do IPMA (decisão do Duarte, 7-dez) |

**Outros formatos da semana, todos lidos como o piloto:**
- janela `09/11` antes de `BTN …` a abrir uma subentrada (050900);
- `00/03 COT` como subentrada nova (052100);
- duas subentradas na mesma linha (060300);
- GAMETs NIL sem a linha `SIGMET APPLICABLE` (21 dos 22 NIL do arquivo).

**Padrões:**
- **Nevoeiro e nuvem baixa LCA** (BKN/OVC 001-004) apareceram em quase todos os GAMETs, com o anticiclone sobre a Península. Todas as zonas afectadas dão NO-GO pela base. Desde a nota da base LCA (#77, 30-nov), os pilotos deixaram de a levantar como dúvida e passaram a citá-la como regra. Era esse o objectivo do g.2 da W48.
- **Os dois casos mal escritos da semana são do IPMA**, não da app. O problema de fundo é o mesmo nos dois: quando a app não lê uma janela ou uma subentrada, o «Resto do período» pode ficar mais severo (6-dez) ou menos severo (3-dez) do que o texto quer dizer. A decisão principal (pior caso) nunca é afectada.
- **Formatos que não apareceram:** o `MT ABV` (7.1) não voltou a aparecer. Também não houve SIGMETs altos ou condicionais (6.0/7.0), nem `D OF LINE`.

**Fenómenos ainda não cobertos:** sem novidades. Continuam os da W48: nome de campo desconhecido sem dois-pontos e `EXC`/`OR` sem `LINE`. Não houve casos reais.

## d. Avaliação do processo com agentes

| | W48 | W49 |
|---|---|---|
| GAMETs comparados | 25 | 28 |
| Pontos comparados | 1300 | 1456 |
| Concordância parser × piloto | 100% | **100%** |
| Diferenças: parser optimista / pessimista / erro do piloto / ambíguo | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Taxa de falsos alarmes | — (0 diferenças) | — (0 diferenças) |
| Agentes lançados | ≈ 33 | 30 (28 pilotos, 1 editor, 1 revisor) |
| Agentes que falharam ou com resposta incompleta | 0 | 0 |
| Tabelas com código 2 no `comparar_piloto.py` | 0 | 0 |
| Tempo das tarefas diárias | 30 min – 3 h | 30–50 min (2 h 45 a 30-nov, com o editor e o revisor) |

- **Valor acrescentado dos pilotos.** Nesta semana não apanharam nenhum erro do parser que o `analisar.py` não tivesse apanhado, porque não houve erros. Mesmo assim deram informação útil:
  - no 020900, o piloto viu sozinho a gralha do SIG CLD e explicou porque a área deveria contar como NO-GO. Foi daí que saiu a pergunta sobre o «Resto do período»;
  - no 060900, o piloto separou a janela `9/11` da linha seguinte, o que confirma a leitura de área da app.

  O custo é baixo: ~30 s por piloto e o comparador nunca é lançado.
- **Os pilotos ficaram às cegas.** Cada um recebeu só o texto do GAMET e o caminho do repositório. Todos dizem que só leram o `CLAUDE.md` e as coordenadas do `app.py`.
- **Erros meus nos pedidos aos pilotos.** Duas vezes (030300 a 3-dez, 070300 a 7-dez) copiei mal uma linha de vento WIND/T da Secção II. Em nenhuma tocou na Secção I nem na decisão, e o script compara com o ficheiro real. No futuro, o texto para o piloto deve sair directamente do ficheiro (por exemplo, `cat`), sem ser copiado à mão.
- **A suite local ficou mais estável.** Com o arquivo congelado deixou de haver falhas por boletins novos. Leva ~25–35 min. Em vários dias a linha final de resumo não chegou a ser escrita, porque o processo em segundo plano parou nos 100%. A contagem foi feita pela barra de progresso.

## e. Merge automático, PR a PR

| PR | O quê | Quem | Entrou | Revisor | Comparação de versões |
|---|---|---|---|---|---|
| #75 | 7.3: alcance da zona numa tabela com as horas (só apresentação) | Duarte | 30-nov 01:48Z, por ti | — (não é de regras) | 0 / 0 |
| #76 | Testes: conjuntos fixos para os boletins de 29-nov (SIGMETs altos U01 291920 e U02 292320; janela `21/24` do 292100) | tarefa diária | 30-nov 10:33Z, **automático** | APROVADO | motor igual |
| #77 | `CLAUDE.md`: o LCA não atenua a base (só uma nota; a regra fica igual) | Duarte | 30-nov 21:33Z, por ti | — | — |
| #78 | Testes: arquivo congelado a 30-nov | Duarte (recomendação da W48) | 30-nov 22:35Z, por ti | — | — |
| #79 | 7.4: painel da zona com a linha do tempo (proposta B) | Duarte | 5-dez 10:08Z, por ti | — (só apresentação) | 0 mais permissivas, 0 mais severas |
| #80 | 7.4.1: filete de cor e zonas que mudam marcadas no mapa (⏱) | Duarte | 5-dez 15:23Z, por ti | — (só apresentação) | 0 / 0 (cor da zona = pior do período, igual) |

- **Merges automáticos: 1** (#76). Cumpria todas as condições: só testes, CI verde, revisor APROVADO, nenhuma regra mexida.
- **"[Precisa do Duarte]": 0.** As duas observações MENORES (3-dez e 6-dez) ficaram sem PR, porque seriam regra nova ou leitura menos severa.
- **Reversões: 0.** O main ficou verde depois de cada merge.
- **Qualidade do revisor:** só teve um PR, o #76, só de testes. Aprovou-o e o main ficou verde. Nesta semana não houve PRs de regras, por isso a regra de 16-nov (revisor obrigatório nos PRs de regras) não se aplicou.
- **Decisões mais permissivas:** 0 em todas as comparações de versões da semana.

## f. Riscos e incidentes

- **Não conheço nenhum caso em que a decisão principal da app tenha estado mais permissiva do que devia.**
- **«Resto do período» menos severo no 020900 (3-dez, 12–15Z, NE).** Mostrava "Resto: MARGINAL" onde a base das 11–15Z ficou por ler e foi provavelmente < 500 ft. É informativo, vem com o aviso "Campo não interpretado" e a cor da zona continuava NO-GO. Com a 7.4 (5-dez), o painel mostra em destaque "AGORA ATÉ ÀS 15Z" com a decisão do resto do período. Por isso, um caso destes **passa a ter mais peso visual do que tinha a 3-dez**. É mais uma razão para decidires a pergunta pendente.
- **`ConnectTimeout` de 4 para 5-dez (~5 h 30).** A app publicada depende da mesma página do IPMA. Durante esse tempo só podia usar o recurso ao arquivo, com o último GAMET em vigor (o 041500, até às 21Z). Depois disso não havia GAMET novo para mostrar. Não há sinal de SIGMETs perdidos.
- **Mudanças em que a app ficou mais permissiva de propósito:** nenhuma.

## g. Recomendações

1. **Manter o merge automático tal como está.** Nesta semana só entrou um PR de testes, sem reversões.
2. **«Resto do período» com texto não lido.** Os casos de 3-dez e 6-dez têm a mesma raiz. Proponho uma regra simples: **quando um campo tem uma subentrada "não interpretada", o «Resto do período» não mostra uma decisão menos severa na área desse campo** (a área da subentrada, ou toda a FIR se não for legível). Fica como o pior caso. Para o `9/11`, proponho aceitar `H/HH` como janela só se a 1.ª hora for 0–9 e a 2.ª for maior. Seria uma mudança de leitura, por isso fica para ti. Como o painel 7.4 dá destaque ao «agora», as duas ganham peso.
3. **Pedidos aos pilotos.** O texto do GAMET deve sempre sair do ficheiro, sem cópia à mão. É um ajuste à forma como a tarefa monta o pedido, não às instruções do agente.
4. **Prioridades para a W50:**
   - ver como o painel 7.4/7.4.1 se comporta com janelas reais no telemóvel;
   - acompanhar a próxima falha longa do IPMA;
   - registar o primeiro SIGMET real depois de 29-nov, para confirmar a 6.0/7.0 com boletins novos.

## h. Decisões do Duarte

**Tomadas nesta semana:**
- 30-nov: alcance numa tabela com as horas (7.3, #75).
- 30-nov: nota no `CLAUDE.md` de que o LCA não atenua a base (#77). Era o g.2 da W48.
- 30-nov: arquivo congelado nos testes (#78), recomendação da W48 que acaba com os PRs de manutenção dos conjuntos fixos.
- 3 a 5-dez: painel da zona "claro e simples". Das duas maquetas escolheste a **B (linha do tempo)** (7.4, #79).
- 5-dez: tirar a etiqueta NO-GO/MARGINAL das linhas do painel, com um filete de cor no lugar dela (opção 2). As zonas que mudam ficam marcadas no mapa com ⏱, e a cor continua a ser o pior do período (7.4.1, #80). Pintar a zona com a cor de agora, mudando também o veredicto, fica para depois.

**Já depois da semana:**
- 7-dez: janela `9/11` (GAMET 060900): é erro do IPMA e fica como está, sem mudar a app. Se voltar a aparecer, a tarefa diária avisa-te e abre um PR (sem merge automático).

**Pendentes:**
- 3-dez: «Resto do período» quando uma subentrada não foi interpretada (GAMET 020900; ver g.2).
- Pintar a zona com a cor de agora (adiado por ti a 5-dez).
