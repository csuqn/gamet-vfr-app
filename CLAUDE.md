# LPPC GAMET Decoder

App Streamlit que descodifica GAMETs da FIR LPPC (Portugal Continental) e
produz um briefing VFR com decisões **GO / GO COND. / MARGINAL / NO-GO** por
região geográfica (GO COND. desde a 7.0).

Público-alvo: pilotos VFR e de ultraleves. **É uma ferramenta de apoio à
decisão de voo** — um erro pode levar alguém a voar em condições inseguras.
Isso condiciona todas as escolhas técnicas abaixo.

## Estrutura

Ficheiro único `app.py` (~2700 linhas) — é o ficheiro que o Streamlit Cloud publica a partir do ramo `main`. Não está dividido em
módulos porque o Streamlit corre um script de cima a baixo e a divisão
traria pouco benefício face ao custo. As secções estão marcadas por
comentários (`# PARSER`, `# DECISION`, `# PDF EXPORT`, `# EXECUÇÃO`).

Versão numa constante única, `APP_VERSION`, usada no título, no User-Agent
e nos metadados do PDF. Desde a **1.0** (estável) o ficheiro tem nome fixo (`app.py` no repositório) —
ao criar uma versão nova muda só a constante (1.1, 1.2… para correcções e
melhorias; 2.0 para mudanças de regras de decisão). Até à 1.0 a numeração
era v11…v31 no nome do ficheiro.

## Pipeline

```
texto → normalize → injecção de quebras por campo → máquina de estados
      → MetBlock(fenómeno, polígono, valor) → compute_dynamic_regions
      → decision() por célula → regiões fundidas por decisão
```

`compute_dynamic_regions` usa `polygonize` para partir a FIR nas células
atómicas definidas pela intersecção de todos os fenómenos, calcula a
decisão em cada uma e funde as que têm a mesma decisão. As regiões cobrem
sempre ~100% da FIR.

Três pormenores que já causaram erros reais:

- **Pertença por área, nunca por ponto.** Um fenómeno aplica-se a uma
  célula se cobrir mais de metade dela. Até à v31 usava-se
  `representative_point()`, que numa célula degenerada devolveu um vértice
  da fronteira e pôs 12% da FIR em GO com TS EMBD por todo o lado.
- **`_refine_cells`** parte explicitamente qualquer célula que um fenómeno
  cubra só em parte. O `polygonize` descarta segmentos cujas pontas não
  coincidem exactamente e deixa células por partir.
- Com bases AMSL as células são também partidas pela grelha de relevo, e
  se o briefing passar de 8 regiões juntam-se as bolsas com as mesmas
  causas (`_consolidate_groups`).
- Uma bolsa residual (< 1,5% da FIR) junta-se à região com as mesmas causas
  e notas se estiver a menos de `_BOLSA_MAX_KM` (25 km), mesmo sem ser
  contígua (2.0). Mais longe continua a ser um cartão próprio.
- Uma base de SIG CLD sem AGL nem AMSL (`BKN 002-008/010HFT`) é lida como
  **AGL** (3.3, decisão do Duarte a 18-out-2026: em SIG CLD o IPMA dá as
  bases em AGL e a falta da referência é tida por gralha). Só `AMSL`
  explícito é convertido contra o MEF. Até à 3.2 era descartada em silêncio.
- `HTF` numa base de nuvem (`BKN 008/010HTF AGL`, GAMET real 201500/202100)
  é gralha do IPMA e vale como `HFT` (3.7) — só em `_CLD_BASE_RE`, colado ao
  número; até à 3.6 a base desaparecia em silêncio (SIG CLD e Secção II).
- Topo de nuvem em intervalo (`050-090/100-130HTF AMSL`, GAMET real
  201500/202100, Secção II) é aceite em `_CLD_BASE_RE` (3.8); a base continua a
  ser o primeiro número e o topo é ignorado. Até à 3.7 a base desaparecia em
  silêncio. Na Secção II, AS/AC a 5000–6000 ft AMSL contra o MEF passa a dar a
  nota "Nuvens baixas" em muitos GAMETs (18/28 do arquivo a 21-out-2026).
- **Topo com `ABV` ou com espaços à volta da barra** (`BKN 002/ABV 030HFT AGL`,
  `002/ABV030HFT`, `002 / 030HFT`; 4.0, revisor do PR #26): até à 4.0 a base
  não casava em `_CLD_BASE_RE` e o **topo era lido como base** (3000 ft → GO em
  silêncio), no GAMET e no AIRMET. O topo aceita `/ABV n`, `/ABVn` e ` / `, e
  o intervalo de bases aceita espaços (`002 - 004`). Nas formas coladas a base
  continua a ser o primeiro número (o topo nunca é base, mesmo menor:
  `020/002HFT` → 2000); os números depois de um separador **com espaços ou
  ABV** — que a 3.10, sem conseguir ler o grupo, tomava como base — entram no
  mínimo, para a base nunca ficar mais alta do que a leitura da 3.10. Um número **colado** a `-`/`/` nunca
  começa uma base (a regra da 3.10, agora no lookbehind de `_CLD_BASE_RE`);
  com espaços (`ISOL TCU/CB - 002HFT`, `06/ 090HFT`) conta, como na 3.10. Uma
  primeira versão (2188c74, rejeitada pelo revisor) também descartava o número
  depois de `- `/`/ ` com espaços e perdia bases que a 3.10 lia (NO-GO → GO).
  Base de 1–2 algarismos (`OVC CLD 0/1000FT`, Anexo 3) **só no AIRMET** — no
  GAMET podia ser uma janela `06/`. No AIRMET, o hífen entre números
  (`004 - 008`) não é apagado. Verificado contra o motor da 3.10
  (`tests/referencia/app_3_10.py`, `test_v40_contra_310.py`, gerador de SIG
  CLD). Nenhum GAMET do arquivo tinha estes formatos (26-out-2026: nada muda).
- **Topo com duas barras** (`060-090/100/130HFT AMSL`, GAMET real 060300/060900,
  Secção II; gralha do IPMA de `100-130`; 4.7.2): até à 4.7.1 nada casava a
  partir da base e ela desaparecia em silêncio — em SIG CLD, `BKN
  002-008/010/015HFT AGL` dava GO (com "Campo não interpretado") e, ao lado de
  um `ISOL TCU/CB`, MARGINAL sem aviso. `_CLD_BASE_RE` aceita um segundo topo
  depois de outra barra (`st2`/`topo2`): colado é topo e é ignorado (a base é o
  primeiro número); com espaços ou ABV entra no mínimo, como na 4.0
  (`002/010 / 015HFT` → 200, a 4.7.1 lia 1500). O AIRMET passa pelo mesmo
  caminho (metros com duas barras continuam por ler → "AIRMET não
  interpretado"). No GAMET real 060300 não muda nada (6000 ft AMSL sem nota);
  no arquivo só o GAMET 211500/212100 de 21-mar (`AS/AC 060/090-100/150HFT
  AMSL`) ganha a nota "Nuvens baixas" (6000 ft AMSL junto ao relevo: LPBG,
  LPSE, LP66). Arquivo a 6-nov-2026 (92 GAMETs, `--indice`): 0 decisões mais
  permissivas, 0 mais severas. Os testes do arquivo contra a 4.1/4.2/4.4/4.5.2
  dão ao motor antigo a expressão nova (`conftest.cld_base_472`).
- **Quantidade colada à base ou repetida no intervalo** (`LCA BKN001-BKN003/008HFT
  AGL`, GAMET real 120900/121500 de 12-dez-2026; gralha do IPMA de `BKN
  001-003/008HFT`; 7.4.3): até à 7.4.2 o número colado a `BKN` não começava uma
  base e o `-BKN003` não era fim de intervalo — a base desaparecia em silêncio
  ("Campo não interpretado"; a principal não mudava, mas às 13:30Z o «Resto do
  período» dava MARGINAL em vez de NO-GO a N de N4030 e E de W00800: LPBG,
  LPVR, LPCH…). `_CLD_BASE_RE` aceita `FEW|SCT|BKN|OVC` colado antes da base
  (no lookbehind, só se a própria quantidade não estiver colada a letra,
  algarismo, `-` ou `/`: `-BKN003`, `020/BKN002` continuam a não começar base)
  e repetido antes do fim (`-BKN003`, `- BKN 003`, `-OVC003`; grupo `qfim`).
  A base é o primeiro número; com a quantidade repetida **o fim entra sempre no
  mínimo** (a 7.4.2 lia como base o número depois de `SCT `: `FEW008-SCT
  006/012HFT` → 600). Em `BKN 001-BKN 003/008HFT` a 7.4.2 lia 300 (o fim) —
  agora 100. Formas já lidas iguais; Secção II e AIRMET sintético passam pela
  mesma expressão (o AIRMET continua "lido em parte" com o aviso, por causa da
  palavra `BKN003`). `scripts/analisar.py` conhece a forma. Contra a 7.4.2
  (`tests/referencia/app_7_4_2.py`, cópia fixa do `app.py` do main e369cf3; não
  editar; `test_v743.py`). Nenhum GAMET do arquivo congelado tem a forma.
- **`SFC WIND:` é o mesmo campo que `SFC WSPD:`** (4.7.5; nome do Anexo 3,
  GAMETs reais 081500/082100 e 082100/090300 de 8-nov-2026: `SFC WIND:N OF
  N3900 AND W OF W00935 150/30KT`). Até à 4.7.4 só `SFC WSPD` abria campo: logo
  depois de `SECN I` o vento era ignorado em silêncio (sem bloco nem "Campo não
  interpretado"), e depois de outro campo ficava colado a ele como continuação
  (a área do vento recortava esse campo). Agora `SFC\s+(?:WSPD|WIND)` na quebra
  injectada, na máquina de estados, em `_CAMPO_INI_RE`/`_CAMPO_LINHA_RE` e nos
  campos que terminam o CLD da Secção II. A direcção (`150/`) não é velocidade;
  com rajada (`250/35G45KT`) fica o valor mais alto, como no `SFC WSPD`.
  Limiar inalterado (≥ 30 kt). Nos dois GAMETs reais o bloco é só uma fatia de
  mar e nenhum dos 52 pontos muda (já eram NO-GO). `scripts/analisar.py` passa
  a conhecer `WIND` e `ddd/ffKT`. Arquivo a 9-nov-2026 (104 GAMETs, com e sem
  `--indice`): 0 mais permissivas, 0 mais severas. O AIRMET já lia `SFC WIND`
  (4.0): igual.
- **Superfície a meio da linha abre parte nova** (4.7.6; GAMET real
  081500/082100 de 8-nov-2026: `SIG CLD:LCA BKN 006-008/012HFT AGL MAR AND COT
  ISOL/EMBD TCU/CB 020-035/XXXHFT AGL`). Até à 4.7.5 só uma janela `HH/HH` abria
  parte a meio da linha; a superfície recortava a linha inteira e o `LCA BKN
  006` ficava só em MAR∪COT (0,45 da FIR) — com uma base < 500 ft o interior
  ficava GO (**optimista**; no GAMET real 600 ft, nenhuma decisão muda).
  `_cortes_superficie` parte a linha (dentro de cada parte de `_cortes_janela`)
  antes de `MAR|LAN|COT [[AND] …]` que vem **depois de conteúdo do campo** (um
  termo que não é área, superfície, LCA, janela nem só pontuação — `BTN N4050 ~
  N3840 MAR …` não parte) e é **seguida de mais conteúdo**. Não parte com a
  superfície no início, logo a seguir à janela/área/LCA (`LCA MAR BKN …`), no fim
  da linha, seguida de janela ou qualificador, nem se o resto da parte tem algo
  com ar de área (`_AREA_ALGURES_RE`: `OF`, `BTN`, `WI`, `LINE`, coordenadas,
  `NM`, diagonais) — fica como na 4.7.5. A parte antes fica com a área da
  subentrada; a parte depois com a superfície (a área da subentrada ∩
  superfície) — **leitura A, confirmada pelo Duarte a 9-nov-2026**: a superfície
  qualifica o que vem a seguir, como no resto do GAMET (`SIGWX:17/21 MAR AND COT
  ISOL/EMBD TS` no mesmo boletim; o CB fica onde está a TS); pôr também o CB em
  toda a FIR só cobriria uma leitura sem apoio no formato —, a mesma janela, sem LCA, e **não abre subentrada** (o aviso
  "Campo não interpretado" continua por subentrada). A verificação de "outra
  janela na mesma linha" (`janela_ambigua`) e os textos dos avisos "Área não
  reconhecida"/"Área alargada" usam o texto da parte da 4.7.5. Garantia como na
  4.3: com cortes por superfície, `parse_gamet(_modo475=True)` corre a leitura da
  4.7.5 e é ela a referência (em vez da da 4.2, que já contém): cada parte é
  unida com a área das partes da 4.7.5 de onde vêm os valores, e um bloco da
  4.7.5 sem bloco novo que o domine (`_domina`) entra tal como era, com
  `janela_ambigua`. Uma parte nova sem fenómeno (`… MAR AND COT TCU`) deixa os
  blocos da linha `janela_ambigua` (regra da 4.3; só o resto do período, mais
  severo). Na Secção II (`nuvens_baixas_secn2`) vale o mesmo. O AIRMET sintético
  não muda (as superfícies saem do valor). Contra a 4.7.5
  (`tests/referencia/app_4_7_5.py`, `test_v476.py`): arquivo a 9-nov-2026 (105
  GAMETs, com e sem `--indice`): 0 mais permissivas, 0 mais severas; só muda o
  081500 (a base 600 ft passa a toda a FIR). Os testes do arquivo contra a
  4.1/4.2/4.7.2/4.7.3 saltam os GAMETs que a 4.7.6 lê de outra forma
  (`conftest.superficie_476`: no arquivo a 9-nov-2026 são exactamente 2, o 081500
  e o 151500 de 15-out, Secção II `… AGL LAN FEW/SCT AC/AS …`, com decisões e nota
  iguais — conjunto fixo em `test_arquivo_gamets_lidos_de_outra_forma`, que falha
  se aparecer outro, para se confirmar a leitura); o `test_v475.py` compara-os com a leitura
  `_modo475` (igual à 4.7.5, verificado no arquivo e em linhas geradas).
- **MT OBSC e VA: um bloco por subentrada** (3.10). Até à 3.9 só a linha que
  abre o campo gerava bloco: em `MT OBSC:N OF N4100 LAN S OF N3800 LAN` o S de
  N3800 ficava fora da decisão. Cada subentrada gera agora o seu, com a sua
  janela; a linha de abertura vazia (`MT OBSC:` antes de `17/19 N OF …`, ou
  `MT OBSC S OF …`) continua a dar toda a FIR. VA dentro de SIGWX abre o campo
  VA (quebra antes de `VA`) e fica em toda a FIR, como antes.
- **Vírgula decimal nos KM** (3.10): `LCA 1,5KM BR` → 1500 m (até à 3.9, 5000 m:
  apanhava o `5KM`). Só `\d{1,2},\d+` colado (`0800M BR, 5KM`, `1200M,5KM`,
  `2500,5KM` continuam a ser dois valores). Só a VIS lê KM.
- Qualificadores seguidos, com ou sem AND (`BTN N3840 AND N4100 E OF W00800`),
  são uma só área (2.3). A janela `HH/HH` pertence à subentrada que vem a
  seguir; uma subentrada sem janela vale para todo o período.
- **Janela seguida de superfície abre subentrada** (`… FG/BR 11/15 MAR AND COT
  LCA 0400-5000M`, GAMET real 270900/271500; 4.1). Até à 4.0 o `11/15 MAR AND
  COT` ficava na linha da subentrada `09/11 W OF W00715`: a linha inteira era
  recortada por MAR∪COT e a janela 11/15 perdia-se (VIS 200 m e base 100 ft só
  no mar e na costa → 37 pontos do interior em GO, sem aviso).
  `_partir_janela_superficie` parte a linha antes de cada `HH/HH MAR|LAN|COT`
  (com ou sem AND entre superfícies), excepto se o que está antes é só o nome
  do campo, ou se depois da superfície vem o fim da linha, outra janela ou um
  qualificador geográfico (fica como na 4.0). A 1.ª parte fica com a sua área
  inteira (sem recorte) e a sua janela; cada parte `HH/HH SUP` tem a sua janela
  e a superfície em **toda a FIR** — escolha conservadora: contém a alternativa
  "área da subentrada anterior ∩ superfície" (leitura A, confirmada pelo Duarte
  a 28-out-2026; a revisitar só se aparecer um caso real em que faça diferença). Cada parte é ainda **unida com a
  área que a 4.0 dava à linha inteira** (`_area_40`), para nunca ser mais
  permissiva: com superfície também na 1.ª parte (`09/11 MAR … 11/15 LAN …`)
  as duas ficam em MAR∪LAN dessa área, como na 4.0 (mais severo do que a
  leitura literal; a confirmar com o Duarte se aparecer). No GAMET real a união
  não acrescenta nada. Testado contra o motor da 4.0
  (`tests/referencia/app_4_0.py`, `test_v41.py`): arquivo a 28-out-2026, 0 mais
  permissivas, 37 mais severas (todas no 270900). Desde a 4.3 é um caso
  particular da regra seguinte (a partição da 4.1 só serve a leitura da 4.2,
  que é a garantia).
- **Janela a meio da linha abre sempre subentrada** (4.3, pedido do Duarte a
  28-out-2026). Até à 4.2 ficavam dois defeitos (iguais à 4.0, sem casos no
  arquivo): `09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR` (no fim da linha ou
  seguido de qualificador) recortava a 1.ª subentrada pelo MAR — a base de
  200 ft deixava de contar em terra (**optimista**); e em `09/11 0800M FG 13/15
  2000M BR` o 2000M ficava 09–11Z. `_cortes_janela` parte a linha antes de
  cada `HH/HH` (00–24) entre espaços, sem unidade a seguir (`002/006HFT`,
  `06/ 090HFT`, `260/009KT`, `20/24 KT`, `SFC/FL050` não são janelas), que não
  está no fim da linha e que vem depois de conteúdo do campo — não parte se
  antes só há nome do campo, área, superfície, LCA ou janelas (`N OF N4000
  11/15 BKN …` e `LCA 09/11 …` ficam; a janela depois de uma área comprida é
  lida mesmo para lá dos 24 caracteres). A parte nova tem a sua janela e a
  área do que vem a seguir: superfície → a superfície em toda a FIR (leitura
  A); qualificador → essa área; só valores → a área da subentrada que a linha
  já tinha, **com a superfície da parte anterior** (`09/11 MAR 0800M FG 13/15
  2000M BR` → o 2000M fica no MAR, como na 4.2; confirmado pelo Duarte a
  28-out-2026). LCA não passa de
  uma parte para a outra. Um `HH/HH MAR` que fica sozinho no fim da linha passa
  para o início da seguinte se ela abrir com qualificador (`… AGL 11/15 MAR` +
  `W OF W00800 BKN …`), como área e janela dela; os blocos da linha de onde
  saiu (o BKN 002 das 09–11Z) ficam `janela_ambigua` e contam sempre no resto
  do período — leitura conservadora, decisão do Duarte a 28-out-2026. O mesmo
  vale sempre que uma parte abre com `HH/HH SUP` + qualificador geográfico
  (`_AREA_INI_RE`: `WI …`, coordenadas, `WI 30NM OF …`, `ENTIRE FIR`, `N PART`,
  `ALONG`, diagonais, `N/S/E/W OF`, `BTN`), na mesma linha ou cedida à
  seguinte: os blocos de **toda a subentrada anterior** (também a linha que a
  abre, se a que cede é de continuação) ficam `janela_ambigua` (revisor).
  **Parte sem fenómeno** (revisor da 4.3: `09/11 0800M FG 11/15 BR`, `11/15
  BKN`, `11/15 OCNL`, `HH/HH MAR` sozinho no fim): a linha não foi lida por
  inteiro — **todos os blocos dela ficam `janela_ambigua`** (contam sempre no
  resto do período; também as linhas de continuação) e a parte avisa "Campo não
  interpretado" (regra da 3.9). Excepções: parte só `NIL`; e o texto **antes do
  1.º corte** quando uma parte seguinte tem fenómenos (`EMBD 10/12 ISOL TS`,
  `ISOL 10/12 EMBD TCU/CB …`: qualifica o que vem a seguir — não avisa, mas a
  linha fica ambígua). A janela de cada parte usa o **mesmo critério** de
  `_cortes_janela`: a 1.ª `HH/HH` válida (até 24, sem unidade) com só área,
  superfície, LCA ou janelas antes; outra qualquer (`SEV 05/10 FL`, `0800M FG
  13/15`) não é janela e o bloco fica `janela_ambigua`. Só no arquivo muda o
  `TURB:21/24 …` do 232100/240300 (a 4.2 só lia até 23; TURB MOD, informativo).
  `MetBlock.parte` guarda o texto da parte (diagnóstico e testes).
  Garantia contra a 4.2: `parse_gamet(_modo42=True)` corre a leitura da 4.2
  (só quando alguma linha é lida de outra forma) e regista a área de cada
  parte; cada parte nova é **unida com a área das partes da 4.2 de onde vêm
  os seus valores** (`_area_42`), e um bloco da 4.2 sem bloco novo tão severo
  que o contenha (`_domina`; ex.: `ISOL TCU/CB … 13/15 EMBD …`, em que o EMBD
  da linha inteira fazia ISOL_EMBD) entra tal como a 4.2 o lia, com
  `janela_ambigua`. Uma parte cortada de uma linha em que a 4.2 leu fenómenos
  não avisa "Campo não interpretado" (como na 4.2: basta um fenómeno na
  subentrada). Testado contra o motor da 4.2 (`tests/referencia/app_4_2.py`,
  `test_v43.py`): arquivo a 28-out-2026 (57 GAMETs) igual, 0 mais permissivas.
- Uma fatia pequena (< 1,5%) só se funde numa vizinha da mesma decisão se os
  motivos dela já estiverem na vizinha (3.2); senão fica cartão próprio. Antes,
  os motivos da fatia passavam para a região inteira.
- `BTN` aceita `AND` ou hífen entre os limites (`BTN N4050 - N3840`, 3.1).
- Uma subentrada que começa (depois da janela `HH/HH`) por algo com ar de
  qualificador geográfico (`N/NW… OF`, `BTN`, `WI`, `ALONG`, `N PART`,
  coordenada) mas de que `extract_polygon` não tira área vale para **toda a
  FIR** e gera um aviso "Área não reconhecida" (`subentradas_sem_area`; também
  no `scripts/analisar.py`) — até à 3.3 herdava em silêncio a área da anterior
  (pedido do Duarte, 3.4). `ENTIRE FIR` também dá toda a FIR, sem aviso.
  Linhas sem qualificador continuam a usar a área da subentrada; um
  qualificador fora da FIR continua a descartar o fenómeno; MAR/LAN/COT
  sozinhos não são área. Só conta o que já é início de linha (quebra injectada
  antes de `N OF N…`/`BTN N…` etc., ou quebra do texto) — não se injectam
  quebras novas.
- **Cardinal solto antes de BTN** (`S BTN N3720 - N3800`, GAMET real
  182100/190300; 3.5, opção (b) do Duarte a 19-out-2026): cardinal simples
  (N/S/E/W, sem `OF`/`PART`) imediatamente antes de `BTN` dá a **união** da
  faixa com o semiplano nessa direcção, a partir do limite mais extremo nessa
  direcção — `S BTN N3720 - N3800` → `S OF N3800`; `N BTN` → `N OF` a menor
  latitude; com longitudes, `E BTN` → `E OF` a mais a oeste, `W BTN` → `W OF`
  a mais a leste. Mantém as intersecções com LAN/MAR/COT e os outros
  qualificadores da linha. Gera sempre o aviso "Área alargada"
  (`subentradas_alargadas`; alerta no `scripts/analisar.py`). Eixo trocado
  (`E BTN N…`, `N BTN W…`) ou limites ilegíveis → a linha fica sem área (toda
  a FIR + aviso "Área não reconhecida"). A quebra injectada antes de `BTN N…`
  passa para antes do cardinal (que leva a janela consigo); um cardinal que
  já abre a linha/campo (`CLD:S BTN`) não é separado. O cardinal solto
  **nunca se junta por AND** a um qualificador anterior (`E OF W00800 S BTN …`
  fica em duas linhas, como na 3.4 — juntá-los dava `E OF ∩ S OF`, menor do
  que a faixa da 3.4; rejeitado pelo revisor no d043ce1). Na mesma linha, a
  área é sempre unida com a leitura da 3.4 (a linha sem os cardinais), porque
  a intersecção vazia → união podia dar mais área na 3.4. Até à 3.4 o
  cardinal era ignorado em silêncio e a janela `23/03` perdia-se. A área nova
  contém sempre a da 3.4 — testado contra o motor da 3.4
  (`tests/referencia/app_3_4.py`, `test_v35_contra_34.py`).
- **Diagonais** (`NE/NW/SE/SW OF …`, `_DIAGONAL_RE`) não são interpretadas: a
  linha onde aparecem, em qualquer posição, fica sem área legível → toda a FIR
  + aviso; num SIGMET sem `WI`, toda a área. Os cardinais `N/S/E/W OF` exigem
  fronteira de palavra (em `extract_polygon`). A junção por AND aceita
  diagonais (`[NSEW]{1,3} OF`), para a quebra antes do cardinal seguinte não
  separar a diagonal do resto da área. Até à 3.3
  `NW OF W00800` era lido como `W OF W00800`. Toda a FIR contém qualquer
  meia-FIR, por isso nunca é mais permissivo.
- **`D OF LINE p1 - p2 [- …]` no GAMET** (4.8, pedido do Duarte a 10-nov-2026;
  GAMET real 091500/092100 de 9-nov-2026: `SFC VIS:N OF LINE N3800 W01000 -
  N4000 W00630 LCA 1200-5000M` e o mesmo em `SIG CLD` com `LCA BKN 004`). Até à
  4.7.6 a subentrada ficava sem área → toda a FIR + aviso (regra da 3.4): a VIS
  1200 m e a base de 400 ft punham LPFR, LPBJ, LPFA, LPFC, LPPM, LP51, LP54,
  LP58, LP59 e LP78 em MARGINAL, todos a sul da linha. Agora é o semiplano do
  lado D da linha prolongada pelos troços das pontas — a geometria dos
  SIGMET/AIRMET (`_semiplano_linha`, 4.5) —, recortado à FIR e intersectado com
  os outros qualificadores da linha (com ou sem AND, antes ou depois) e com a
  superfície, **sem margem** (`_semiplanos_gamet`, chamado por
  `extract_polygon`). Só cardinais simples e coordenadas com minutos
  (`N3800 W01000`). A quebra injectada antes de `[NSEW] OF LINE` abre
  subentrada como `N OF N…`, a junção por AND conhece a linha toda
  (`_LINHA_TXT`: os pontos `- N4000 W00630` são dela, não um `BTN … - …`) e a
  janela no fim da linha anterior passa para ela (`_qual_ini`). **Na dúvida
  fica como na 4.7.6** (toda a FIR + aviso "Área não reconhecida"): diagonal
  (`NW OF LINE`; os boletins tratam-nas, mas no GAMET seguem a regra da 3.4),
  coordenadas só com graus (`N38 W010`, como `S OF N38` no GAMET, 4.6),
  `LINE` sem `D OF` ou com um só ponto, ponto a seguir à linha por ler (`… -
  N41 W006`, ponto sem hífen), linha degenerada ou a menos de 20° da direcção,
  intersecção vazia dentro da FIR (com os outros qualificadores, ou o semiplano
  fora da FIR) ou sem nada da superfície da linha — nunca descartada em
  silêncio. `LINE` em qualquer posição de uma linha sem área legível
  (`_LINE_RE`, como as diagonais) dá toda a FIR + aviso, nunca a área da
  subentrada anterior. **`EXC`/`OR` na mesma linha** (revisor do PR #45:
  `ENTIRE FIR EXC N OF LINE …` lia-se "a N da linha", sem aviso) → a linha fica
  como na 4.7.6 (toda a FIR), sempre com aviso (também depois de `ENTIRE FIR`),
  e a quebra não separa `EXC`/`OR` da linha que vem a seguir; EXC/OR sem `LINE`
  não mudam (a tratar à parte). No GAMET real: os 10 pontos do sul → GO, os outros 42
  NO-GO iguais, sem avisos de área, o `N OF N3845 ISOL/EMBD TCU/CB` continua
  subentrada própria; `scripts/analisar.py` deixa de dar "Palavras
  desconhecidas: LINE" (`LINE` no vocabulário; uma linha ilegível dá "Área não
  reconhecida"). **Secção II** (`nuvens_baixas_secn2`, mesma máquina) **com
  garantia** (revisor do PR #45): com `LINE` no campo, cada base fica com a área
  da 4.8 unida com a que a 4.7.6 dava à mesma base (fenómeno e valor; uma base
  da 4.7.6 sem igual na 4.8 entra como era) — a leitura da 4.7.6 é
  `parse_gamet(_modo476=True)` (sem a quebra, a junção e a área das linhas;
  `extract_polygon(…, linhas=False)`), igual ao motor da 4.7.6 no arquivo e em
  linhas geradas. Vale para as subentradas abertas pela linha ou que herdam a
  área dela (`MetBlock.linha`) e também para as outras do campo, que a quebra
  pode ler de outra forma (`… MAR BKN SC 004… W OF LINE … MAR AND COT …`: na
  4.7.6 o BKN 004 ficava em COT∪MAR). No 091500 o `AS/AC 060…HFT AMSL` depois
  de `S OF LINE … FEW/SCT SC/CU …` (ambíguo: o IPMA qualifica o AS/AC quando o
  quer numa área própria) mantém a nota em LPBG/LPSE/LP66; no 270900 a nota de
  LPSE fica (a área escrita, a N da linha, não chega a Seia). No arquivo a nota
  tem os mesmos pontos da 4.7.6 em todos os GAMETs; só sai a linha "área não
  reconhecida" no 170300, 202100 e 091500. A Secção I não tem esta garantia.
  Contra a 4.7.6
  (`tests/referencia/app_4_7_6.py`, `test_v48.py`): arquivo a 10-nov-2026 (108
  GAMETs, `comparar_versoes.py` com e sem `--indice`): 10 mais permissivas (os
  10 pontos do sul no 091500, todos fora do semiplano), 0 mais severas; sem
  `LINE` tudo igual. Os testes do arquivo contra motores anteriores saltam os 6
  GAMETs com `LINE` (`conftest.linha_48`; conjunto fixo em
  `test_arquivo_gamets_com_linha`).

- **CB/TCU colado a outra nuvem em SIG CLD vale em toda a FIR** (4.9, decisão do
  Duarte a 15-nov-2026; mudança de leitura, limiares iguais; GAMET real
  141500/142100 de 14-nov-2026: `SIG CLD:N OF N4000 LCA BKN 008-010/012HFT AGL
  18/21 N OF N3945 AND E OF W00830 LCA BKN 002-008/010HFT AGL ISOL TCU/CB
  018-030/XXXHFT AGL`). Até à 4.8.1 o `ISOL TCU/CB` herdava a área e a janela do
  BKN 002 (N de N3945 e E de W00830, 18–21Z) e 38 dos 52 pontos ficavam GO. O
  Anexo 3 da OACI (Tabela A5-3, Nota 3) pede a localização dos CB/TCU além das
  áreas de nuvem BKN/OVC, e o IPMA cola o CB à última linha de nuvem baixa
  (121500, 122100, 130300, 130900, 131500, 132100, 140300, 140900, 141500).
  Em SIG CLD, um grupo de CB/TCU (`_CB_GRUPO_RE`: `ISOL|OCNL|FRQ|EMBD[/…]
  TCU/CB|CB/TCU|CB`) **sem qualificador próprio imediatamente antes** (área ou
  superfície; LCA, janela e AND não contam — `_NAO_QUAL_PROPRIO_RE`) e **depois de
  outro conteúdo de nuvem na mesma subentrada** (na mesma parte, ou numa linha
  anterior da subentrada, ou na parte anterior de uma linha cortada por janela —
  `09/11 N OF N4000 BKN 002… 11/15 ISOL TCU/CB`), numa área que não é toda a FIR
  (também só superfície: `LAN AND COT LCA BKN 002… ISOL/EMBD TCU/CB`, 100300 de
  10-nov), passa para **toda a FIR e todo o período** (sem janela,
  `janela_ambigua=True`: conta sempre no resto do período; sem superfície; LCA só
  se estiver no texto do próprio grupo). A **base do próprio grupo** (`018-030/XXXHFT`,
  o número depois do CB) vai com ele — leitura conservadora: se o CB pode estar
  em qualquer lado, a base dele também (decide se for < 500 ft). Os outros blocos
  da subentrada (o BKN 002, a VIS) ficam exactamente como estavam. Ficam como na
  4.8.1: CB com área/superfície própria antes (`N OF N4000 ISOL TCU/CB`, `N OF N4000
  LCA ISOL …`, `21/24 N OF N4000 ISOL TCU/CB` do 142100, `BTN N4030 - N3800 MAR AND
  COT ISOL TCU/CB` do 061500, `MAR AND COT ISOL/EMBD TCU/CB` do 081500 — parte
  aberta pela superfície, 4.7.6 —, `S OF N4000 MAR ISOL TCU/CB` do 080900), CB a
  abrir o campo ou campo sem área (já é toda a FIR), TS em SIGWX, a Secção II
  (`nuvens_baixas_secn2` chama `parse_gamet(…, _cb_solto=False)`) e o AIRMET
  sintético (o campo sintético não tem área). As leituras das versões anteriores
  (`_modo42`/`_modo475`/`_modo476`, garantia e testes) não aplicam a regra:
  `_cb_solto=False` é a 4.8.1 (verificado no arquivo e em linhas geradas).
  `MetBlock.cb_solto` marca os blocos movidos (diagnóstico e testes). Toda a FIR
  contém a área antiga: nunca mais permissivo. Contra a 4.8.1
  (`tests/referencia/app_4_8_1.py`, `test_v49.py`): arquivo a 15-nov-2026 (128
  GAMETs, `comparar_versoes.py`): 0 mais permissivas, 207 mais severas (todas GO →
  MARGINAL: 121500 27, 122100 27, 130300 31, 130900 31, 131500 38, 132100 5,
  140300 5, 140900 5, 141500 38); com `--indice` 0 e 165 (o 140900 e 37 do 141500
  já eram NO-GO por SIGMET). 12 GAMETs lidos de outra forma (também 100300,
  100900, 101500, sem mudar decisões nos 52 pontos); os testes do arquivo contra
  motores anteriores saltam-nos (`conftest.cb_49`; conjunto fixo em
  `test_v49.test_arquivo_gamets_lidos_de_outra_forma`). **Janela própria do CB
  (6.0.1, decisão h.2 do Duarte a 20-nov-2026: "como for mais lógico e real")**:
  se a parte do CB abre com a sua própria janela (`15/18 ISOL TCU/CB 018-030/
  XXXHFT AGL`, GAMET real 151500/152100, depois de `18/21 … LCA BKN 002…`), o CB
  e a sua base continuam em toda a FIR (a área não foi dada) mas **só nessa
  janela** (`janela_ambigua` False); sem janela própria — janela da outra nuvem,
  como no 141500 — fica todo o período, como na 4.9. A decisão principal (pior
  caso do período) não muda (`comparar_versoes.py` 6.0 → 6.0.1, com e sem
  `--indice`: 0/0); só o resto do período do 151500 depois das 19:00Z (4 pontos
  do sul com "Resto: GO"). `test_v49` verifica a janela com um modelo
  independente (a parte abre com `HH/HH` e o grupo do CB) e o 151500 real às
  16:00Z e 19:30Z. `test_v472` passa a
  esperar MARGINAL ("CB ISOL") a S de N3830 no caso `N OF N3830 BKN 002-008/010/
  015HFT AGL ISOL TCU/CB …` (era GO), e `test_v476.test_casos_iguais_a_4_7_5`
  compara a leitura sem a regra.

- **`MT ABV nnnHFT AMSL` a meio da linha: o valor a seguir só no relevo** (7.1,
  decisão do Duarte a 25-nov-2026; mudança de leitura, limiares iguais; GAMETs
  reais 241500, 242100, 250300 e 250900 de 24/25-nov-2026: `SFC VIS:LAN LCA
  3000-5000M BR/RA/DZ MT ABV 035HFT AMSL 0200-5000M SN`, o 250300 com `N OF
  N3830`, o 250900 sem superfície e com `045HFT`). Até à 7.0 os dois valores
  ficavam na área da subentrada, os dois com o LCA (VIS 200 m LCA → MARGINAL em
  toda a terra) e a montanha perdia-se. **Só na SFC VIS** (o caso real e o que o
  Duarte decidiu; revisor do PR #70): `_corte_mt` parte a linha antes de `MT
  ABV nnnHFT AMSL` (ou `nnnnFT AMSL`) e a parte a seguir passa para uma linha à
  parte (continuação da subentrada: herda a área e a janela). **A parte de
  antes** fica como está (área, superfície; LCA só o que está escrito nela —
  na 7.0 um LCA depois do MT ABV valia para a linha toda: mais severo). **A
  parte depois** fica com a área da subentrada ∩ a superfície da parte de onde
  vem ∩ `_relevo_acima(limiar)` (as quadrículas de `_TERRAIN_MAX_FT`, inteiras,
  com MEF ≥ limiar — ≥ 3500 ft para `035HFT`, escolha do Duarte; sem ajuste à
  margem do MEF), **sem o LCA** da linha (só se estiver escrito depois do `MT
  ABV`: o LCA qualifica o 1.º valor; 200 m → NO-GO no relevo) e com a janela da
  parte. O motivo é o de sempre ("VIS 200m < 1500m"); o
  alcance vai nas notas da região ("VIS: apenas junto ao relevo com MEF ≥ 3500
  ft …", `MetBlock.relevo`, fora da igualdade) e num aviso `aviso` "**Valor só
  junto ao relevo**" (`avisos_relevo`; "entra na decisão" → etiqueta "conta para
  a decisão", porque muda onde o valor conta) com o limiar, "junto às serras,
  não necessariamente na pista" (redacção da nota AMSL da 4.4) e os aeródromos
  abrangidos. **Na dúvida fica como na 7.0**, com o aviso "Área não reconhecida
  … o `MT ABV` não foi lido: os valores ficam na área da subentrada": limiar
  ilegível ou sem AMSL (`XXXHFT`, `35HFT`, `035HTF`, `AGL`), nada a seguir, dois
  `MT ABV` na linha, `MT ABV` no início do campo/subentrada/parte (só área,
  superfície, LCA ou janela antes — `LAN LCA MT ABV …`, depois de `11/15` ou de
  uma superfície a meio), janela, superfície ou algo com ar de área depois, ou
  intersecção vazia (`S OF N3800 … MT ABV 050HFT`; aí o LCA da parte volta a
  valer para os dois, como na 7.0), ou o que vem depois não passa a **lista
  branca** (`_mt_vis_lista_branca`): tem de haver pelo menos um valor de VIS
  lido (100–9999 m ou KM) e nada além de valores de VIS, tempo presente
  (`_MT_VIS_WX`: `SN`, `FG`, `BR`, `RA`, `DZ`, `HZ`, `FU`, `SHSN`… e combinações
  com `/`), `LCA` e pontuação — `MT ABV 035HFT AMSL SN`, `… OBSC`, `… IN CLD`,
  `… 0200M SN BKN 002HFT AGL` ficam na dúvida. **Noutro campo** (SIG CLD, ICE,
  TURB, SFC WSPD/WIND, MTW, SIGWX, MT OBSC, VA) a linha fica **exactamente como
  na 7.0** — no SIG CLD com a base de 3500 ft AMSL que a 7.0 lê no nível do `MT
  ABV` (NO-GO no relevo) — e com o aviso "**MT ABV não interpretado**" (etiqueta
  "verificar"). Desde a 7.6.1 a frase diz que a app só o lê na SFC VIS e, logo a
  seguir à área, no SIG CLD. Revisor do PR #70 (e06475f, rejeitado): a 1.ª versão lia o `MT
  ABV` em todos os campos e tratava como lida uma parte sem valor ou com
  palavras por ler — `SIG CLD:LAN BKN 010/030HFT AGL MT ABV 035HFT AMSL OBSC`
  (ou `IN CLD`, `OBSC BKN 020/XXXHFT`, `ISOL TCU/CB 020/XXXHFT`) perdia a base e
  passava de NO-GO a GO/MARGINAL em 29 pontos. `leituras_relevo` (tipos "ok",
  "duvida", "outro") e `scripts/analisar.py` ("Área não reconhecida (MT ABV …)",
  "MT ABV não interpretado (campo …)") listam as leituras. As leituras das versões anteriores (`_modo42`/`_modo475`/`_modo476`)
  partem as linhas da mesma forma e dão a mesma área à parte do `MT ABV` — a
  garantia (`_area_42`) não a anula. **A Secção II e o AIRMET sintético ficam
  como na 7.0** (`parse_gamet(…, _mt=False)`: a nota nunca perde bases). `MT
  OBSC` não muda. **Mais permissivo do que a 7.0 só por leitura: SFC VIS fora
  do relevo** (aceite pelo Duarte): fora das quadrículas de montanha o valor do
  `MT ABV` deixa de contar — num texto hipotético `SFC VIS:LAN 6000M MT ABV
  035HFT AMSL 0200M` a 7.1 dá GO fora do relevo e a 7.0 dava NO-GO em toda a
  terra. Dentro das quadrículas ≥ limiar nunca é mais permissivo, e fora da SFC
  VIS é exactamente a 7.0 (`test_v71`, em linhas geradas de todos os campos). Nos 4 GAMETs reais (modo manual): os 21
  pontos (12 no 250900) nas quadrículas de montanha dentro da área da VIS ficam
  NO-GO; mudam só **LPCB, LPPN e LP57** (MARGINAL → NO-GO) no 241500, 242100 e
  250300 — os outros já eram NO-GO (base 200–400 ft LCA a N de N4000) —, e nada
  no 250900; fora do relevo, tudo igual (o 3000 LCA dá MARGINAL como o 200 LCA
  dava). `comparar_versoes.py` 7.0 → 7.1 no arquivo a 25-nov-2026 (169 GAMETs,
  com e sem `--indice`): **0 mais permissivas**, 9 mais severas (LPCB, LPPN,
  LP57 × 3). Contra a 7.0 (`tests/referencia/app_7_0.py`, cópia fixa do `app.py` do
  main 810bd55; não editar; `test_v71.py`): no arquivo só mudam os 4 GAMETs com
  `MT ABV` (`conftest.mt_71`; conjunto fixo em
  `test_v71.test_arquivo_conjunto_fixo`). Os módulos que comparam com motores
  fixos anteriores (os de `_MODULOS_SEM_70`) correm com a leitura **desligada**
  (`conftest._regra_71_desligada`: `_corte_mt` nunca parte = a 7.0), como a
  regra da 7.0; o `test_v43.test_arquivo_250300_secn2_janela_a_meio_da_linha`
  (GAMET 250300, nota da Secção II contra a 4.2) também.
- **`MT ABV nnnHFT AMSL` logo a seguir à área: a linha inteira só no relevo**
  (7.6, opção A do Duarte a 21-dez-2026; mudança de leitura, limiares iguais;
  GAMETs reais 190900, 191500, 192100, 200300 e 200900 de 19/20-dez-2026: `SFC
  VIS:… 09/12 N OF N3900 MT ABV 050HFT AMSL LCA 0400-1000M SN/FG`, `SIG CLD:… N OF
  N3900 MT ABV 050HFT AMSL LCA BKN 002-008/010HFT AGL`). Até à 7.5.1 os valores
  valiam em toda a área, com aviso, e no SIG CLD o próprio `050HFT AMSL` era lido
  como base ("BASE 0ft" junto ao relevo). Agora, **na SFC VIS e no SIG CLD**, os
  valores contam só na área ∩ superfície ∩ quadrículas inteiras com MEF ≥ nível
  escrito, **sem folga** (Viseu, MEF 4900, fica fora de `050HFT`), com a janela
  escrita antes (sem janela, todo o período) e o LCA escrito depois; o nível nunca
  é base. `_mt_inicio` decide pela linha toda, só com esta forma: [campo] [`HH/HH`]
  + área (`N/S/E/W OF`, `BTN`, `D OF LINE`, com ou sem AND, minutos < 60) e/ou
  superfície + `MT ABV nnnHFT|nnnnFT AMSL` + lista branca — na VIS a da 7.1
  (`_mt_vis_lista_branca`, e nenhum valor fora de 100–9999 m), no SIG CLD
  `_mt_cld_lista_branca`: só bases lidas por `_CLD_BASE_RE` com a quantidade
  escrita, em AGL ou sem referência, pelo menos uma BKN/OVC, LCA e pontuação. **Na
  dúvida é exactamente a 7.5.1, com o aviso de então**: CB/TCU, tipo de nuvem,
  OBSC, IN CLD, base AMSL, só SCT/FEW, dois `MT ABV`, algo com ar de área, janela
  ou superfície depois, LCA entre a área e o `MT ABV`, sem área nem superfície,
  `ENTIRE FIR`, diagonal, cardinal solto antes de `BTN`, coordenada com algarismos
  a mais, nível ilegível, intersecção vazia, janela depois da área, superfície a
  meio da linha, ou uma linha anterior que pode trazer parte da área (só com área,
  ou a acabar em `AND`/`OR`/`EXC` ou `HH/HH SUP`). No SIG CLD um `MT ABV` depois de
  um valor continua como na 7.0. **A linha não é partida** e `current_polygon` não
  muda: uma linha de continuação sem área fica com a área da subentrada, e um CB
  colado a seguir continua em toda a FIR (4.9). As leituras `_modo42/475/476`
  aplicam a mesma área: a garantia não a anula. Aviso "Valor só junto ao relevo"
  com texto próprio (`_FRASE_MT_76`), **sempre aberto** (`aviso_visivel`; o da
  7.1 continua em "A ter em conta"), e nota de alcance também para a BASE. Outros
  campos, Secção II e AIRMET sintético iguais. **Mais permissivo do que a 7.5.1**,
  de propósito: (1) fora do relevo, onde a linha deixa de contar; (2) no relevo, só
  porque o nível já não é base — com uma base ≥ 500 ft (`BKN 006/010HFT`) dá
  MARGINAL, a 7.5.1 dava NO-GO pela "BASE 0ft". No 200900 a principal continua 52
  NO-GO e o resto do período às 12:30, 13:30 e 14:59Z passa de 32 NO-GO / 20 GO a
  9 NO-GO (LPBG, LPBR, LPCH, LPMI, LPSE, LPVR, LP53, LP55, LP66) / 43 GO.
  `comparar_versoes.py` 7.5.1 → 7.6 no arquivo a 21-dez-2026 (268 GAMETs, com e
  sem `--indice`): 0 mais permissivas, 0 mais severas na decisão principal. Contra
  a 7.5.1 (`tests/referencia/app_7_5_1.py`, cópia fixa do `app.py` do main a8471a4;
  não editar; `test_v76.py`). `conftest._regra_71_desligada` desliga também esta
  leitura (`_corte_mt` → None). `scripts/analisar.py` conhece `FLnnn/nnn`.
- **Limiares de VIS e BASE pelo AIP português** (5.0, decisão do Duarte a
  15-nov-2026; mudança de regras, leitura igual). VIS MARGINAL passa de < 3000 m
  para **< 5000 m**: 5 km é o mínimo VMC do SERA.5001 no espaço G abaixo de
  3000 ft AMSL / 1000 ft acima do terreno; a redução a 1500 m (≤ 140 kt) só vale
  "quando prescrita pela autoridade competente" e o manual VFR do AIP (ENR 1.2)
  não a publica para voos diurnos — joga-se pelo AIP. VIS < 1500 m continua
  NO-GO (MARGINAL se LCA). BASE NO-GO passa de < 300 ft para **< 500 ft**: o
  ENR 1.2 do manual VFR proíbe voar abaixo de 500 ft fora da descolagem e da
  aterragem e no espaço G é preciso estar livre de nuvens. BASE MARGINAL passa de
  < 500 ft para **< 1000 ft** (GAFOR/DWD: MIKE; coincide com o critério de SIG
  CLD). Vale também para os AIRMETs (mesma `decision()`). A nota informativa da
  Secção II passa a < **1000 ft** nas bases AGL (`_NUVEM_BAIXA_AGL_FT`) e
  continua a menos de 500 ft do MEF nas bases AMSL (`_NUVEM_BAIXA_FT`; o MEF já
  inclui obstáculos e margem — com 1000 ft os pontos assinalados no arquivo
  passavam de 228 para 460), decisão do Duarte a 15-nov-2026. As cópias de
  referência recebem o mesmo limiar e o cabeçalho novo da nota. Os testes que comparam a
  leitura com as cópias fixas de `tests/referencia/` carregam-nas com
  `conftest._extract_engine_ref`, que lhes dá os limiares da 5.0 (sem isso a
  comparação misturava leitura e limiares); `_extract_engine` não mexe em nada
  (scripts e NiceGUI). Contra a 4.9 (`comparar_versoes.py`, arquivo a
  15-nov-2026, 130 GAMETs): **0 mais permissivas**, 494 mais severas em 26
  GAMETs (468 MARGINAL → NO-GO, 26 GO → MARGINAL).

- **Coordenada com algarismos a mais** (`N OF N39300`; 7.5.1, opção 1 do Duarte a
  18-dez-2026; limiares iguais; GAMET real 171500/172100 de 17-dez-2026: `SIG
  CLD:N OF N39300 LAN LCA BKN 002-004/012HFT AGL`). Só nos qualificadores do GAMET
  `N/S OF Nddddd…` (normal: 4 algarismos) e `E/W OF Wdddddd…` (normais: `W00800`
  e `W0800`) — `_COORD_MAIS_RE`, `_coords_a_mais`. Até à 7.5 liam-se os primeiros
  algarismos (N3930) e o resto era ignorado em silêncio; com `S OF N33900` (N3390)
  a área caía fora da FIR e o fenómeno desaparecia sem aviso (GO em vez de NO-GO).
  Agora a leitura mantém-se, sempre com o aviso "**Coordenada com algarismos a
  mais**" (`avisos_coordenadas`, etiqueta "verificar": o texto, o que foi escrito,
  como foi lido, onde conta). Os valores contam em **toda a FIR** (∩ a superfície
  escrita), e o aviso di-lo, se os minutos lidos forem ≥ 60, ou se a área ficar
  vazia: fora da FIR, **sem área comum** com os outros qualificadores da linha (não
  a união da regra geral: `extract_polygon(…, uniao=False)`), ou sem nada da
  superfície escrita, também numa parte ou linha que herda a área (`coord_atual`;
  na mesma linha, as partes que têm área ficam com a leitura). `_ler_area` (em
  `parse_gamet`) aplica a regra também nas leituras `_modo42/475/476`, para a
  garantia valer nas áreas novas. Pormenores conservadores: um CB colado a outra
  nuvem continua em toda a FIR e todo o período (a toda a FIR por esta regra não
  conta como área escrita); o valor de um `MT ABV` conta em toda a área, sem o
  recorte do relevo e sem o LCA da linha; com 6+ algarismos numa latitude, ou
  qualquer longitude a mais, a junção por AND não junta o qualificador seguinte
  (`N OF N393000 AND E OF W00800`) e conta, como na 7.5, só a área da linha
  seguinte (maior do que a intersecção) — o aviso di-lo —, ou toda a FIR se a da
  coordenada não existir ou não houver área comum (`coord_pend`). Como até à
  7.5, uma coordenada a mais não é um termo de área para `_SO_AREA_TOK_RE`: a
  janela/superfície a seguir parte a linha, e um `N OF N39300 ISOL TCU/CB` conta
  em toda a FIR (4.9) — mais severo, fica. **Não mudam**: coordenadas normais (um
  `S OF N3390` de 4 algarismos era descartado em silêncio até à 7.6; desde a 7.6.1
  conta em toda a FIR, ver abaixo), `BTN` (a
  mais no 1.º limite → a área não se lê; no 2.º, `BTN N3800 AND N39300`, lê-se
  N3930 sem aviso do briefing: o `analisar.py` continua a dar "Palavras
  desconhecidas"), `D OF LINE` e os SIGMET/AIRMET (`_coord=False` no AIRMET
  sintético; um `S OF N33900` aí continua a dar "fora da área do GAMET"). Secção
  II: a mesma leitura (a nota nunca perde bases) e uma frase na nota, sem aviso
  próprio. `scripts/analisar.py`: alerta "Coordenada com algarismos a mais (N39300
  lida como N3930) → …" em vez de "Palavras desconhecidas". No GAMET real as
  decisões não mudam (32 NO-GO, 20 MARGINAL). Contra a 7.5
  (`tests/referencia/app_7_5.py`, cópia fixa do `app.py` do main c9119ad; não
  editar; `test_v751.py`): `comparar_versoes.py` no arquivo a 18-dez-2026 (256
  GAMETs, com e sem `--indice`): 0 mais permissivas, 0 mais severas.

- **Coordenada normal com minutos impossíveis** (`S OF N3390`, `N OF N3970`, `W OF
  W00890`, `E OF W0790`; 7.6.1, pedido do Duarte a 21-dez-2026, levantado pelo
  revisor do #86; limiares iguais; nenhum caso no arquivo). Só em `N/S/E/W OF` do
  GAMET, minutos 60–99: até à 7.6 lia-se 34°30' e, fora da FIR, o fenómeno
  desaparecia sem aviso (GO). Agora segue o caminho da 7.5.1 para minutos ≥ 60
  (`_COORD_MAIS_RE` apanha também estas; `coords` = (escrita, lida, False) com
  escrita == lida, `_so_minutos`): os valores contam em **toda a FIR** ∩ a
  superfície escrita, com o aviso "**Coordenada com minutos impossíveis**"
  (também na nota da Secção II e no `scripts/analisar.py`); um `MT ABV` nessa
  linha conta em toda a área, sem o recorte do relevo. Só mais severo. **Iguais à
  7.6**: coordenadas válidas fora da FIR (`S OF N3500`, descartadas de
  propósito), `BTN`, `D OF LINE`, diagonais, SIGMET/AIRMET. No mesmo PR, o aviso
  das coordenadas com algarismos a mais passa a dizer que **o CB conta em toda a
  FIR** quando é esse o caso (4.9: `N OF N39300 ISOL TCU/CB …`; `nb_cb` em
  `coordenadas_a_mais`) — só texto. Contra a 7.6 (`tests/referencia/app_7_6.py`,
  cópia fixa do `app.py` do 25126b7; não editar; `test_v761.py`).

Não há sectores fixos. A app teve 3 sectores (Norte/Centro/Sul) até à v17;
foram substituídos por geometria dinâmica porque marcavam um sector
inteiro como NO-GO quando só uma fatia estava afectada — Bragança e Porto
estão ambos no "Norte" mas podem ter condições muito diferentes.
`ZONES` e `SECTOR_*` (sectores inferiores oficiais) servem apenas para
definir `FIR_POLYGON` — não entram na decisão.

## Regras de decisão

| Condição | Decisão |
|---|---|
| VIS < 1500 m (geral) | NO-GO |
| VIS < 1500 m (LCA) | MARGINAL — é local |
| VIS < 5000 m | MARGINAL (desde a 5.0; até à 4.9 < 3000 m) |
| Base < 500 ft AGL | NO-GO (desde a 5.0; até à 4.9 < 300 ft) |
| Base < 1000 ft AGL | MARGINAL (desde a 5.0; até à 4.9 < 500 ft) |
| Base < 500 ft / < 1000 ft com **LCA** | igual à base geral: NO-GO / MARGINAL — **o LCA não atenua a base** (só a VIS tem a excepção LCA) |
| TS ISOL | MARGINAL |
| TS OCNL / FRQ / EMBD / ISOL_EMBD / GEN | NO-GO |
| CB em SIG CLD, ISOL | MARGINAL (desde a 2.0) |
| CB em SIG CLD, EMBD / OCNL / FRQ / sem qualificador | NO-GO (desde a 2.0; TCU sozinho não conta) |
| TURB ou ICE **SEV** (ou HVY) | NO-GO |
| TURB / ICE / MTW SEV com o limite inferior escrito a partir do FL100 (`ABV FL100`, `FL120/FL150`), sozinho na linha | **GO COND.** — "GO abaixo do FL090" (1000 ft abaixo do limite; desde a 7.0) |
| TURB ou ICE MOD | informativo, não altera decisão |
| MTW (onda de montanha) SEV | NO-GO |
| MTW MOD | MARGINAL (≠ TURB MOD: descendentes junto ao relevo) |
| TURB / ICE / MTW sem intensidade escrita, só com o nível | NO-GO, como SEV, com aviso; nunca GO COND. (desde a 7.8) |
| SFC WSPD ≥ 30 kt | NO-GO |
| SIGWX SQL / FZRA / FZDZ / DS / SS / GR / FC | NO-GO |
| MT OBSC | NO-GO |
| VA (cinzas vulcânicas) | NO-GO |
| SIGMET activo com área legível (página do IPMA / arquivo) | NO-GO na área + 10 NM, estendida pelo MOV (desde a 3.0; `D OF LINE` como semiplano desde a 4.5) |
| SIGMET só de TURB/ICE/MTW SEV com todos os níveis escritos acima do FL195 (`FL220/430`, `ABV FL250`) | informativo, não altera a decisão (desde a 6.0; SERA.5005(d)(2): o VFR não se faz acima do FL195) |
| SIGMET só de TURB/ICE/MTW SEV com o limite inferior escrito entre o FL100 e o FL195 (`FL120/210`) | **GO COND.** na área + 10 NM e MOV — "GO abaixo do FL110" (desde a 7.0) |
| SIGMET sem área legível, ENTIRE FIR, ou só o identificador no GAMET | NO-GO em toda a área |
| SIGMET referido no GAMET que se sabe terminado (expirou / CNL) | não conta; aviso (desde a 3.2). Estado desconhecido → toda a área |
| AIRMET em vigor (página do IPMA / arquivo) | as regras acima, na área do AIRMET, **sem margem**, estendida pelo MOV (desde a 4.0). Área/MOV ilegível → toda a FIR + aviso |
| AIRMET em vigor com fenómeno ilegível | MARGINAL na área do AIRMET + aviso "AIRMET não interpretado" (desde a 4.0) |

**Mudar uma regra obriga a actualizar `docs/regras-piloto.md`** (21-dez-2026,
g.4 do relatório W51). É o único ficheiro, além do texto do GAMET, que os agentes
`piloto` podem ler: a tabela acima em linguagem de piloto, as convenções de área
e de horas, as duas decisões, os 52 pontos (coordenadas, LAN/COT, MEF) e o MEF
por quadrícula — **sem** dizer como a app lê ou falha formatos, sem versões nem
histórico, para a segunda leitura ser mesmo às cegas. Vale também para uma
leitura que mude onde um valor conta (CB colado, `MT ABV`, janelas, superfície) e
para pontos ou MEF novos. `test_regras_piloto.py` falha se a tabela, os limiares,
as constantes, os pontos ou o MEF divergirem do `app.py`, ou se `decision()`
ganhar um fenómeno que não esteja no ficheiro.

**Aviso do SIGMET referido no GAMET (7.6.1, relatório de 20-dez-2026; só
texto).** GAMET real 191500/192100 com `SIGMET APPLICABLE:U02` (SFC/FL030,
terminado às 16Z): às 20Z, com o U05 (FL160/400) em vigor, o aviso dizia "U02, a
partir do FL160", e das 16 às 19Z "SIGMET APLICÁVEL". Agora um referido que se
**sabe** terminado (`sigmets_terminados`) diz sempre "já não está em vigor", haja
ou não outros; um id repetido conta uma vez; com vários ids, um aviso para os terminados e outro só para os
restantes (activos ou desconhecidos, como antes); o nível GO COND. do aviso é o do
SIGMET referido, nunca o de outro. Regiões, faixa e decisões iguais.

**Base LCA (nota, decisão do Duarte a 30-nov-2026; só documentação, a regra
já era esta).** `LCA BKN 002-008/010HFT AGL` dá NO-GO como `BKN 002…`: a
excepção LCA da tabela é só da visibilidade. O LCA não diz onde é — pode ser
em cima da pista —, e nuvem a 100–200 ft em dia de nevoeiro é a situação em
que um ultraleve fica apanhado. O motivo continua "BASE 200ft < 500ft" e o
quadro mostra "(local)". Os agentes `piloto` levantavam isto como dúvida em
quase todos os GAMETs com nuvem baixa (relatório W48, g.2): não é dúvida, é a
regra.

**Camada no motivo (4.7.1, pedido do Duarte a 4-nov-2026).** O motivo "TURB
SEV …" / "ICE SEV …" / "MTW SEV|MOD …" mostra só as camadas dos eventos com
esse nível (`_camadas_de`, sem repetições). Até à 4.7, numa célula com TURB SEV
SFC/FL070 e TURB MOD SFC/FL060 (GAMET real 030900/031500) aparecia "TURB SEV
SFC/FL070/SFC/FL060". Só muda o texto: decisões, `turb_layers` e `ice_layers`
(que o briefing e o PDF usam) ficam iguais.

**Motivos de regiões fundidas (4.7.3, pedido do Duarte a 7-nov-2026).** GAMET
real 061500/062100: o CB (`BTN N4030 - N3800 MAR AND COT ISOL TCU/CB`) só cobre
LPCS/LPSC/LP49/LP63, mas `_merge_slivers` juntava a fatia de 1,2% com o CB à
região do interior norte (a 1.ª escolha, `_assinatura`, não compara CB, WSPD,
MTW, SIGWX, SIGMET nem AIRMET) e `_absorb_values` unia os motivos: LPBG/LPCH/LPPR
diziam "CB ISOL". A fusão fica igual (polígonos, decisões, valores);
`_motivos_fundidos` deixa pleno só o motivo que vale nas duas partes (base pelo
limiar, valor mais baixo) e marca o resto `parte da zona: <motivo>`
(`_MOTIVO_PARCIAL`; não é "LCA"). Nenhum motivo desaparece; a coluna CB/TS diz
"CB (parte da zona)". Contra a 4.7.2 (`tests/referencia/app_4_7_2.py`,
`test_v473.py`): arquivo a 8-nov-2026 (101 GAMETs, manual e `arquivo_hist`)
com regiões, valores, avisos, resto e decisões (52 pontos + grelha) iguais e os
mesmos motivos sem o prefixo; 9 GAMETs ganham motivos parciais (em manual só o
061500 e o 060900 de 6-set; com os SIGMETs do arquivo, sobretudo "SIGMET …"/TS
de fatias NO-GO absorvidas). Oráculo: cada motivo pleno vale em cada ponto da
região. Os testes contra a 4.1 (`test_v42.py`) comparam os motivos sem o
prefixo (`conftest.motivos_sem_parcial_473`).

**Notas de regiões fundidas (4.7.4, pedido do Duarte a 8-nov-2026).** O mesmo
para as notas de alcance (`region["notas"]`, linha "Alcance" do cartão e do
PDF): no GAMET real 061500 a região do interior norte (LPBG/LPCH/LPPR) dizia
"BASE: apenas sobre a costa e o mar (área já recortada); CB: apenas sobre a
costa e o mar", vindas da fatia costeira — como se a base de 400 ft não contasse
em terra. `_absorb_values` usa `_notas_fundidas` (regra de `_motivos_fundidos`):
plena só a nota que vale nas duas partes, o resto `parte da zona: <nota>`, no
fim; nenhuma desaparece. A escolha da vizinha (`_assinatura`, `_motivos`,
`_grupo`) não lê notas: fusões iguais. `annotate_window_notes` continua a
reconhecer a janela com o prefixo. Contra a 4.7.3 (`tests/referencia/
app_4_7_3.py`, `test_v474.py`): arquivo a 8-nov-2026 (101 GAMETs, manual e
`arquivo_hist`) com regiões, polígonos, valores, motivos, avisos, resto e
decisões (52 pontos + grelha) iguais e as mesmas notas sem o prefixo; 8 GAMETs
ganham notas parciais (6 em manual). Oráculo: cada nota plena de superfície/
janela vale em cada ponto da região. `comparar_versoes.py --indice`: 0 mais
permissivas, 0 mais severas. Os testes contra a 4.1/4.7.2 comparam as notas sem
o prefixo (`conftest.notas_sem_parcial_474`).

TURB e ICE severos forçam NO-GO desde a v23: a maioria dos ultraleves não
tem sistemas de degelo nem margem estrutural para turbulência severa.

**SIGMET (3.0, decisão do Duarte a 17-out-2026).** Até à 2.7 qualquer
SIGMET punha NO-GO em toda a FIR, porque a app só tinha o campo
`SIGMET APPLICABLE` do GAMET, que não traz geometria. Desde que lê o SIGMET
completo (página do IPMA e arquivo), usa a área dele: `area_sigmet()` lê
`WI <polígono>`, `WI nnNM OF <ponto>` e os qualificadores do GAMET
(`N OF …`, `BTN …`) — coordenadas `Nnn[nn] Wnnn[nn]` (os minutos podem faltar
e valem 00', Anexo 3; 3.5, decisão do Duarte a 19-out-2026 — o SIGMET real U02
de 18-out com `N3347 W018` punha NO-GO em toda a FIR) —, junta `_SIGMET_MARGEM_NM` (10 NM) e, com `MOV dir nnKT`,
estende a área na direcção do movimento desde a hora da observação
(`OBS AT`, se anterior) até ao fim da validade.
`blocos_sigmet()` transforma cada SIGMET num `MetBlock("SIGMET")`, que entra
em `compute_dynamic_regions` como qualquer fenómeno (decisão NO-GO).
Continua a ser **toda a área** quando: a área não é legível, há `ENTIRE FIR`
ou uma `LINE` que não se lê (ver abaixo), o `MOV` não tem direcção/velocidade
legível, ou o GAMET refere um SIGMET cujo texto completo não está disponível
(ex.: GAMET colado à mão).

**Níveis dos SIGMET (6.0, decisão do Duarte a 19-nov-2026; mudança de regra).**
O VFR não se faz acima do FL195 (SERA.5005(d)(2), salvo reserva de espaço ou
autorização do ATS até ao FL285). Até à 5.1.5 os níveis não contavam e um
SIGMET de turbulência na alta altitude punha NO-GO na sua área como se fosse
junto ao chão — SIGMETs reais U01/U02 de 19-nov (`SEV TURB FCST … FL220/430`,
35% da FIR em NO-GO), U02/U03 do 141500 (FL310–420, 37 pontos GO → NO-GO) e U03
do 151500 (FL240–400), pendente desde a W42. Desde a 6.0 `sigmet_acima_vfr()`
usa uma **lista branca** (revisor do PR #58): nenhum outro fenómeno em todo o
texto (`_OUTRO_FEN_RE`, com qualquer palavra começada por `TS` — `TSRA`), e
tirado o cabeçalho **só se for exactamente o do IPMA**, ancorado no início
(`^LPPC SIGMET [A-Z]\d{1,2} VALID \d{6}/\d{6} LPPT- LPPC LISBOA FIR `; os 80
SIGMETs do arquivo casam todos; 2.ª, 3.ª e 4.ª revisões: um corte mais solto
apagava um `EMBD TS`, um `SFC/FL100` ou um `SFC`/`TSRA` no nome da FIR ou no
identificador — com outra forma não se corta nada e o corpo não começa por
`SEV`, por isso conta),
o corpo tem de começar por um só `SEV TURB|ICE|MTW`, ter **um só** grupo de
níveis `FLaaa/bbb` ou `ABV FLaaa` com o limite inferior acima do FL195
(`FL430/220` → 220; `FL200/150` → 150), e, tirados esses e `OBS`/`FCST [AT
hhmmZ]`, a área (coordenadas, `WI`, `OF`, `BTN`, `LINE`, `nnNM`, `ENTIRE FIR`,
cardinais, `AND`, `-`), `MOV dir nnKT|KMH`/`STNR`, `INTSF`/`WKN`/`NC` e `=`,
não pode sobrar nada — qualquer outra coisa (`OCNL TSRA`, um segundo
fenómeno, `040/060`, `1500 M`, `F050/150`, `FL150`, `SFC-FL100`, `(CAT)`,
minúsculas) → None, o SIGMET conta. Os 20 SIGMETs do arquivo que saem da
decisão (todos SEV TURB, FL200–FL350; o U03 192100 de 19-nov entrou a
20-nov, o U01 271055 de 27-nov, FL350/370, a 28-nov, e o U01 291920 e o U02
292320 de 29-nov, FL300/430 e FL300/400, a 30-nov, confirmados no relatório
diário) são um conjunto fixo em
`test_v60.test_arquivo_conjunto_fixo_dos_sigmets_altos`, que falha se
aparecer outro. Então `blocos_sigmet` dá um bloco
`SIGMET_ALTO` (não NO-GO): `decision()` junta o motivo "SIGMET … (acima dos
níveis VFR)" sem mudar o nível, `classificar_motivo` dá-lhe "INFO", o painel
da zona diz "… — acima dos níveis VFR (o VFR não se faz acima do FL195):
informativo, não entra na decisão". Se todos os SIGMETs em vigor forem assim:
faixa "ACIMA FL195" (sem cor) e aviso `info`; com `SIGMET APPLICABLE` e o
texto disponível, aviso `aviso` (não força toda a FIR). Continuam NO-GO como
até à 5.1.5: limite inferior na superfície ou até ao FL195 (`ABV FL195`
incluído), só o topo (`TOP FL340`), níveis por ler, outro fenómeno, `SEV ICE
(FZRA)`, e o SIGMET só referido no GAMET sem o texto completo. Na dúvida, o
SIGMET conta (revisão do agente `parser`: as leituras optimistas da 1.ª versão
estão em `test_v60.py`). Também (relatório W46, g.6) o aviso de SIGMETs não
referidos no GAMET e todos acima do FL150 deixa de dizer "provavelmente emitido
depois dele" — o GAMET é BLW FL150 e não os tem de referir (só texto). Os
testes do arquivo contra motores anteriores tiram do índice os SIGMETs altos
(`conftest.indice_sem_altos_60`) e repõem o texto antigo desse aviso
(`conftest.avisos_redaccao_60`); `test_v51` passa a ignorar "INFO" no pior
nível e verifica a descrição com o U01 a `SFC/FL100`.

**GO condicional (7.0, decisão do Duarte a 21-nov-2026; mudança de regra).**
"Não faz sentido nenhum dar NO-GO quando o piloto vai voar muito abaixo dessa
altitude." Decisão nova **`GO COND.`** (`GO_COND`), entre GO e MARGINAL
(GO < GO COND. < MARGINAL < NO-GO), **azul** no mapa (`#3B82F6`; o informativo
do quadro passa a cinzento). Dá-a um fenómeno severo que só existe acima de um
nível que o VFR baixo não atinge, com o **tecto 1000 ft abaixo** do limite
inferior escrito (`_COND_MARGEM_FL`): "GO abaixo do FL090" para `ABV FL100`.
Só a partir do **FL100** (`_COND_MIN_FL`): o tecto (FL090) fica sempre ≥ 1500 ft
acima do relevo mais alto da FIR (MEF 7500 ft) e não é preciso olhar para o
relevo — escolhas do Duarte (margem 1000 ft, ≥ FL100, entre GO e MARGINAL; GAMET
também, com o mesmo limite). Onde:
- **GAMET**: TURB/ICE/MTW SEV cuja camada é só `ABV FLnnn` ou `FLaaa/FLbbb`
  (`inferior_camada`, com tendência opcional) e o limite ≥ FL100, **todas** as
  SEV desse tipo na célula (uma SEV sem limite ou abaixo → NO-GO como antes).
  Mais de um nível na mesma linha (`SEV ABV FL120 SFC/FL050`) → a camada guarda
  todos (`_varios_niveis`) e nunca dá GO COND. MTW MOD continua MARGINAL.
  **Lista branca do campo inteiro** (`campos_cond_ok`, revisão do agente
  `parser`): só há GO COND. se, tirados os pares intensidade + camada (`MOD/SEV
  ABV FL120`), a área, a superfície, LCA, as janelas, a tendência, `MOV` e a
  pontuação, não sobrar nada no campo — uma forma de nível que a app não conhece
  (`SFC/050`, `A030`, `1500M`, `FL 030/060`), um nível sem intensidade numa linha
  de continuação, outro fenómeno (`FZRA`, `LLWS`) ou um campo desconhecido colado
  → a camada fica "(nível por confirmar)" e dá NO-GO como na 6.1. Na garantia
  das versões anteriores, um SEV condicional não domina (`_domina`) um SEV antigo
  sem camada condicional ou mais baixa: o antigo entra como era (NO-GO). Casos
  reais: `ICE: … MOD/SEV ABV FL100/FL120` (10 GAMETs do arquivo a 21-nov,
  conjunto fixo em `test_v70`); `ABV FL090` (4 GAMETs) continua NO-GO. A TURB do
  GAMET vem sempre desde a superfície: não muda.
- **SIGMET**: a mesma lista branca da 6.0 (`nivel_sigmet_lista_branca`) com o
  limite inferior entre o FL100 e o FL195 (`sigmet_condicional`) → bloco
  `SIGMET_COND` (camada `FLnnn`) na área + 10 NM e MOV. Casos reais: I01 de
  17-nov (`SEV ICE … FL120/210`), I01/I02 de 18-nov e I01 de 20-nov (FL100), U02
  de 21-nov (`SEV TURB … FL170`) — 9 no arquivo. Faixa `≥ FLnnn` (azul) e aviso
  `aviso` se todos os SIGMETs em vigor forem condicionais/altos; com um a dar
  NO-GO, como antes. Só referido no GAMET sem o texto → toda a área NO-GO.
`decision()` junta o motivo condicional ("ICE SEV ABV FL120 — risco severo — GO
abaixo do FL110", "SIGMET I01 (SEV ICE) — … — GO abaixo do FL110") e só no fim,
se a célula ainda for GO, passa a GO COND.; numa zona MARGINAL/NO-GO o motivo
fica como condição extra. `classificar_motivo` dá-lhe o nível GO COND. e o
limite (`FL110`). Os scripts conhecem a decisão (`comparar_versoes.py`,
`comparar_piloto.py` — "GO COND.", "GO condicional", "GO-COND" —, `analisar.py`).
Revisor do PR #66: o porquê do veredicto, em GO COND., diz o tecto **mais
baixo** de todas as zonas (`tecto_regiao`) e o motivo que o dá; "O meu
aeródromo", o painel da zona e os cartões da NiceGUI mostram "· abaixo do
FLnnn" (só em GO COND.; ao lado de um NO-GO lia-se "NO-GO só abaixo do…"); o chip tem classe própria (`_classe_dec` → `gv-GO-COND`, azul); e o
**AIRMET fica de fora** (decisão do Duarte: GAMET e SIGMET) — um AIRMET com
TURB/ICE/MTW SEV continua NO-GO (a camada leva " (AIRMET)").
Testes: `test_v70.py`. Os módulos que comparam com motores fixos anteriores
correm com a regra **desligada** (`conftest._regra_70_desligada`:
`_COND_MIN_FL` inatingível = a 6.1), e o `test_v70` verifica no arquivo
(manual e `arquivo_hist`) que a 7.0 só é menos severa do que essa decisão onde
há um motivo condicional, e nunca abaixo de GO COND. Três casos do
`test_v60.test_continua_no_go_como_antes` (FL150/250, FL195/300, SEV ICE
FL100/190) passaram para o `test_v70` como GO COND.

**`D OF LINE …` (4.5, pedido do Duarte a 1-nov-2026).** Casos reais: SIGMET
T01 311035/311330 (`SW OF LINE N3508 W01641 - N35 W01628 AND W OF LINE N35
W01628 - N3149 W01734`) e T01 010450/010850 (`S OF LINE N3430 W01728 - N3430
W01728 AND SW OF LINE …`), EMBD TS oceânica a mais de 100 NM da área do GAMET;
até à 4.4 qualquer `LINE` dava toda a área e o continente ficou 7 h em NO-GO.
`_area_linhas()`/`_semiplano_linha()`: cada `D OF LINE p1 - p2 [- …]` (D = N,
S, E, W, NE, NW, SE, SW) é o semiplano do lado D da linha, **prolongada pelos
troços das pontas** (a linha vai até à fronteira da FIR); vários, com ou sem
AND, são **intersectados** (como os qualificadores do GAMET). Geometria em
graus, como os polígonos WI, recortada a uma caixa à volta da área do GAMET
alargada 10° (`_LINHA_CAIXA_GRAUS`). Depois, margem de 10 NM e MOV como
qualquer SIGMET (AIRMET: sem margem). Na dúvida, para o lado maior: linha
degenerada (todos os pontos iguais — gralha real do T01 de 1-nov) ou direcção
a menos de 20° de um troço → esse qualificador não restringe; nenhum que
restrinja, intersecção vazia, `LINE` sem `D OF` ou com um só ponto, `LINE`
junto com `WI`/`BTN`/`N OF N…`/coordenadas soltas, mais de uma posição
(`OBS AT … FCST AT …`: intersectar as linhas das duas perdia a prevista —
revisor do #32; também linhas não seguidas — só `AND` entre elas — ou
`OBS`/`FCST`/`AT hhmmZ` depois da 1.ª linha), ou `MOV` de mais de 360 NM (`_LINHA_MOV_MAX_NM`, a folga da
caixa) → toda a área. O MOV desloca com o cos dos dois extremos de latitude da
área do GAMET (±1°) e fica a envolvente — com o cos da caixa (52°), um MOV na
diagonal encurtava a margem para 5–8 NM (revisor do #32). A faixa continua a
dizer ACTIVO e o alerta "fora da área do GAMET".
Os níveis (`TOP FL340`, `SFC/FL080`) ainda não restringem a decisão.
Desde a 4.8 a mesma geometria lê `D OF LINE` no GAMET (ver "`D OF LINE` no
GAMET" acima; sem margem).

**BTN degenerado e COT em km (4.5.2, pedido do Duarte a 2-nov-2026; sem caso
real).** Um `BTN` com os dois limites iguais (`BTN N3945 AND N3945`,
`S BTN N3945 - N3945`, `BTN W00800 - W0800`; `_btn_degenerado`) dava área
vazia: SIGMET/AIRMET "fora da área do GAMET" sem aviso (também com MOV) e
subentrada do GAMET descartada em silêncio. Agora não é área legível, como a
linha degenerada do `D OF LINE`: `extract_polygon` devolve None → SIGMET toda a
área ("área ilegível"), AIRMET toda a FIR + aviso "Área do AIRMET não
reconhecida", Secção I do GAMET toda a FIR + aviso "Área não reconhecida"
(regra da 3.4). Na Secção II (`nuvens_baixas_secn2`, só informativa) a nota
"Nuvens baixas" fica em toda a FIR, **sem** o aviso "Área não reconhecida"
(revisor do #35). BTN com limites diferentes fica igual. **COT**: o buffer da
costa era em graus (`10/111`, ~7,7 km em longitude a 40°N); agora é em km reais
(`_faixa_costeira_km`: cada troço com a longitude escalada pelo cos da latitude
mais a norte, raio corrigido para o polígono inscrito), unido ao antigo — ≥ 10
km em todas as direcções, nunca menor (área +19%). LAN/MAR não mudam; nenhum
dos 52 pontos muda de COT. Contra o motor da 4.5.1 (`tests/referencia/
app_4_5_1.py`, `test_v452.py`): arquivo a 2-nov-2026 (77 GAMETs, 42 com COT, 3
horas) igual nos aeródromos e nos avisos, 0 mais permissivas; na grelha de
0,2°, 7 pontos em terra a 8–10 km da costa ficam mais severos em 27 GAMETs. Os testes que
comparam por igualdade com os motores da 4.1/4.2/4.4 dão ao motor antigo a
faixa COT nova (`conftest.cot_452`), porque verificam outras mudanças.

**Margem a partir do semiplano (4.5.1, revisor do PR #33).** Com os
qualificadores do GAMET (`S OF N3800`, `W OF W01000`, `BTN …`) num SIGMET, a
4.5 recortava o semiplano à área do GAMET e só depois somava os 10 NM (e o
MOV): um ponto da área do GAMET a menos de 10 NM do semiplano mas longe da
parte recortada (degrau a N3800, costa a W01000, fronteira) ficava fora do
NO-GO. Agora `extract_polygon(…, base=_caixa_linhas())` lê o semiplano na
caixa das linhas, o MOV desloca-o com os cos dos extremos da área do GAMET
(±1°, como as linhas; MOV > 360 NM → toda a área), fica a parte a menos de
`_QUAL_PERTO_GRAUS` (1°) da área do GAMET e junta-se **sempre** a leitura da
4.5 (área nova ⊇ 4.5). WI e `D OF LINE` já não eram recortados: iguais. No
SIGMET, COT/LAN/MAR continuam a não recortar nada. AIRMET: sem margem; sem
MOV, igual à 4.5 dentro da FIR; com MOV pode crescer. `parse_gamet` igual
(`base` só nos boletins).

**Deslocação de um `WI` com MOV (7.7.1, verificação dos SIGMETs de
31-dez-2026; só geometria).** Até à 7.7 a deslocação em longitude usava um só
cosseno, o da latitude mais a norte da área antes de se mover: num MOV na
diagonal a área ia parar longe demais (rumos para sul) ou perto demais (rumos
para norte) e a margem de 10 NM ficava curta de um lado — 3,9 NM a menos no U02
real 211100/211500 de 21-dez-2026 (`MOV SE 40KT`), 0,4 a 1,65 NM noutros 5; nenhum
dos 52 pontos teve decisão errada no arquivo. Agora `_cos_deslocacao_wi` dá os
cossenos dos dois extremos de latitude por onde a área passa (antes e depois de
se mover), mais o da 7.7, e fica a envolvente. A área nova contém sempre a da
7.7: `area_sigmet` junta também a margem dela (`antigas`), porque os arcos dos
10 NM são segmentos e perdiam-se até ~10 m. Vale para SIGMET e AIRMET (este sem
margem); sem MOV, linhas e qualificadores iguais. Os módulos que comparam por
igualdade com motores fixos anteriores correm com a correcção desligada
(`conftest._correccao_771_desligada`).

**Qualificadores só com graus nos boletins (4.6, PR #33).** SIGMETs reais T02
010850/011250 (`EMBD TS FCST S OF N33`) e T03 011250/011650 (`S OF N34`): os
minutos podem faltar e valem 00' (Anexo 3, a mesma regra da 3.5 para as
coordenadas), mas `N/S OF Nnn`, `E/W OF Wnnn` e `BTN` exigiam 4 algarismos →
toda a área → NO-GO nos 52 pontos durante o 010300/010900, o 010900/011500 e o
011500/012100 (em `arquivo_hist` conta todo boletim que se sobrepõe à
validade). `extract_polygon(…, graus=True)` (só em `_area_boletim`, SIGMET e
AIRMET) aceita `Nnn`/`Wnnn` inteiros (seguidos de algo que não é algarismo nem
letra: `N343`, `N33X`, `W08`, `W0080` continuam ilegíveis). Vale junto com a
4.5.1 e a 4.5.2: o semiplano lido com graus é lido na caixa
(`base=_caixa_linhas()`, margem e MOV a partir dele, `_QUAL_PERTO_GRAUS`) e
unido com `geom45` = `extract_polygon(corpo, graus=True)` recortado à FIR,
que é a leitura da 4.5 da mesma linha com os minutos `00` escritos — a área é
**igual à do mesmo boletim escrito com minutos** (`S OF N38` ≡ `S OF N3800`:
os exemplos do revisor do #33 — 38.0067/-9.9833, `W OF W010` em
37.2567/-9.8333, `E OF W008` em 41.9667/-8.1833, `N OF N42` em LPBG — ficam
NO-GO). `_btn_degenerado(…, graus=True)` reconhece também `BTN N39 AND N39` e
`BTN N39 - N3900` → área ilegível. Num boletim misto (`N OF N3930 AND E OF
W008`) a 4.5.2 ignorava em silêncio o qualificador só com graus; agora
intersecta os dois (nenhum caso no arquivo). **No GAMET não muda**: um
`S OF N38` na Secção I continua toda a FIR + aviso "Área não reconhecida"
(aceitá-lo seria mais permissivo; fica para o Duarte decidir). Contra o motor
da 4.5.2 (`tests/referencia/app_4_5_2.py`, `test_v46.py`): arquivo a
2-nov-2026 (77 GAMETs, 3 horas, `arquivo_hist`) igual fora dos períodos com o
T02/T03; nesses (010300, 010900, 011500) igual à 4.5.2 sem esses boletins —
deixa de ser NO-GO em todo o lado (0 mais severas).
Desde a 3.2 (decisão do Duarte), um SIGMET referido em `SIGMET APPLICABLE`
que se **sabe** terminado — validade acabada ou `CNL SIGMET <id>` na página do
IPMA ou nos boletins arquivados das últimas 24 h (`sigmets_terminados`) —
deixa de contar, com aviso. Se o estado não se souber, conta em toda a área.
A numeração dos SIGMET recomeça todos os dias: só contam os boletins com
esse id que começam no mesmo dia UTC do GAMET e se sobrepõem à sua validade,
com cabeçalho legível, e todos têm de estar
terminados. Um boletim com o mesmo id de **outro dia UTC** nunca serve de
prova e é ignorado se não se sobrepõe ao GAMET ou já terminou (4.8.1, aprovado
pelo Duarte a 12-nov-2026; até à 4.8 bloqueava sempre a prova: no GAMET real 110300/110900 de 11-nov-2026 o T01
de 10-nov no arquivo impedia de dar como terminado o T01 de 11-nov, expirado às
04:45Z → NO-GO em toda a área; `test_v481.py`). Sem nenhum do dia, o id
continua a contar em toda a área. **Excepção (6.0.2, pedido do Duarte a 21-nov-2026):** o
boletim de outro dia que estava **em vigor no início da validade do GAMET**
(`ini ≤ início < fim`) é o que o GAMET refere e serve de prova como um do
próprio dia (expirado/CNL → terminado; activo → conta). GAMET real 210300/210900
de 21-nov: `SIGMET APPLICABLE:U02`, só havia o U02 202355/210355 de 20-nov
(SEV TURB SFC/FL070 no N e centro); até à 6.0.1, na fonte `ipma`, depois das
03:55Z a app forçava NO-GO em toda a área até às 09Z (os 10 pontos do sul GO
fora dos SIGMETs). Vale também para o caso da 3.3 (AMD 180030/180300 a
referir o T02 172045/180045 do dia 17: depois das 00:45 deixa de contar;
`test_v33.test_h_…` actualizado — mudança de regra, decisão do Duarte a
21-nov-2026). Os outros boletins de outro dia ficam como na 4.8.1
(`test_v602.py`). Se se sobrepõe ao GAMET e está activo ou
futuro, continua a bloquear (revisor do #46: um AMD emitido depois das 00Z pode
referir o T01 de ontem ainda em vigor). Um CNL só cancela o boletim concreto (mesmo id **e** validade;
sem validade, o que estava em vigor no início do CNL — `_boletins_cancelados`,
também usado por `active_bulletins`).

Desde a 1.4 a app também lê os SIGMET/AIRMET da página do IPMA (a mesma
que traz o GAMET; `extract_bulletins_from_html`, `active_bulletins`), para
apanhar SIGMETs emitidos depois do GAMET. Só se aplicam ao GAMET carregado
do IPMA nessa sessão. Até à 3.10 os AIRMETs eram só mostrados; desde a 4.0
entram na decisão (ver abaixo).

**AIRMET na decisão (4.0, decisão do Duarte a 26-out-2026).** Caso real de
25-out-2026: o GAMET 251500/252100 só tinha BKN 006 a N de N4100 e W de W00800
(GO em todo o lado) e o IPMA emitiu `AIRMET 1 … BKN CLD OBS N OF N3930 COT
002HFT AGL` (18:10Z) e `AIRMET 2 … SFC VIS 0200-5000M FG/BR OBS N OF N3930 COT
AND LAN` (18:40Z); a 3.10 dava 100% GO e só "AIRMET … não o interpreta". Desde
a 4.0 `ler_airmet()` / `blocos_airmet()` lêem cada AIRMET em vigor com **as
regras normais, não NO-GO automático**: o valor (o corpo sem área, movimento e
tendência — `_AIRMET_NAO_VALOR`) vai para uma Secção I sintética com o campo
do GAMET correspondente (`_AIRMET_CAMPOS`: SFC VIS, BKN/OVC CLD → SIG CLD,
ISOL/OCNL TS/TSGR → SIGWX, ISOL/OCNL/FRQ CB → SIG CLD, TURB, ICE, MTW, MT OBSC,
SFC WIND/WSPD) e é lido por `parse_gamet`. Cada fenómeno vai do seu início ao
do seguinte, por isso dois fenómenos ligados por AND (`SFC VIS 4000M BR AND BKN
CLD 002/010HFT AGL`) são lidos os dois, com a mesma área. TS com precipitação
(`OCNL TSRA`, `ISOL TSGR`) é TS. Palavras que sobram sem significado
(`_resto_ilegivel_airmet`, ex.: `ISOL TCU … XYZ`) → "lido em parte" → MARGINAL
+ aviso; os blocos entram em
`compute_dynamic_regions` com a área do AIRMET e são avaliados pela mesma
`decision()` — **os limiares não mudaram**. LCA no texto → LCA; base sem
AGL/AMSL → AGL; `BKN CLD 120/900M` (metros, Anexo 3) → pés por defeito; TCU
sozinho não conta; MOD TURB/ICE são informativos (nota na região). Área:
`_area_boletim()` (partilhada com `area_sigmet`, que só junta a margem) — WI
polígono/círculo ou qualificadores do GAMET, estendida pelo MOV — **sem** os
10 NM do SIGMET, recortada por COT/LAN/MAR (`D OF LINE` desde a 4.5, como no
SIGMET). MOV ilegível, `LINE` ilegível, área
ilegível ou ausente, ou restos de área não lidos (`OF`/`BTN`/`PART`/`WI` no
valor) → toda a FIR + aviso "Área do AIRMET não reconhecida"; `ENTIRE FIR` →
toda a FIR sem esse aviso. Fenómeno ilegível (nenhum campo reconhecido, ou um
campo reconhecido sem valor legível) → bloco `AIRMET` (tipo novo em
`decision`, o único: MARGINAL) na área + aviso "AIRMET não interpretado". Os
blocos levam `MetBlock.origem` ("AIRMET 2"); `_motivos_por_origem` mantém a
decisão de `decision(todos os eventos)` e separa os motivos por origem
("AIRMET 2 — VIS 200m < 1500m"). Fontes: as dos SIGMETs (`ipma`/
`arquivo_recurso` com `active_bulletins`, que já tira os `CNL AIRMET`;
`arquivo_hist` com `boletins_do_periodo`); colado à mão não há AIRMETs. O aviso
dos AIRMETs lista, para cada um, o que leu, o efeito e a área. A faixa SIGMET
não muda. Os blocos só se acrescentam: nunca mais permissivo do que a 3.10
(`test_v40.py`; `comparar_versoes.py` no arquivo a 26-out-2026: 0 mais
permissivas, 25 mais severas, todas no GAMET 251500). Os níveis (`FL015`) não
restringem a decisão, como no SIGMET.

Campos do modelo OACI (Anexo 3) suportados desde a 1.4: `SFC WSPD`, `MTW`
e, em `SIGWX`, os fenómenos de `_SIGWX_SEVEROS` além da trovoada.

Desde a 2.0 um CB em `SIG CLD` gera um fenómeno próprio (`CB`, com a escala
de `TS_RISK`), mesmo sem TS em `SIGWX`. Até à 1.6 era só o tipo de nuvem, e o
GAMET real 160300/160900 (`ISOL/EMBD TCU/CB` no NE, sem TS) dava GO em
Trás-os-Montes. Não é lido como TS: os motivos dizem "CB …".

**Nuvens baixas na Secção II (3.6, pedido do Duarte a 20-out-2026).** O `CLD`
da Secção II é a nuvem que não cumpre os critérios de SIG CLD e **não entra na
decisão**. Desde a 3.6, `nuvens_baixas_secn2()` lê esse campo com a mesma
máquina do SIG CLD (áreas, janelas, AGL/AMSL; sem referência = AGL) e, se
alguma base ficar < 500 ft AGL (AMSL contra o MEF), `analisar_gamet` junta um
aviso `info` "Nuvens baixas na Secção II" com a base, janela, superfície e os
aeródromos abrangidos. Nunca vai a `compute_dynamic_regions`. Caso real:
GAMET 192100/200300 (`SCT ST 004-008/012HFT` a N de N4000, 00–03Z). Desde a 4.4 (pedido
do Duarte a 31-out-2026) a linha de uma base **AMSL** não diz "aeródromos
abrangidos": diz que a base fica a menos de 500 ft do relevo mais alto (MEF) da
quadrícula desses pontos, "junto às serras, não necessariamente na pista" — o
MEF inclui relevo e obstáculos, não é a elevação do aeródromo (GAMET real
301500: AS/AC 6000 ft AMSL → LPBG/LPSE/LP66). Só muda o texto; as bases AGL
ficam iguais. Os testes contra a 4.1/4.2 repõem a redacção antiga antes de
comparar avisos (`conftest.avisos_redaccao_43`).

**Campo não interpretado (3.9, pedido do Duarte a 21-out-2026).**
`campos_nao_interpretados()` devolve as subentradas da Secção I com conteúdo
(não NIL) que não geraram nenhum fenómeno, e `analisar_gamet` junta um aviso
`aviso` "Campo não interpretado" (o texto NÃO entra na decisão; não muda
decisões). A verificação é **por subentrada**, dentro de `parse_gamet`
(parâmetro `sem_fenomeno`): uma subentrada é a linha que abre o campo ou traz
qualificador geográfico, mais as linhas sem qualificador que se lhe seguem —
uma subentrada ilegível num campo com outra legível também avisa. Não conta a
que tem área lida fora da FIR/superfície (descartada de propósito), nem só
janela/NIL/pontuação. O `scripts/analisar.py` ("Campo sem fenómeno gerado") usa
a mesma função; até à 3.8 verificava por campo, com lógica própria. Dentro de
uma só subentrada basta um fenómeno lido para não avisar (ex.: duas bases na
mesma linha, uma ilegível). Caso real: GAMET 201500/202100 até à 3.6
(`008/010HTF`). 0 avisos no arquivo a 21-out-2026 (28 GAMETs). Em `MT OBSC` e
`VA`, até à 3.9 só a linha que abre o campo gerava bloco e a 2.ª subentrada
(`MT OBSC: N OF N4100 LAN S OF N3800 LAN`) só avisava; desde a 3.10 gera bloco
(ver abaixo) e deixa de avisar.

**Campo desconhecido (6.1, relatório W45 g.2; pedido do Duarte a 20-nov-2026).**
`campos_desconhecidos()` devolve os `NOME: conteúdo` da Secção I (de `SECN I`
até `SIGMET APPLICABLE` ou `SECN II`) cujo nome — até duas palavras antes de
`:` — não acaba num nome que a máquina de estados conhece
(`_CAMPO_CONHECIDO_FIM_RE`, os de `_CAMPO_INI_RE`), e `analisar_gamet` junta um
aviso `aviso` "Campo desconhecido" (etiqueta "verificar"). Esse texto não
abre campo: fica colado ao campo anterior como continuação (pode recortá-lo)
ou, logo depois de `SECN I`, é ignorado — sem "Campo não interpretado",
porque não chega a ser campo. Foi assim com `SFC WIND:` até à 4.7.5. Só
aviso: leitura e decisões iguais. Também no `scripts/analisar.py` ("Campo
desconhecido → …"). 0 avisos no arquivo a 20-nov-2026. O nome mostrado é a
palavra antes de `:` (com `SFC`/`SIG`/`MT` antes, se houver). **Só cobre
`NOME:`** (revisão do agente `parser`): um nome desconhecido **sem dois-pontos**
(`SIG WX OCNL TS` numa linha) continua em silêncio e o seu texto pode perder-se
(optimista, pré-existente; 0 casos no arquivo — o IPMA escreve sempre `:`); nomes
de uma letra ou com algarismos (`WIND/T:`, `VIS2:`) também não avisam. Testes em
`test_v61.py`.

**Possível gralha no boletim do IPMA (7.7, pedido do Duarte a 27-dez-2026; só
aviso).** GAMET real 270300/270900 (`TURB:S OF N4100T`, lido como N4100 sem
nada no briefing). `palavras_desconhecidas()` devolve as palavras da Secção I
fora do vocabulário (`_VOCAB_SECN1`, `_PADROES_SECN1_RE`, janelas até 24,
coordenadas N35–N43/W005–W017 com minutos < 60) e `avisos_gralhas()` junta **um
só** aviso `aviso`, sempre aberto (`aviso_visivel`), com as 5 primeiras. Um número
sem unidade (`0800-5000`, `5000`) também conta; `HTF` e `SFC/XXX` são conhecidos;
as palavras que já têm aviso próprio (coordenadas com algarismos a mais ou
minutos impossíveis, nome de "Campo desconhecido") ficam de fora. **A leitura e as
decisões não mudam**: em `MOD/SPV` a app continua a ler só MOD (GO), com o aviso.
Uma gralha com ar de texto certo (`N3805` por `N3800`) não é apanhada. Formas raras
que a app lê mas que ainda avisam (sem casos no arquivo; revisor do PR #95): topo com
`ABV` ou espaços (`002/ABV 030HFT`, `002 / 030HFT`), `BTN N4050-N3840` colado, `RASN`,
`-RA`. O vocabulário
passou do `scripts/analisar.py` para o motor (o script usa-o): **uma palavra nova
que a app passe a ler tem de entrar nele**. Arquivo a 27-dez-2026: 16 de 283
GAMETs. Correcção automática por regras ou IA: estudada com gralhas simuladas no
mesmo dia e posta de parte pelo Duarte (não mudava nenhuma decisão real). Os
testes contra motores anteriores tiram o aviso (`conftest.avisos_sem_gralha_77`).
Testes em `test_v77.py`.

**Precipitação no briefing (7.2, pedido do Duarte a 29-nov-2026; só
apresentação).** O GAMET escreve a precipitação no SFC VIS (`LCA 0800-5000M
DZ/RA/BR/FG`); até à 7.1 só o número contava e o texto ficava de fora (94 dos
181 GAMETs do arquivo têm `RA`, `DZ` ou `GS` na Secção I). `precip_da_linha`
guarda os códigos de cada linha de SFC VIS em `MetBlock.precip` (fora do repr e
da igualdade; também nos blocos do AIRMET sintético) e `info_precip(região,
blocos)` junta os dos blocos de VIS que tocam a região (≥ 2% dela; "parcial"
abaixo de 95%; "(local)" se todos LCA). Aparece no quadro (linha
"Precipitação", logo a seguir à visibilidade, a cinzento), no painel da zona e
no PDF: "Precipitação: chuva, chuvisco (local) — informativo, não entra na
decisão". Decisões do Duarte: **chuva forte ou aguaceiros de chuva** (`+RA`,
`SHRA`, `+SHRA`) juntam "pistas de terra podem estar encharcadas — confirmar o
estado da pista" (muitas pistas de UL são de terra batida); `RA`/`DZ` só como
informação; `GS` também aparece. **Não entra na decisão**: o que decide
continua a ser o valor da visibilidade, e `FZRA`/`FZDZ`/`TSRA` nos seus campos
(`comparar_versoes.py` 7.1 → 7.2 no arquivo a 29-nov-2026, 181 GAMETs, com e
sem `--indice`: 0/0). A NiceGUI fica como estava. Testes em `test_v72.py`
(arquivo: decisões e motivos iguais sem a precipitação, e toda a precipitação
escrita na Secção I chega a um bloco).
**Intervalo da base** (também 7.2, pedido do Duarte a 29-nov-2026): o quadro,
o painel e o PDF mostram o intervalo de bases escrito — "200–800 ft AGL" para
`BKN 002-008/010HFT AGL` — e **a decisão continua a usar a base mais baixa**
(`min()`, como sempre). `MetBlock.base_max` (fora do repr e da igualdade) guarda
o fim do intervalo (sem intervalo, a própria base; `SFC` → 0; colado ou com
espaços); `info_base` devolve `base`/`ate` (o maior fim dos blocos que dão a base
da região; nas AMSL convertido pelo MEF das mesmas quadrículas) e `amsl_ate`
("5000–7000 ft AMSL no GAMET, junto ao relevo"). Uma base que **não decide**
(≥ 1000 ft AGL, sem motivo BASE) aparece a cinzento no quadro e no painel/PDF
("Base das nuvens 1000–1500 ft AGL — informativo, não entra na decisão",
`base_informativa`). Só a camada mais baixa: as outras ficam no texto e na
Secção II (opinião dada ao Duarte, que a deixou ao critério de Claude: no
telemóvel o quadro ficava carregado). `test_v51.test_base_local_gamet_real_180900`
passa a esperar "200–400 ft AGL (local)" (o GAMET diz `002-004`).
**Legenda (7.2.1, pedido do Duarte a 29-nov-2026; só texto).** O separador
"Legenda" (também usado pela NiceGUI, que o lê do `app.py` por expressão
regular) passa a explicar a precipitação e a nota das pistas, o intervalo da
base, a base sem referência e as bases AMSL contra o MEF, a regra do CB (ISOL
→ MARGINAL; EMBD/OCNL/FRQ/sem qualificador → NO-GO; TCU sozinho não conta; CB
colado a outra nuvem em toda a FIR), os níveis dos SIGMET (acima do FL195 só
informativo; FL100–FL195 → GO COND.), o AIRMET sem GO COND., `SFC WIND`, o pior
caso do período e o resto do período, o `MT ABV`, a nota da Secção II, as cores
do quadro, as etiquetas dos avisos e mais abreviaturas. Até à 7.2 dizia "MT
OBSC, VA, SIGMET em vigor → NO-GO", sem a regra dos níveis da 6.0/7.0, e não
tinha a regra do CB.
**Notas de alcance (7.2.2, pedido do Duarte a 29-nov-2026; só texto).** Captura
de "Alcance: BASE: apenas 09–12Z — já terminou" / "apenas sobre a costa e
terra": "isso quer dizer exactamente o quê?". `annotate_window_notes` passa a
dizer "já terminou às 12Z" e, até passar a margem do resto do período
(`_RESTO_MARGEM`), "; o «Resto do período» só a deixa de contar a partir das
13Z" — nunca diz que já não conta (um bloco de janela ambígua conta sempre);
"activo agora" e "ainda não começou" ficam. Quando alguma janela da zona já
terminou, o painel e o PDF juntam uma vez `nota_pior_caso`: "A cor da zona é o
pior caso de todo o período do GAMET: o que já terminou continua a contar nela.
Para o que falta, vê o «Resto do período», quando aparece." `_alcance_legivel`
escreve a superfície por extenso (`_ALCANCE_SUP`: "apenas sobre terra e a faixa
costeira (não sobre o mar)", "… (não no interior)", "apenas na faixa costeira
(cerca de 10 km para cada lado da costa)"), só na apresentação — as notas das
regiões (`region["notas"]`) ficam iguais, por causa das comparações com motores
anteriores. `test_v474.test_annotate_window_notes_com_prefixo` passa a esperar
"já terminou às 11Z". Testes em `test_v722.py`.
**Alcance em tabela (7.3, pedido do Duarte a 30-nov-2026; só apresentação).**
"Continuo a não gostar como a informação aparece … é melhor uma tabela com as
horas … algo claro, sem confusão" (captura com seis linhas "Alcance: BASE/VIS:
apenas 21–24Z / 00–03Z / sobre terra"). No painel da zona e no PDF, as notas
passam por `tabela_alcance(região, notas, blocos)`: uma linha por janela
horária, **por ordem cronológica** (21–24Z antes de 00–03Z), com "Horas · O que
está previsto · já passou / agora / ainda não começou" — os valores vêm dos
blocos com essa janela que tocam a região (≥ 2%; VIS em m, base em ft, AMSL
assinalada, "(local)" se LCA, "(parte da zona)" das notas com esse prefixo) —
e o "onde" numa linha por superfície com os fenómenos juntos ("Base e
visibilidade: só sobre terra (não sobre o mar)"); a frase do pior caso só
quando há tabela. `html_alcance` desenha-a (classes `gv-horas`, `gv-agora`,
`gv-passou`, `gv-onde`). A frase "o «Resto do período» só a deixa de contar a
partir das …" (7.2.2) continua em `annotate_window_notes`, mas a tabela mostra
só "já passou". Decisões, motivos e `region["notas"]` iguais
(`comparar_versoes.py` 7.2.2 → 7.3, 181 GAMETs, com e sem `--indice`: 0/0). A
NiceGUI fica como estava. `test_v722.test_painel_da_zona` passa a verificar a
tabela. Testes em `test_v73.py` (no arquivo, nenhuma nota se perde). Desde a 7.6.1 a tabela (que só o
PDF desenha) usa **o critério do resto do período**: `_ja_nao_conta(b, ini, fim,
agora)`, sobre `_janela_util`, é a função única de `resto_do_periodo` e de
`_ainda_conta`. Com o GAMET em vigor, uma janela terminada diz "ainda conta"
enquanto o resto a conta na zona — margem de 1 h (09/12 até às 13:00 exactas),
janela fora da validade (`03/05` num 09–15Z), janela ambígua, cópia de um texto
não lido (`r["blocos_nao_lidos"]`, 7.5) — e "já passou" só depois; se só parte dos
fenómenos da janela ainda conta, são duas linhas. `generate_pdf(…, blocos,
nao_lidos, periodo=(ini, fim, agora))` nas duas interfaces (a NiceGUI passou a dar
também `r["blocos"]`: o PDF dela mostra os valores nessa tabela, a origem da base
e a precipitação, como o do Streamlit). Fora da validade, ou sem `periodo`, como
na 7.6. Só texto.

**Precipitação em destaque (7.6.2, pedido do Duarte a 22-dez-2026; só
apresentação).** No painel da zona a precipitação deixa de ser uma linha cinzenta
(`gv-zinfo`) e passa a um cartão próprio (`html_precip`, classes `gv-zprec*`):
"🌧️ PRECIPITAÇÃO", o que cai em destaque ("Chuvisco, chuva (local)"), a nota das
pistas de terra em amarelo claro (só `+RA`/`SHRA`) e, em pequeno, "Só em parte da
zona · Informativo, não entra na decisão." Sem filete de cor, para não se
confundir com um nível. Quadro, PDF e NiceGUI iguais; decisões iguais. Testes em
`test_v762.py`; `test_v72` passa a esperar o cartão.

**Aviso do GAMET de recurso (7.6.3, pedido do Duarte a 22-dez-2026; só
texto).** Às 17:25Z o site do IPMA não respondia (ConnectTimeout desde as 16:27Z)
e a app mostrava o 15–21Z do arquivo com "O IPMA ainda não publicou o novo
GAMET", que só faz sentido quando o seguinte está para sair. Essa frase fica só
até `_RECURSO_PERTO_DO_FIM` (2 h) antes do fim do GAMET mostrado; antes disso, "Não
foi possível obter o GAMET do IPMA (o site não respondeu ou a página veio sem
GAMET) … último GAMET arquivado, ainda em vigor". Decisões iguais. Testes em
`test_v763.py`; `test_v16.test_app_recurso_ponta_a_ponta` espera a frase certa
para a hora a que corre.

**SIGMET não verificado no recurso ao arquivo (7.6.4, decisão do Duarte a
25-dez-2026; só apresentação).** Com o IPMA inacessível (o GitHub esteve sem
ligação de 22 a 25-dez), a app usava o GAMET do arquivo e dizia "SIGMET NIL" e "✅
Sem SIGMET/AIRMET … verificado às HH:MMZ" sem ter visto a página; se a recolha
estivesse parada, um SIGMET novo faltava em silêncio. Agora, em
`arquivo_recurso`, `verificado` exige `boletins_at` (hora a que a página trouxe
boletins; None = não vista, nas duas interfaces). Sem ela: faixa "N/VERIF."
(e, só na 7.6.4, um aviso sempre aberto; retirado na 7.6.5). Os boletins do arquivo contam na decisão como
antes, e com SIGMET em vigor a faixa fica igual. Uma página que
responda sem GAMET nem boletins não se distingue de uma página errada: conta como
não vista. Testes em `test_v764.py`.

**Abrir com o arquivo (7.6.5, pedido do Duarte a 25-dez-2026; provisório).** Com
o IPMA sem responder, a app esperava 10 s por cada um dos 7 endereços antes de
usar o arquivo. Agora, ao abrir, as duas interfaces carregam logo o último GAMET
em vigor do arquivo (`_ARQUIVO_PRIMEIRO`; False volta ao IPMA primeiro); só vão ao
IPMA se o arquivo não tiver nenhum, ou com o botão "Recarregar do IPMA".
**Sem alertas** (pedido do Duarte no mesmo dia): com `ipma_consultado=False` não há
o aviso do GAMET de recurso, e o aviso "SIGMET/AIRMET não verificados no IPMA" da
7.6.4 saiu de vez — os SIGMET/AIRMET recolhidos aparecem e contam na decisão; um
emitido depois da última recolha só aparece na recolha seguinte. A faixa continua a
dizer "N/VERIF.", nunca "NIL", sem a página vista. O aviso do GAMET de recurso só
aparece se se carregou em "Recarregar do IPMA" (ou o arquivo não servia) e o IPMA
falhou. O GAMET seguinte só aparece quando entra em vigor. `fetch_gamet_ipma(desistir_cedo=True)`: um
`ConnectTimeout` acaba a tentativa (10 s em vez de 70); a recolha continua a tentar
todos. Decisões iguais. Testes em `test_v765.py`.

**Sinal de vida da recolha (7.8, pedido do Duarte a 1-jan-2027; g.2 do W52; só
apresentação).** Cada volta em que a página certa do IPMA responde grava
`recolha/<origem>.json` no ramo `dados` (`gravar_sinal` em
`scripts/recolher_gamet.py`; origem `casa` ou `github`, um ficheiro por máquina
para nunca haver conflito): `em` (a hora), `boletins_em` (a última vez que a página
trazia boletins LPPC e ficaram **todos** guardados em formato conhecido) e
`ultimo_boletim` (o SIGMET/AIRMET mais recente do índice nessa altura). A app lê-os
(`fetch_sinais_recolha`, `estado_recolha`) só com o GAMET do arquivo e sem ter visto
a página (`analisar_gamet(…, recolha=)`): `boletins_em` até `_RECOLHA_MAX` (45 min) →
"SIGMET NIL" e uma só linha, "Sem SIGMET/AIRMET em vigor · IPMA lido há 2 min
(22:00Z)" (7.8.2; com SIGMET ou sem boletins, só "IPMA lido há …") (nunca, se um sinal tiver `falta`: a
página trazia um boletim que não ficou guardado); `em` há mais de 45 min → aviso
sempre aberto "**Recolha do IPMA parada há …**" e "N/VERIF."; viva mas com a página
ainda sem boletins (~45 min antes de cada emissão) → "N/VERIF.", sem alerta; sem
sinal nenhum → igual à 7.7.1. Um sinal que refira um boletim que não está no índice
lido não dá "NIL". Decisões iguais. O programa de casa é `scripts/recolha_casa.sh`
(instalação em `docs/recolha-em-casa.md`). Testes em `test_v78.py`.

**Zonas por decisão no mapa (7.9, pedido do Duarte a 2-jan-2027: "para um país
como Portugal, são muitas zonas"; só apresentação).** GAMET real 020900/021500 de
2-jan-2027 com o SIGMET I01: 7 zonas, 6 delas NO-GO. `zonas_mapa(r)` junta numa só
mancha as zonas que se tocam (≥ `_ZONA_TOQUE_GRAUS`) e têm a mesma decisão **em
todos os troços do período** (`linha_da_regiao`), divididas a tracejado em partes
1A, 1B… com painel, botão e coluna do quadro próprios; uma zona sozinha continua
"2". Uma faixa **só de mar e sem aeródromos** perde o número e é repartida pelas
partes ao lado, só se cada motivo e cada bloco que lá conta também contar na parte
que a recebe (um CB só no mar fica com letra própria); o painel diz o que lá não
está previsto (`nota_faixa_mar`). As regiões do motor, as decisões, os motivos,
"O meu aeródromo" e `zonas_ordem` não mudam. `zona_sel` continua a ser a posição
(1…n); o tooltip leva o rótulo ("Zona 1B: …"). Mapa, quadro e PDF do Streamlit;
sem `zonas` (NiceGUI, testes) ficam como até à 7.8.2. Testes em `test_v79.py`.

**TURB/ICE/MTW sem intensidade (7.8, decisão do Duarte a 1-jan-2027; g.3 do W52;
mudança de regra).** GAMET real 211500/212100 de 21-dez-2026: `TURB:18/21 N OF N4000
LAN AND COT LCA SFC/FL100`. Até à 7.7.1 não gerava fenómeno (GO, com "Campo não
interpretado"). Agora uma linha só com nível (`_camada_sem_intensidade`: além dele,
só área, superfície, LCA, janela, movimento e tendência), numa subentrada ainda sem
valor, conta como **SEV** na área e na janela dela, com "(intensidade não escrita)"
no motivo e o aviso "**Intensidade não escrita**" em vez do outro. Nunca dá GO COND.
Cada parte com superfície própria conta por si (`MAR SFC/FL050 LAN SFC/FL100`).
Ficam como na 7.7.1: linha sem nível, com uma palavra que a app não conhece (`XYZ`,
`M0D`: aviso de sempre), e os AIRMET (MARGINAL + aviso). Como passou a ser lida, a
janela dela conta no «Resto do período» como a de outro fenómeno (a regra da 7.5
deixa de se aplicar a esse texto). Testes em `test_v78_intensidade.py`.

**Painel da zona (7.4, pedido do Duarte a 3/5-dez-2026; só apresentação).**
Captura da Zona 3 às 12:37 (GAMET real 020900/021500): um NO-GO grande de uma
janela 09–11Z que já tinha passado, o GO de agora numa linha pequena e a mesma
informação três vezes (lista, tabela de horas, frase do pior caso) — "quero algo
claro e simples"; das duas maquetas, o Duarte escolheu a **B (linha do tempo)**
a 5-dez. `html_zona(…, tempo)` mostra: "Zona n · % da FIR · n aeródromos";
em grande, **"AGORA ATÉ ÀS 15Z"** com a decisão do resto do período quando é
menos severa (senão a da zona; fora da validade "PIOR DO PERÍODO"); a **linha
do tempo** (`html_linha_tempo`) — uma barra do início ao fim da validade com a
decisão de cada troço, o que já passou esbatido e um traço na hora actual —,
com a nota "Cada janela conta até 1 h depois de acabar" e, quando a decisão de
agora é mais branda, "No mapa a zona fica com o pior do período (NO-GO)"; depois
**"O que conta agora"** e **"Já passou (09–11Z)"**, uma linha por fenómeno
(`_linha_motivo`: nome · local · parte da zona · horas, valor em destaque,
limite, etiqueta do nível); a precipitação e a base informativa (`gv-zinfo`), o
"onde" e os aeródromos (a abrir). Os troços: `linha_do_tempo` corta o período
no início e no fim (+ `_RESTO_MARGEM`) de cada janela útil e passa por
`compute_dynamic_regions` os blocos em vigor em cada troço — o mesmo critério de
`resto_do_periodo`: sem janela, `janela_ambigua`, janela fora da validade,
SIGMET e AIRMET contam sempre; `linha_da_regiao(r, i)` dá a pior das regiões do
troço que tocam a zona, **nunca acima da decisão da zona**, junta troços iguais
e guarda o cálculo em `r["_linha_tempo"]` (uma vez por análise; o `st.fragment`
reutiliza-o). `analisar_gamet` passa a devolver `n_blocos_gamet`. Os motivos
agrupam-se por janelas (`grupos_zona`); um motivo só é dado como de certas horas
se **todos** os blocos desse fenómeno que tocam a zona têm janela e nenhum é
ambíguo (`_janelas_do_motivo`), senão "todo o período". Um fenómeno com janelas
passadas e actuais fica em "O que conta agora" com o pior valor (conservador).
Saem do painel a tabela de horas, a frase do pior caso e a linha `html_resto`
(continuam no PDF / veredicto / aeródromo). **Só o painel** (escolha do
Duarte): mapa, veredicto, quadro, PDF e NiceGUI iguais. `comparar_versoes.py`
7.3 → 7.4 (arquivo a 5-dez, com e sem `--indice`): 0/0. Os testes do painel
antigo (`test_v42`, `test_v51`, `test_v70`, `test_v72`, `test_v722`, `test_v73`)
passam a esperar o painel novo. Testes em `test_v74.py` (no arquivo: cada
motivo uma vez, grupos conservadores, o pior troço = a decisão da zona, troços
de agora em diante nunca acima do resto do período, destaque = resto).

**Filete em vez de etiqueta (7.4.1, pedido do Duarte a 5-dez-2026; só
apresentação).** As linhas de fenómeno do painel deixam de ter a etiqueta
NO-GO/MARGINAL à direita ("desnecessário"); o nível passa a um filete de cor à
esquerda (`_DEC_BARRA`, `title` com o nível), para se continuar a ver qual
fenómeno pesa mais (opção 2, escolhida pelo Duarte). Testes:
`test_v74.test_741_linhas_com_filete_sem_etiqueta`; os testes do painel que
liam a etiqueta no texto (`test_v51`, `test_v72`, `test_v722`) deixam de a ler.
**Zonas que mudam marcadas no mapa** (também 7.4.1, pedido do Duarte a
5-dez-2026: "o piloto vai ser distraído por um fenómeno que pode já não estar
activo"; das duas opções, a 2 — "por agora"; pintar a zona com a cor de agora,
mudando também o veredicto, fica para depois). `zonas_que_mudam(r)` dá as zonas
cuja linha do tempo tem mais de uma decisão (nos dois sentidos: NO-GO → GO e
GO → NO-GO). No mapa (`mapa_zonas(…, mudam)`, `camada_zona(…, mudam)`) ficam
com o contorno branco tracejado e um ⏱ ao lado do número; o tooltip junta
"agora até às 15Z: GO — vê o painel da zona" (só se a decisão de agora for
mais branda) ou "muda ao longo do período — vê o painel da zona"
(`zona_do_clique` continua a ler "Zona n:"); a legenda (`html_legenda_mapa(True)`)
explica "⏱ muda durante o período: a cor é o pior; toca na zona". **A cor
continua a ser o pior do período.** Testes: `test_v74.test_741_*`.

**GAMET que ainda não entrou em vigor (7.4.2, pedido do Duarte a 12-dez-2026;
só texto).** Às 08:52 a página do IPMA já tem o GAMET das 09–15Z — o IPMA emite
cada GAMET cerca de 1 h antes do início (AIP GEN 3.5: 02:00, 08:00, 14:00 e
20:00 para 03, 09, 15 e 21Z) — e a app mostrava o aviso "FORA DO PERÍODO DE
VALIDADE". Até `_ANTES_DO_INICIO` (2 h) antes do início, `analisar_gamet` junta
uma nota `info` "Ainda não está em vigor — entra às 0900Z (daqui a 8 min).
Válido: … O IPMA emite cada GAMET cerca de 1 h antes do início; até lá vale o
GAMET anterior." (sempre aberta: `aviso_visivel`), e a faixa diz "ENTRA EM VIGOR ·
ÀS 09Z" (`faixa_exp` = "ENTRA ÀS 09Z"; `html_faixa` troca o título da coluna).
Mais cedo, ou depois de expirar, fica o aviso de sempre. Decisões iguais (o
painel mostra "PIOR DO PERÍODO", como antes). Os testes que comparam avisos com
motores fixos anteriores repõem o aviso antigo (`conftest.avisos_redaccao_742`,
chamado por `avisos_redaccao_60`). Testes em `test_v742.py`.

**Resto do período (4.2, pedido do Duarte a 28-out-2026).** A janela `HH/HH`
continua a **não** mudar a decisão principal: veredicto, cores e regiões são o
pior caso de todo o período (iguais à 4.1). `resto_do_periodo()` calcula uma
segunda decisão, só informativa, de agora até ao fim da validade: as mesmas
`compute_dynamic_regions`/`decision()` sem os blocos do GAMET cuja janela já
terminou há mais de **1 h** (`_RESTO_MARGEM`, decisão do Duarte a 28-out-2026:
`09/11` só deixa de contar às 12:00, para nevoeiro que levante tarde). Contam sempre: os sem janela, os
activos, os que ainda não começaram, SIGMET/AIRMET, e os de uma linha com
**outra janela** (`MetBlock.janela_ambigua`: até à 4.2, em `09/11 0800M FG 13/15
2000M BR` o parser dava 09–11Z aos dois valores; ignorar o 2000M seria
optimista). Desde a 4.3 essa linha é partida (ver "Janela a meio da linha") e
`janela_ambigua` fica False; o campo continua a proteger o que ainda é ambíguo
(janela no fim da linha, duas janelas seguidas, número que não é janela, linha
com uma parte sem fenómeno, blocos da 4.2 repostos pela garantia). Desde a 4.3
uma janela que **não cai dentro da validade** (`21/24` num GAMET 0900/1500;
`janela_intervalo`) nunca é ignorada — até à 4.2 o dia mais próximo podia
ser a véspera e o bloco saía do resto.
`analisar_gamet` devolve `r["resto"]` (None fora da validade ou se nenhuma
janela terminou; senão `janela`, `decisao`, `regioes`, `por_regiao`,
`ignorados`); `resto_par()` dá (janela, decisão) global, por região (a pior das
regiões do resto que a tocam) ou por ponto. `html_resto` mostra "Resto do
período (12–15Z): GO · pior do período: MARGINAL" no veredicto, nos cartões e
no aeródromo, **só se for menos severa** do que a principal (Streamlit e
NiceGUI — `nicegui_app/main.py`: `html_veredicto`/`html_cartoes`/
`html_aerodromo`). Caso real: GAMET 280900/281500 às 12:30Z.

**Texto não lido e resto do período (7.5, pedido do Duarte a 14-dez-2026;
recomendação g.3 do relatório semanal W50; mudança de regra, só mais severa no
resto).** Na área de um texto que a app não leu (aviso "Campo não
interpretado") — ou em toda a FIR, se a área também não se ler — o «Resto do
período» e a linha do tempo do painel da zona (7.4) **não ficam mais brandos do
que o pior caso**. A decisão principal, o mapa, o veredicto e as regiões não
mudam; fora dessa área nada muda. Caso real: GAMET 120900/121500 de 12-dez (na
7.4.2 o `LCA BKN001-BKN003/008HFT AGL` a N de N4030 e E de W00800 não era lido;
às 13:30Z o resto dava MARGINAL em LPBG/LPVR/LPCH… em vez de NO-GO, porque a
base de 300 ft LAN/COT das 09–12Z deixava de contar). Outros: 020900 de 2-dez
(o IPMA copiou a linha da VIS para o SIG CLD: LPBG, LPCH, LPMI e LPMU passam de
"Resto: MARGINAL" a NO-GO às 12:37) e 060900 de 6-dez (janela `9/11`, que fica
como está por decisão do Duarte: nenhum bloco tem janela, nada muda).
`parse_gamet(…, nao_lidos=[])` devolve, para cada texto de `sem_fenomeno` (mesma
ordem), a **área A**: a da subentrada lida no texto (com a união da garantia
`_area_42`) ∩ a superfície escrita; sem área própria legível (linha que abre o
campo sem qualificador, área ilegível da regra da 3.4, parte cortada por janela
só com valores, parte `MT ABV` sem valor) **toda a FIR** ∩ a superfície escrita
— na dúvida, maior. `blocos_nao_lidos(blocos, nao_lidos, ini, fim)` faz, para
cada bloco do GAMET com janela útil (`_janela_util`: com janela, não
`janela_ambigua`, dentro da validade — os que o resto e a linha do tempo podiam
ignorar) que toca a união das áreas (área > `_NAO_LIDO_TOL` = 1e-7), uma
**cópia** recortada a A com `janela_ambigua=True` e `MetBlock.nao_lido` (fora do
repr e da igualdade). As cópias ficam em `r["blocos_nao_lidos"]` (as áreas em
`r["areas_nao_lidas"]`) e **nunca entram em `compute_dynamic_regions` da decisão
principal** (`r["blocos"]` igual à 7.4.3): `resto_do_periodo` e `linha_da_regiao`
recebem-nas como blocos que contam sempre. Dentro de A o resto fica igual ao
pior caso (todos os blocos com janela que lá tocam contam). Painel da zona:
`html_zona(…, nao_lidos)` / `grupos_zona(…, nao_lidos)` / `_janelas_do_motivo`
vêem as cópias (janela ambígua), por isso um motivo com cópia na zona vai para
"Todo o período", nunca para "Já passou" (o Streamlit passa
`r["blocos_nao_lidos"]`). O aviso "Campo não interpretado" ganha a frase
`_FRASE_NAO_LIDO_75` ("Na área deste texto, o «Resto do período» e a linha do
tempo da zona ficam iguais ao pior caso do período."). `scripts/analisar.py` não
muda (lê `campos_nao_interpretados`, igual). NiceGUI: o resto vem do motor (muda
como no Streamlit); o painel dela não tem linha do tempo. Contra a 7.4.3
(`tests/referencia/app_7_4_3.py`, cópia fixa do `app.py` do main 7cce579; não
editar; `test_v75.py`): decisão principal, regiões, blocos e avisos (sem a
frase, `conftest.avisos_redaccao_75`, chamado por `avisos_redaccao_742`)
idênticos; resto (global, por região, 52 pontos e grelha) e linha do tempo nunca
menos severos e só mais severos com testemunha geométrica (o ponto em A, a
região a tocar A); no interior de A o resto = a decisão principal. No arquivo
congelado só o 230900 de 23-nov (`SFC WIND:09/11 … LCA 0200-5000M FG/BR`, a VIS
no campo do vento) tem cópias — conjunto fixo em `test_v75.COM_COPIAS`.
`test_v74` passa a esperar a zona do NE do 020900 NO-GO todo o período (sem "Já
passou" e sem ⏱), e o helper do painel e o teste do arquivo passam as cópias.
Os módulos que comparam com motores fixos anteriores (`_MODULOS_SEM_70`) correm
com a regra **desligada** (`conftest._regra_75_desligada`: sem cópias = a
7.4.3); `test_v48`/`test_v49` comparam os avisos com `avisos_redaccao_742`
(também tira a nota "Ainda não está em vigor", que fazia esses testes falharem
quando corriam até 2 h antes do início de um GAMET do arquivo).

## Princípios que orientam o código

**O erro optimista é inaceitável.** Reportar pior do que a realidade é
chato; reportar melhor é perigoso. Na dúvida entre duas leituras, escolhe
a conservadora. É por isso que valores de visibilidade e base usam sempre
`min()`.

**Falhar em voz alta.** Um GAMET que não é interpretado não pode resultar
em "GO" silencioso — `looks_unparseable()` existe para distinguir "está
calmo" de "não percebi o texto". Um fetch que falha mostra diagnóstico, não
uma caixa vazia.

**Determinismo.** O parser é regex e máquina de estados, sem LLM. Um erro
é localizável e corrigível; um LLM erraria de forma silenciosa e não
reproduzível, o que num contexto go/no-go é bastante pior. A app também
funciona sem rede, com o GAMET colado à mão.

**Testar comportamento.** Verificar que uma string existe no ficheiro não
prova nada. Todos os bugs reais deste projecto apareceram ao executar
lógica com dados concretos.

## Testes

```bash
python3 -m pytest
```

3651 testes (contados com `python3 -m pytest --collect-only -q`, com a NiceGUI instalada: 2078 até à 4.6 + 18 do `test_v461.py` + 18 do `test_v47.py` + 7 do `test_v471.py` + 25 do `test_v472.py` + 12 do `test_v473.py` + 13 do `test_v474.py` + 37 do `test_v475.py` + 41 do `test_v476.py` + 65 do `test_v48.py` + 10 do `test_v481.py` + 50 do `test_v49.py` + 8 dos conjuntos fixos de 15/16-nov (#50) + 78 do `test_v51.py` + 135 do `test_v60.py` + 50 do `test_comparar_piloto.py` (31 até 14-dez-2026) + 7 do `test_v602.py` + 26 do `test_v61.py` + 94 do `test_v70.py` − 2 do `test_v60.py` + 3 dos conjuntos fixos de 24-nov: `test_v39`, `test_v43`, `test_v475` + 1 do conjunto fixo de 25-nov, `test_v43.SECN2_JANELA_43` + 80 do `test_v71.py` + 55 do `test_v72.py` + 20 do `test_v722.py` + 13 do `test_v73.py` (até à 7.5 dizia-se aqui 33: o total certo da 7.5 era 3077) + 1 do conjunto fixo de 30-nov, `test_v43.REGIOES_JANELA_24` + 9 do `test_arquivo_congelado.py` + 28 do `test_v74.py` + 11 do `test_v742.py` + 52 do `test_v743.py` + 34 do `test_v75.py` + 81 do `test_v751.py` (82 até à 7.6) + 146 do `test_v76.py` (148 na 7.6) + 80 do `test_v761.py` + 32 do `test_regras_piloto.py` + 46 do `test_v77.py` + 29 do `test_v771.py` + 50 do `test_v78.py` + 61 do `test_v78_intensidade.py` + 1 do `test_regras_piloto.py` na 7.8 + 1 do `test_v781.py`). Sem a NiceGUI não correm os testes que a usam: 5 do `test_nicegui.py`, 18 do `test_v461.py` (módulos inteiros) e alguns no `test_v39`, `test_v40`, `test_v42`, `test_v47`, `test_v764`, `test_v765` e `test_v78`. Devem passar a 100%.

- `tests/test_parser.py` — VIS, base, TS, TURB/ICE, MT OBSC, VA
- `tests/test_geometry.py` — geometria, SIGMET, **invariantes**
- `tests/test_data.py` — validade temporal, vento, IPMA, robustez
- `tests/test_v1.py` — regressões da 1.0, oráculo, fronteira, relevo,
  janela horária e **a app completa** (via `streamlit.testing`)
- `tests/test_v14.py` — campos OACI novos e SIGMETs do IPMA
- `tests/test_v15.py` — qualificadores geográficos ligados por AND
- `tests/test_v16.py` — índice do arquivo, recurso ao arquivo e SIGMETs
  históricos (inclui a app completa com a rede simulada)
- `tests/test_v20.py` — CB em SIG CLD (GAMET real 160300) e bolsas residuais
- `tests/test_v22.py` — componentes HTML do briefing (2.2), faixa do SIGMET e
  análise automática ao abrir
- `tests/test_v26.py` — `analisar_gamet` (análise completa partilhada)
- `tests/test_nicegui.py` — a interface NiceGUI dá as mesmas decisões (salta
  sem NiceGUI instalado)
- `tests/test_v23.py` — qualificadores seguidos sem AND (`BTN … AND … E OF …`)
  e janela horária de cada subentrada (GAMETs reais 160900, 162100, 170300)
- `tests/test_v25.py` — VIS sem unidade (`LCA 5000 RA`, GAMET real 161500)
- `tests/test_v27.py` — SIGMET/AIRMET sem "=" final (boletins reais de
  17-out-2026: SIGMET T01, AIRMET 1)
- `tests/test_v30.py` — SIGMET só na sua área + 10 NM (SIGMET T02 real),
  movimento, círculo, ENTIRE FIR, área ilegível, referência do GAMET
- `tests/test_v31.py` — base de SIG CLD sem AGL/AMSL (GAMETs reais 172100 e
  180300: `LCA BKN 002-008/010HFT`)
- `tests/test_v32.py` — `BTN … - …` com hífen (GAMET real 171500/172100)
- `tests/test_v33.py` — SIGMET referido já terminado (T02 real após 18Z) e
  motivos de fatias que não passam para a vizinha
- `tests/test_v34.py` — subentrada com área ilegível → toda a FIR + aviso
  (GAMET real 171500 com `BTN N4050 ~ N3840`), casos que não mudam, `SW OF`
  colado na mesma linha (OCNL TS continua NO-GO no NE), diagonais `NE/NW/SE/SW OF`
  (toda a FIR + aviso; SIGMET → toda a área)
- `tests/test_v35.py` — cardinal solto antes de BTN (GAMET real 182100:
  `S BTN N3720 - N3800` → `S OF N3800`, aviso; N/E/W, eixo trocado → toda a
  FIR, área nova ⊇ antiga) e coordenadas de SIGMET só com graus (SIGMET real
  U02 com `W018`; U01, T01, T02 inalterados)
- `tests/test_v36.py` — nota informativa de nuvens baixas na Secção II (GAMET
  real 192100: 18 aeródromos, decisão inalterada)
- `tests/test_v37.py` — `HTF` como gralha de `HFT` nas bases (GAMET real
  201500: base 800 ft a N de N4100, GO inalterado; 004/002HTF → MARGINAL/NO-GO;
  nota da Secção II; `analisar.py` sem "Campo sem fenómeno gerado")
- `tests/test_v38.py` — topo em intervalo (GAMET real 201500: AS/AC
  `050-090/100-130HTF AMSL` lida, nota AMSL contra o MEF; SIG CLD
  `002-004/010-015HFT` → NO-GO, `004/010-015HFT` → MARGINAL, igual a topo
  simples; o topo nunca é lido como base)
- `tests/test_v39.py` — aviso "Campo não interpretado" (GAMET real 201500 com
  a gralha nova `HTX`; campo ilegível; subentrada ilegível ao lado de uma
  legível; NIL, `HAZARDOUS WX NIL`, área fora da FIR e todo o arquivo não
  avisam; Streamlit e NiceGUI mostram o aviso; decisão inalterada; 2.ª
  subentrada de MT OBSC/VA nunca em silêncio — desde a 3.10 gera bloco)
- `tests/test_v310.py` — MT OBSC/VA com 2 e 3 subentradas (GAMET real 201500
  com a Secção I trocada: LAN/MAR, janelas, fora da FIR, ENTIRE FIR, área
  ilegível, VA em SIGWX) e vírgula decimal nos KM (`1,5KM` → 1500,
  `0,8KM` → 800, `LCA 1,5KM` → MARGINAL; `1.5KM` e vírgulas que separam
  valores inalterados)
- `tests/test_v40.py` — AIRMETs na decisão (AIRMET 1 e 2 reais de 25-out com o
  GAMET 251500 às 18:00/18:30/19:00/21:05Z; AIRMET MOD TURB real de 17-out sem
  mudança; cada fenómeno, LCA, AMSL, metros, WI polígono/círculo sem margem,
  MOV/STNR, área ilegível → toda a FIR + aviso, fenómeno ilegível → MARGINAL
  + aviso, CNL, arquivo_hist/recurso, colado à mão; nunca mais permissivo nos
  aeródromos e numa grelha; oráculo; Streamlit e NiceGUI). Revisão do PR #26:
  topo `/ABV`/` / ` nunca é base (GAMET e AIRMET; formas antigas
  inalteradas), formatos do Anexo 3 (`200/ABV3000FT`, `0/1000FT`, `0/300M`,
  `TSRA`), dois fenómenos com AND, resto ilegível → MARGINAL + aviso
- `tests/test_v40_contra_310.py` — bases de nuvem contra o motor da **3.10**
  (`tests/referencia/app_3_10.py`, cópia fixa do `app.py` do main 5dfea47; não
  editar): os casos do revisor do PR #26 (e topos menores do que a base) e 300 subentradas de SIG CLD geradas
  (hífen colado/com espaços, `/ABV`, ` / `, intervalos, janelas `HH/HH` e
  `HH/`, TCU/CB, LCA, AGL/AMSL, áreas). Nos 52 aeródromos nunca mais
  permissivo, e nenhuma base da 3.10 perdida. Outras sementes:
  `GAMET_SEMENTE=n GAMET_CASOS=400 python3 -m pytest tests/test_v40_contra_310.py`
- `tests/test_v41.py` — `HH/HH` + MAR/LAN/COT abre subentrada (GAMET real
  270900: LPPT/LPCO/LPEV/LPCB/LPCH/LPBJ → NO-GO, LPBG/LPMI/LPMU/LP66 → GO,
  blocos 11–15Z só em MAR∪COT de toda a FIR, janelas; Secção II; casos que
  ficam como na 4.0; três partes) e contra o motor da **4.0**
  (`tests/referencia/app_4_0.py`, cópia fixa do `app.py` do main c37fba3; não
  editar): todo o arquivo (salta sem `dados/`) e 300 subentradas geradas, nos 52
  aeródromos nunca mais permissivo, nenhum bloco da 4.0 com menos área, nenhum
  aviso "Campo não interpretado" novo. Outras sementes: `GAMET_SEMENTE=n`
- `tests/test_v42.py` — resto do período (GAMET real 280900: 10:00Z sem linha,
  12:30Z resto GO a N de N3730 com o principal MARGINAL, 16:00Z/08:30Z sem
  linha; margem de 1 h: nada antes das 12:00, 270900 LPPT nunca GO às 11:05/11:55); bloco sem janela, que ainda não começou ou activo conta; janela
  ambígua (no fim da linha, duas seguidas) conta sempre; SIGMET (GAMET e IPMA) e AIRMET contam; linha
  escapada e nunca mais severa; contra o motor da **4.1**
  (`tests/referencia/app_4_1.py`, cópia fixa do `app.py` do main eb52a15; não
  editar): todo o arquivo a 6 horas (manual e `arquivo_hist`), regiões, avisos e
  faixa idênticos, resto nunca mais severo (global, região, 52 aeródromos);
  Streamlit e NiceGUI mostram a linha
- `tests/test_v43.py` — janela a meio da linha abre subentrada: `… AGL 11/15
  MAR` no fim (LPBG/LPVR/LPCH/LPVZ/LPMU/LPPR → NO-GO, na 4.2 GO em terra),
  seguido de qualificador ou coordenadas, todas as superfícies, AND; valores com
  janelas diferentes (`09/11 0800M FG 13/15 2000M BR`: janelas próprias,
  `janela_ambigua` False, às 12:30 o resto ignora o 0800M e conta o 2000M →
  MARGINAL), herança de área/superfície, LCA, `21/24`, continuação, todos os
  campos; garantia (`ISOL TCU/CB … 13/15 EMBD …`, `ISOL TS 13/15 OCNL`); casos
  iguais à 4.2; falsos positivos de janela (bases, `06/ 090HFT`, vento, `SFC/FL`,
  `ABV FL`, horas > 24); Secção II; AIRMET sintético igual; MT OBSC/VA; contra o
  motor da **4.2** (`tests/referencia/app_4_2.py`, cópia fixa do `app.py` do
  main 597a70d; não editar): todo o arquivo (blocos, decisões, avisos, Secção
  II, análise completa e resto a 3 horas, manual e `arquivo_hist`) e 300
  subentradas geradas, nos 52 aeródromos e numa grelha de 0,3° nunca mais
  permissivo, nenhum bloco da 4.2 com menos área, nenhum aviso "Campo não
  interpretado" novo, resto nunca mais severo do que a principal. Outras
  sementes: `GAMET_SEMENTE=n GAMET_CASOS=400`. Revisão (casos do revisor,
  `fuzz43.py`/`silencio.py`): parte sem fenómeno → aviso e blocos da linha
  ambíguos (às 12:30 nunca "Resto: GO"), parte inicial que qualifica a
  seguinte sem aviso, janela fora da validade nunca ignorada, janela da parte
  com o critério dos cortes; **resto contra o da 4.2** em todo o arquivo
  (estrito: nunca menos severo) e nos casos gerados a várias horas — só menos
  severo quando todos os blocos ignorados vêm de uma parte com janela própria
  (verificado no teste a partir de `MetBlock.parte`); linhas geradas com partes
  sem fenómeno: nunca menos severo. Um aviso novo só numa parte sem fenómeno
  Linha que cede o `HH/HH SUP` à seguinte (`… AGL 11/15 MAR` + `W OF W00800 …`,
  12:30/13:00/14:00): o BKN 002 nunca é ignorado no resto, sem avisos novos
  — e as 7 variantes de qualificador depois de `11/15 MAR` na mesma linha, mais a
  subentrada inteira (linha de continuação), a 12:30 e 14:00 contra a 4.2
- `tests/test_v44.py` — redacção da nota "Nuvens baixas na Secção II" para
  bases AMSL (GAMET real 301500: relevo/MEF, não "aeródromos abrangidos"; mesmos
  pontos; AGL do 300900 inalterada; decisão inalterada)
- `tests/test_v45.py` — `D OF LINE` nos SIGMET/AIRMET (T01 reais de 31-out e
  1-nov: decisões iguais às do GAMET sozinho, faixa ACTIVO, "fora da área";
  N/E/diagonal, prolongamento, 3 pontos, intersecção com e sem AND, MOV, margem;
  na dúvida toda a área — degenerada, paralela, um ponto, sem `D OF`, com WI/N OF,
  sem área comum, MOV > 360 NM, duas posições `OBS AT`/`FCST AT`; MOV na
  diagonal com a margem inteira (LPPM, LPFC); AIRMET sem margem; aleatório com teste de lado
  independente, parado e com MOV: nenhum ponto do lado D sem NO-GO) e contra o motor da **4.4**
  (`tests/referencia/app_4_4.py`, cópia fixa do `app.py` do main 7e7fd12; não
  editar): área de todos os boletins do arquivo igual excepto os `OF LINE`;
  todo o arquivo em `arquivo_hist` a 3 horas igual fora dos períodos com
  `OF LINE`, e nesses nunca abaixo da 4.4 sem esse boletim. Os testes do
  arquivo contra a 4.1/4.2 tiram os boletins `OF LINE` do índice
  (`conftest.indice_sem_linhas`)
- `tests/test_v46_margem.py` — margem do SIGMET a partir do semiplano não
  recortado (4.5.1): os exemplos do revisor do PR #33 (`S OF N3800` em
  38.0067/-9.9833, `W OF W01000` em 37.2567/-9.8333 → NO-GO, na 4.5 GO);
  qualificadores, BTN, cardinal + BTN e combinações gerados, parados e com MOV:
  todo o ponto da área do GAMET a ≤ 9,8 NM da área varrida (calculada à mão)
  fica dentro, área ⊇ 4.5 (SIGMET e AIRMET; AIRMET sem MOV igual); WI/LINE e
  `extract_polygon` do GAMET iguais; contra o motor da **4.5**
  (`tests/referencia/app_4_5.py`, cópia fixa do `app.py` do main f40e20f; não
  editar): boletins do arquivo ⊇ 4.5 e todo o arquivo em `arquivo_hist` a 3
  horas nunca mais permissivo. `test_v45.py` aceita ⊇ (em vez de igual) para os
  boletins do arquivo com qualificadores
- `tests/test_v452.py` — BTN degenerado (limites iguais em latitude/longitude,
  AND/hífen, cardinal solto) → SIGMET toda a área, AIRMET toda a FIR + aviso,
  GAMET toda a FIR + aviso "Área não reconhecida" (e o erro na 4.5.1); BTN não
  degenerados iguais; COT em km (⊇ antigo, ≥ 9,9 km em 8 direcções numa amostra
  da costa, não cresce demais, aeródromos e LAN/MAR iguais, ponto a 8,5 km da
  costa, recorte de AIRMET); contra o motor da **4.5.1**
  (`tests/referencia/app_4_5_1.py`, cópia fixa do `app.py` do main a76a93b; não
  editar): casos gerados de COT/LAN/MAR/BTN (GAMET e boletins) e todo o arquivo
  em `arquivo_hist` a 3 horas, nunca mais permissivo nos 52 aeródromos e numa
  grelha de 0,2°
- `tests/test_v46.py` — qualificadores de SIGMET/AIRMET só com graus (T02 e T03
  reais de 1-nov, `S OF N33`/`S OF N34`: área lida, fora da área do GAMET,
  faixa ACTIVO; 010900 e 011500 com fonte `ipma` e `arquivo_hist` iguais ao
  GAMET sozinho; `N OF N40`, `W OF W008`, `BTN N38 AND N39`, `S BTN N38 - N39`
  NO-GO na área + 10 NM e iguais à forma com minutos; AIRMET sem margem; formas
  com minutos e ilegíveis iguais à 4.5.2; no GAMET `S OF N38` continua toda a
  FIR + aviso). Com a 4.5.1: os exemplos do revisor do #33 só com graus
  (`S OF N38`, `W OF W010`, `E OF W008`, `N OF N42` em LPBG) → NO-GO; a
  propriedade do `test_v46_margem.py` com coordenadas só com graus (parado e
  com MOV: todo o ponto a ≤ 9,8 NM da área varrida dentro; área = a da forma
  com minutos, ⊇ a da 4.5.2; AIRMET igual). Com a 4.5.2: BTN degenerado só com
  graus (`BTN N39 AND N39`, `BTN N39 - N3900`, `BTN W008 - W00800`) → área
  ilegível (SIGMET toda a área, AIRMET toda a FIR + aviso). Contra o motor da
  **4.5.2** (`tests/referencia/app_4_5_2.py`, cópia fixa do `app.py` do main
  947f47d; não editar): área de todos os boletins do arquivo igual excepto os
  só com graus (nesses = a forma com minutos lida pela 4.5.2); todo o arquivo
  em `arquivo_hist` a 3 horas igual fora dos períodos com esses boletins, e
  nesses nunca acima da 4.5.2 e igual à 4.5.2 sem eles. Os testes do arquivo
  contra a 4.1/4.2/4.4/4.5/4.5.1 tiram esses boletins do índice
  (`conftest.indice_sem_graus`). Desde 12-nov-2026 (SIGMET real U08 111400,
  `S OF N3940 AND E OF W010`, o primeiro boletim **misto** do arquivo) a
  referência destes boletins é a 4.5.2 a ler o mesmo texto com os minutos
  escritos (`conftest.com_minutos`/`indice_com_minutos`): área igual e, nos
  mistos, contida na da 4.5.2 (que ignorava o qualificador só com graus). Os
  testes do arquivo contra a 4.1/4.2/4.4 tiram também os boletins cuja área a
  4.5.1 lê de forma diferente da 4.5 (`conftest.indice_sem_margem_451`: no
  arquivo a 12-nov-2026, os U01 110100 e U03 110500 `S OF N3459 … MOV NE`),
  verificados contra a 4.5 em `test_v46_margem.py`. O `test_v45.py::test_arquivo_contra_4_4` e o `test_v46.py::test_arquivo_contra_4_5_2` passam a dar aos dois motores o texto com `SFC WSPD` (`conftest.sfc_wind_475`), como os da 4.1/4.2 (GAMETs reais 110900 e 111500 de 11-nov com `SFC WIND:`)
- `tests/test_v461.py` — NiceGUI: resultado da análise por pickle (GAMET
  251500 com os AIRMET 1 e 2 reais: índice sintético e arquivo real, que salta
  sem `dados/`) num `ProcessPoolExecutor` real (fork, spawn, forkserver) e no
  `nicegui.run.cpu_bound`, igual à análise local; PDF noutro processo; página
  simulada: excepção na análise (GAMET actual, colado, arquivo) ou ao obter o
  GAMET → erro claro e sem o briefing anterior
- `tests/test_v47.py` — calendário do arquivo (4.7): `arquivo_por_dia` com o
  índice real (`dados/indice.json`, salta sem `dados/`: nenhum GAMET perdido,
  ordem, rótulos distintos, 21/03 e 06/09 isolados) e sintéticos (vazio, um
  dia, AMD/COR, duas emissões, travessia da meia-noite, recolha na véspera,
  sem `inicio`, datas impossíveis, meses/anos), dia mais próximo; Streamlit
  completo com a rede simulada (abre no dia mais recente, min/max, escolher dia
  → lista → carregar → `arquivo_hist`; dia sem GAMETs → mensagem + botão;
  arquivo vazio); NiceGUI (`nicegui.testing.user_simulation`, síncrono com
  `asyncio.run`, salta sem NiceGUI): `options`/`events`/navegação do `ui.date`,
  escolher dia + GAMET chama `analisar_gamet(…, "arquivo_hist", …, indice,
  entrada)` por `analisar_e_desenhar`, erro de leitura → notificação
- `tests/test_v471.py` — motivo de TURB/ICE/MTW só com a camada do fenómeno que
  decide (GAMET real 030900/031500: "TURB SEV SFC/FL070", não
  "SFC/FL070/SFC/FL060"; decisões e `turb_layers`/`ice_layers` iguais)
- `tests/test_v472.py` — topo com duas barras (GAMET real 060300: Secção II lê
  a base AS/AC 6000 ft AMSL, sem nota "Nuvens baixas", 52 pontos iguais; SIG
  CLD `BKN 002-008/010/015HFT AGL` sozinho e com `ISOL TCU/CB` → NO-GO a N de
  N3830, sem "Campo não interpretado"; topo colado nunca é base, com
  espaços/ABV entra no mínimo; formas antigas, vento e níveis inalterados;
  AIRMET; GAMET do arquivo 211500 de 21-mar: nota AMSL em LPBG/LPSE/LP66,
  decisões iguais)
- `tests/test_v473.py` — motivos de regiões fundidas (GAMET real 061500:
  LPBG/LPCH/LPPR sem "CB ISOL" pleno, "parte da zona: CB ISOL" na região
  grande, LPCS com CB pleno, decisões; `_motivos_fundidos`; coluna CB/TS; PDF)
  contra o motor da **4.7.2** (`tests/referencia/app_4_7_2.py`, cópia fixa do
  `app.py` do main d30a657; não editar): todo o arquivo (manual e
  `arquivo_hist`) igual excepto o prefixo; oráculo de motivos plenos por ponto
- `tests/test_v474.py` — notas de alcance de regiões fundidas (GAMET real
  061500: LPBG/LPCH/LPPR… sem "BASE/CB: apenas sobre a costa e o mar" pleno, com
  "parte da zona: …"; LPCS com as notas plenas; decisões; `_notas_fundidas`;
  `annotate_window_notes`, cartão e PDF) contra o motor da **4.7.3**
  (`tests/referencia/app_4_7_3.py`, cópia fixa do `app.py` do main 65374dd; não
  editar): todo o arquivo (manual e `arquivo_hist`) igual excepto o prefixo das
  notas; oráculo de notas plenas por ponto
- `tests/test_v475.py` — `SFC WIND:` como `SFC WSPD:` (GAMETs reais 081500 e
  082100 de 8-nov: bloco WSPD 30 na área `N OF … AND W OF …`, só mar, sem
  "Campo não interpretado", 52 pontos iguais à 4.7.4, `analisar.py` sem
  "Palavras desconhecidas"; sozinho em terra → NO-GO na área e GO fora;
  `150/30KT`, `30KT`, rajada, 25 kt → GO; depois de outro campo sem o recortar;
  Secção II; AIRMET igual) contra o motor da **4.7.4**
  (`tests/referencia/app_4_7_4.py`, cópia fixa do `app.py` do main 9e46f66; não
  editar): todo o arquivo (manual e `arquivo_hist`) igual nos GAMETs sem `SFC
  WIND`, nos outros nunca mais permissivo; só se acrescentam blocos WSPD. Os
  testes do arquivo contra a 4.1/4.2/4.7.2/4.7.3 dão aos dois motores o texto
  com `SFC WSPD` no lugar de `SFC WIND` (`conftest.sfc_wind_475`; na 4.7.5 a
  análise é igual com os dois nomes, verificado no arquivo)
- `tests/test_v476.py` — superfície a meio da linha (GAMET real 081500: BASE_AGL
  600 LCA em toda a FIR, CB e a base de 2000 ft em MAR∪COT, sem "Campo não
  interpretado", 52 pontos e avisos iguais à 4.7.5; variante `BKN 002` →
  interior NO-GO, na 4.7.5 GO; VIS LCA; área da subentrada; casos iguais à 4.7.5
  — superfície no início, `LCA MAR`, no fim, depois da área/janela, janela da
  4.3, área ilegível com `~`, `WI`/diagonal/`NM` depois da superfície; janela da
  linha nas duas partes; outra janela no fim continua ambígua; Secção II; AIRMET
  igual; `_modo475` = a 4.7.5 no arquivo e em linhas geradas) contra o motor da
  **4.7.5** (`tests/referencia/app_4_7_5.py`, cópia fixa do `app.py` do main
  607150c; não editar): todo o arquivo (manual a 3 horas e `arquivo_hist`) e 300
  linhas geradas, nos 52 aeródromos e numa grelha de 0,3° nunca mais
  permissivo (principal e resto), nenhum bloco da 4.7.5 sem bloco que o domine,
  nenhum aviso "Campo não interpretado" novo, "Área não reconhecida" igual.
  Outras sementes: `GAMET_SEMENTE=n GAMET_CASOS=400`
- `tests/test_v48.py` — `D OF LINE` no GAMET (GAMET real 091500: VIS 1200 LCA e
  base 400 ft só a N da linha, os 10 pontos do sul GO e os outros 42 NO-GO, sem
  avisos de área nem "Campo não interpretado", CB `N OF N3845` subentrada
  própria, `analisar.py` sem "LINE"; N/S/E/W, 3 pontos e linha em V, MAR/LAN/
  COT, outro qualificador com e sem AND antes e depois, quebra depois de
  valores, janelas antes/no fim da linha anterior/a meio, superfície a meio;
  na dúvida toda a FIR + aviso — um ponto, degenerada, quase paralela, só
  graus, coordenada ilegível, diagonal, ponto por ler, `LINE` sem `D OF`,
  intersecção vazia, fora da FIR, sem superfície —, nunca mais permissivo do
  que a 4.7.6; Secção II: 091500 com a nota LPBG/LPSE/LP66, garantia da 4.7.6, 270900 com LPSE;
  propriedade: em linhas aleatórias, dentro da área ⇔ do lado D, com o lado
  calculado à parte por um raio contra a linha prolongada) e contra o motor da
  **4.7.6** (`tests/referencia/app_4_7_6.py`, cópia fixa do `app.py` do main
  c3712a5; não editar): todo o arquivo (manual com grelha de 0,3° e
  `arquivo_hist`) igual nos GAMETs sem `LINE` na Secção I (avisos e nota iguais
  sem `LINE`; só a nota da Secção II muda com `LINE` só aí, e nunca perde
  pontos), e nos outros mais
  permissivo só com testemunha geométrica (o bloco da 4.7.6 que cobria o ponto
  passou para uma parte com uma linha de cujo lado D o ponto não está, ou fora
  dos outros qualificadores/superfície dessa parte; em cima da linha é
  fronteira); 300 linhas geradas (um quarto sem `LINE`: blocos iguais). Revisão
  do PR #45: `EXC`/`OR` antes e depois da linha (toda a FIR + aviso, nunca mais
  permissivo do que a 4.7.6, cada bloco da 4.7.6 dominado; sem `LINE`
  iguais); `_modo476` = motor da 4.7.6 (arquivo, CLD da Secção II, geradas);
  nota da Secção II nunca perde pontos (arquivo e 100 campos gerados). Outras
  sementes: `GAMET_SEMENTE=n GAMET_CASOS=400`
- `tests/test_v481.py` — `sigmets_terminados` ignora boletins com o mesmo id
  de outro dia UTC (GAMET real 110300 com os T01 de 10 e 11-nov: às 08:30Z
  "expirou às 0445Z"; só o de ontem → toda a área; o de hoje activo conta;
  cancelado com o de ontem presente → terminado; GAMET 2100/0300 com o do dia
  seguinte; contra-exemplo do revisor do #46: AMD 110045/110300 com o T01 de
  ontem activo fora da página do IPMA → continua NO-GO em toda a área)
- `tests/test_v49.py` — CB/TCU colado a outra nuvem em SIG CLD → toda a FIR e
  todo o período (GAMET real 141500: CB ISOL em toda a FIR, sem janela,
  `janela_ambigua`, base de 1800 ft com ele, os outros blocos iguais à 4.8.1, os
  38 pontos GO → MARGINAL "CB ISOL" e os 14 NO-GO iguais; casos que não mudam —
  área/superfície própria antes do CB, 142100, 061500, 081500, 080900, 060900, CB a
  abrir o campo, campo sem área, TCU sozinho, SIGWX; casos que mudam — 121500,
  100300 (só superfície), 140900 (janela), OCNL/FRQ/EMBD/sem qualificador, janela
  a meio da linha, superfície a meio, `D OF LINE`, linha de continuação; base do
  CB < 300 ft → NO-GO em toda a FIR; resto do período conta o CB; Secção II e
  AIRMET iguais) e contra o motor da **4.8.1** (`tests/referencia/app_4_8_1.py`,
  cópia fixa do `app.py` do main 26cec97; não editar): todo o arquivo (manual com
  grelha de 0,3° e `arquivo_hist` a 3 horas, com o resto do período), nunca mais
  permissivo, cada bloco da 4.8.1 dominado, avisos iguais, conjunto fixo dos 12
  GAMETs lidos de outra forma; 300 linhas geradas; `_cb_solto=False` e os
  `_modo42/475/476` iguais à 4.8.1. Outras sementes: `GAMET_SEMENTE=n
  GAMET_CASOS=400`
- `tests/test_v51.py` — briefing 5.1: `classificar_motivo` para cada forma de
  motivo de `decision()` (parcial, AIRMET), pior nível = decisão em todo o
  arquivo e nos GAMETs gerados, zonas N→S, quadro (só linhas com dados, MOD
  informativo, vento por estação, vazio), porquê do veredicto, painel e linha
  do aeródromo (GAMET real 180900/181500), títulos/etiquetas dos avisos, app
  completa (ordem dos blocos, zona do aeródromo, mudar de zona, avisos em
  expanders, erros abertos), PDF (`pdftotext`), origem da base (5.1.2: local, AMSL, sem
  referência) e contorno da zona escolhida por cima de todas, com os buracos (5.1.2),
  tocar numa zona do mapa escolhe-a (5.1.3), camada da zona e mapa base fixo
  (5.1.4), o que o SIGMET avisa (5.1.5)
- `tests/test_v60.py` — níveis dos SIGMET (6.0): `nivel_inferior_sigmet` e
  `sigmet_acima_vfr` (fronteira FL195/FL196, TURB/ICE/MTW, outros fenómenos);
  SIGMET U02 real de 19-nov sozinho (52 pontos GO, motivo INFO, faixa "ACIMA
  FL195", aviso `info`, painel, porquê); variantes que continuam NO-GO iguais à
  versão forçada; U02 com um SIGMET baixo; `SIGMET APPLICABLE` com e sem
  texto; resto do período; 200 SIGMETs gerados (só menos severo quando o nível
  passa do FL195, e então igual ao GAMET sem o SIGMET); arquivo em
  `arquivo_hist` (nenhum SIGMET alto dá NO-GO; sem eles, decisões iguais); os
  casos optimistas do agente `parser` continuam a contar
- `tests/test_v602.py` — SIGMET de outro dia em vigor no início do GAMET serve
  de prova (GAMET real 210300 com o U02 de 20-nov: às 04:30/06:30Z os pontos do
  sul GO, aviso "já não está em vigor"; activo, de outro dia sem estar em vigor
  no início, ou com um do próprio dia activo → continua a contar)
- `tests/test_comparar_piloto.py` — `scripts/comparar_piloto.py` (GAMET real
  141500): diferenças nos dois sentidos, decisão da app = briefing manual,
  formas do ponto (nome, indicativo, negrito, sem acentos) e da decisão (`NO GO`,
  `NO–GO`, duas decisões → ilegível), duas tabelas, pontos em falta/repetidos/
  desconhecidos → código 2, stdin e vários pares; arquivo (10 GAMETs) concorda
  com a própria app nas duas colunas. Fim do período (14-dez-2026, g.4 do W50):
  GAMET sintético com janelas calculado à mão (`09/12` e `09/13` não contam no
  fim, `12/14` e `11/15` contam; piloto certo → 0, piloto que conta a janela
  terminada → "app MAIS PERMISSIVA", que ignora a da última hora → "app mais
  severa"), nomes da coluna, coluna ilegível/vazia → 2, sem coluna → 2 (a
  principal continua comparada), uma tabela sem a coluna → 2, a decisão do fim
  = a que "O meu aeródromo" mostra às fim − 1 min; GAMET real 120900 com um
  piloto que dá NO-GO no NE no fim: a app concorda e o motor da **7.4.2**
  (`--app tests/referencia/app_7_4_2.py`) daria "app MAIS PERMISSIVA" nos 7
  pontos do NE com o pior caso igual
- `tests/test_v61.py` — aviso "Campo desconhecido" (6.1): `SFC WINDS:` a meio e
  logo depois de `SECN I`, vários, nomes conhecidos não avisam, fora da Secção I
  não avisa, conteúdo cortado, decisão igual, GAMET real 141500 e arquivo sem
  aviso, `analisar.py`, Streamlit (aviso em "A ter em conta")
- `tests/test_v70.py` — GO condicional (7.0): `inferior_camada`; decision()
  (ICE/TURB/MTW SEV ≥ FL100 → GO COND. e o tecto, abaixo do FL100/sem camada/dois
  níveis → NO-GO, tecto mais baixo, outro motivo prevalece, MTW MOD); GAMET (toda
  a FIR, só a norte, 6 formas que continuam NO-GO, real 170900); SIGMET (I01 real
  de 17-nov: GO COND. só onde a 6.1 dava NO-GO, faixa `≥ FL120`, aviso; níveis
  FL090–FL196, ICE/MTW, fora da lista, com outro NO-GO, com um alto, `SIGMET
  APPLICABLE` com e sem texto); briefing (motivo, cor azul no mapa e legenda,
  quadro, painel); `comparar_piloto`; os 25 caminhos optimistas do agente `parser`
  iguais à regra desligada (garantia, cortes, formas de nível, continuação,
  campo colado, AIRMET sintético); arquivo: conjunto fixo dos GAMETs com
  `cond_70` e, manual e `arquivo_hist`, menos severo só onde há tecto e nunca
  abaixo de GO COND.
- `tests/test_v71.py` — `MT ABV nnnHFT AMSL` a meio da linha, só na SFC VIS (GAMETs reais
  241500, 242100, 250300 e 250900: a parte a seguir só nas quadrículas ≥ limiar
  ∩ superfície ∩ subentrada, sem LCA e sem janela, calculada à parte; 52 pontos:
  na montanha NO-GO, fora igual à 7.0, LPCB/LPPN/LP57 mudam; aviso "Valor só
  junto ao relevo" com os aeródromos, etiqueta, nota de alcance e motivo normal;
  Streamlit em "A ter em conta"; `analisar.py`); 28 formas de SFC VIS que ficam
  como na 7.0 com aviso (lista branca: `OBSC`, `IN CLD`, sem valor, outra
  nuvem…); 15 noutros campos (os 4 do revisor do PR #70 em SIG CLD, ICE, TURB,
  WSPD/WIND, MTW, SIGWX, MT OBSC) iguais à 7.0 com o aviso "MT ABV não
  interpretado"; LCA depois do `MT ABV`; `nnnnFT` e outros
  limiares; área da subentrada e superfície; janelas; superfície a meio; Secção
  II e AIRMET iguais à 7.0; MT OBSC; mais permissivo só fora do relevo
  (documentado); propriedade em linhas geradas (fora da SFC VIS exactamente a
  7.0; em VIS no relevo nunca mais permissivo, fora igual à 7.0 sem o `MT ABV`,
  em dúvida igual à 7.0); arquivo contra o motor da **7.0**
  (`tests/referencia/app_7_0.py`, cópia fixa do `app.py` do main 810bd55; não
  editar): conjunto fixo dos 4, manual com grelha e `arquivo_hist`
- `tests/test_v72.py` — precipitação no briefing (7.2): `precip_da_linha`,
  texto em português e nota da pista (só `+RA`/`SHRA`), blocos de VIS, campo
  fora da igualdade, GAMET real 180900 (chuvisco e chuva LCA em todas as zonas,
  linha do quadro a seguir à visibilidade), só na área da linha, parcial,
  painel, PDF, AIRMET, Streamlit; decisões iguais sem a precipitação (casos e
  todo o arquivo) e nada perdido no arquivo; intervalo da base (fim lido em
  7 formas, fora da igualdade, quadro/painel/PDF, decisão pela mais baixa, base
  ≥ 1000 ft a cinzento, AMSL; no arquivo o fim nunca abaixo da base); legenda
  da 7.2.1 (textos novos na app e a NiceGUI continua a encontrá-la)
- `tests/test_v722.py` — notas de alcance (7.2.2): "já terminou às 12Z" com a
  frase do resto do período até à margem e sem ela depois (a hora é a mesma a
  que `resto_do_periodo` deixa de contar o bloco), 24Z, frase do pior caso uma
  vez por zona, superfície por extenso (e "terra e mar" intacto), painel, PDF
- `tests/test_v73.py` — alcance em tabela (7.3): o caso da captura do Duarte
  (21–24Z já passou, 00–03Z agora, "Base e visibilidade: só sobre terra"),
  painel, antes de começar e sem hora, sem blocos, LCA e parte da zona, AMSL e
  TS, AIRMET e relevo, ordem cronológica, escape, decisões e notas iguais, PDF;
  no arquivo nenhuma nota se perde
- `tests/test_v74.py` — painel da zona (7.4): GAMET real 020900 às 10:00, 11:30,
  12:37 e 16:00 ("AGORA ATÉ ÀS 15Z" com a decisão do resto, nota "No mapa…",
  linha do tempo 09–12Z NO-GO / 12–15Z GO com o traço da hora, "O que conta
  agora" / "Já passou", cada motivo uma vez, sem a tabela nem a frase do pior
  caso; fora da validade "PIOR DO PERÍODO"); grupos conservadores (sem janela,
  mesmo fenómeno com e sem janela, janela ambígua, SIGMET → todo o período);
  linha do tempo (sem janelas, SIGMET e janela ambígua contam sempre, janela
  futura); ordem da noite; escape; GO COND.; no arquivo, cada motivo uma vez,
  grupos conservadores, pior troço = decisão da zona, troços de agora em diante
  ≤ resto, destaque = resto
- `tests/test_v742.py` — GAMET que ainda não entrou em vigor (7.4.2): às 08:52
  com o 09–15Z nota "Ainda não está em vigor" (info, aberta) e faixa "ENTRA EM
  VIGOR · ÀS 09Z" em vez do aviso; limites da janela de 2 h; mais cedo e
  depois de expirar continua o aviso; decisões iguais; redacção para comparar
  com motores anteriores
- `tests/test_v743.py` — quantidade repetida no intervalo de bases (7.4.3; GAMET
  real 120900: BASE_AGL 100 LCA na área N OF N4030 AND E OF W00800, sem janela,
  fim 300, sem "Campo não interpretado", resto às 13:30Z NO-GO nessa área e
  igual fora, principal igual; variantes FEW/SCT/BKN/OVC, mistura, colado e com
  espaços, sem intervalo, HTF, sem referência; fim menor entra no mínimo; regra
  do número colado; formas já lidas iguais; Secção II e AIRMET; propriedade em
  linhas geradas nunca mais permissiva) contra o motor da **7.4.2**
  (`tests/referencia/app_7_4_2.py`)
- `tests/test_v75.py` — texto não lido e resto do período (7.5): GAMETs reais
  120900 (a falha na 7.4.2; recriada com `…/008HTX AGL`: às 13:30Z o resto NO-GO
  a N de N4030 e E de W00800, igual à 7.4.3 fora), 020900 (LPBG/LPCH/LPMI/LPMU,
  linha do tempo, painel sem "Já passou", aviso com a frase), 060900 (`9/11`:
  nada muda) e 230900 do arquivo; área do texto (sem área → toda a FIR, área
  ilegível, parte que herda, superfícies, continuação); nada muda sem blocos com
  janela, com janela ambígua ou fora da validade, sem texto não lido, ou com
  blocos que não tocam a área; Streamlit; contra o motor da **7.4.3**
  (`tests/referencia/app_7_4_3.py`): arquivo congelado (manual a 5 horas, com
  grelha; `arquivo_hist`) e 60 casos gerados a 4 horas — principal idêntica,
  resto e linha do tempo nunca menos severos, mais severos só em A, no interior
  de A igual ao pior caso. Outras sementes: `GAMET_SEMENTE=n GAMET_CASOS=150`
- `tests/test_v751.py` — coordenada com algarismos a mais (7.5.1): GAMET real
  171500 (52 pontos iguais à 7.5, 32 NO-GO / 20 MARGINAL, só mais o aviso;
  `analisar.py`); `S OF N33900` e minutos ≥ 60, fora da FIR, longitudes,
  superfície, duas coordenadas (sem área comum → toda a FIR; separadas pela
  junção por AND), herança, janelas, CB colado, `MT ABV`, texto não lido, Secção
  II, PSYS; formas normais, BTN, `D OF LINE` e SIGMET/AIRMET iguais à 7.5;
  Streamlit; contra o motor da **7.5** (`tests/referencia/app_7_5.py`): arquivo
  congelado idêntico (manual e `arquivo_hist`), 80 casos gerados com coordenadas
  a mais nunca mais permissivos (52 pontos e grelha; principal, resto e linha do
  tempo; cada bloco da 7.5 dominado) e 60 sem elas idênticos. Outras sementes:
  `GAMET_SEMENTE=n GAMET_CASOS=250`
- `tests/test_v76.py` — `MT ABV` logo a seguir à área (7.6): os 5 GAMETs reais de
  19/20-dez (blocos no relevo ≥ limiar, outras linhas iguais à 7.5.1, principal
  igual, resto do 200900 com os 9 pontos do relevo NO-GO e 43 GO, avisos sempre
  abertos, nota da BASE, `analisar.py` sem alertas, Streamlit); sem folga no MEF;
  formas lidas; ~80 formas em dúvida exactamente iguais à 7.5.1 (blocos, avisos,
  regiões, resto); outros campos, Secção II e AIRMET iguais; garantias, CB colado,
  continuação e texto não lido; contra o motor da **7.5.1**
  (`tests/referencia/app_7_5_1.py`): 120 textos gerados (outras linhas iguais,
  valores da linha ∩ relevo, fora do relevo igual à 7.5.1 sem a linha, principal e
  resto) e arquivo congelado idêntico (manual e `arquivo_hist`). Outras sementes:
  `GAMET_SEMENTE=n GAMET_CASOS=300`
- `tests/test_v761.py` — correcções do W51 (7.6.1) contra o motor da **7.6**
  (`tests/referencia/app_7_6.py`): aviso do SIGMET referido terminado (GAMET real
  191500 com os U02, U04 e U05 reais; vários ids; activo/desconhecido igual),
  tabela de alcance coerente com o resto do período (020900, margem ao segundo,
  janela fora da validade, PDF; em todo o arquivo "já passou" ⇔ o resto já não
  conta esse fenómeno na zona), CB no aviso
  das coordenadas, minutos impossíveis (toda a FIR ∩ superfície, `MT ABV`, Secção
  II, formas que não mudam, boletins iguais, 70 textos gerados nunca mais
  permissivos), motivos do fim do período no `comparar_piloto.py` (200900), frase
  do `MT ABV`; arquivo congelado idêntico. Outras sementes: `GAMET_SEMENTE=n
  GAMET_CASOS=300`
- `tests/test_v764.py` — GAMET do arquivo sem se ter visto a página do IPMA
  (7.6.4): "N/VERIF.", nunca "NIL"; decisões iguais; SIGMET/AIRMET do
  arquivo contam na mesma; com a página vista igual à 7.6.3; app completa e
  NiceGUI
- `tests/test_v77.py` — aviso "Possível gralha no boletim do IPMA" (GAMETs reais
  270300, 162100, 201500…), formas conhecidas sem aviso, sem repetir outros avisos,
  decisões iguais com e sem ele, conjunto fixo no arquivo, Streamlit e script
- `tests/test_v78.py` — sinal de vida da recolha (7.8): gravação, app, NiceGUI e o
  programa de casa com git real
- `tests/test_v78_intensidade.py` — TURB/ICE/MTW sem intensidade lidos como SEV (7.8):
  GAMET real 211500, formas que não mudam, AIRMET igual, nunca mais permissivo
- `tests/test_v771.py` — `WI` com MOV (7.7.1): 6 SIGMETs reais com a margem
  inteira (e o défice da 7.7), decisão no ponto que faltava no U02 de 21-dez,
  polígonos/círculos/duas posições gerados nos 16 rumos contra uma deslocação
  calculada à parte (vértice a vértice, cos da latitude média, haversine),
  AIRMET sem margem, área ⊇ 7.7, sem MOV/linhas/qualificadores idênticos; contra
  o motor da **7.7** (`tests/referencia/app_7_7.py`, cópia fixa do `app.py` do
  main b958cb0; não editar): boletins e GAMETs do arquivo nunca mais permissivos.
  Outras sementes: `GAMET_SEMENTE=n GAMET_CASOS=400`
- `tests/test_v765.py` — abrir com o arquivo sem ir ao IPMA (Streamlit e
  NiceGUI), botão "Recarregar do IPMA", IPMA quando o arquivo não serve,
  desistir ao 1.º ConnectTimeout (a recolha não), sem alertas ao abrir
- `tests/test_regras_piloto.py` — `docs/regras-piloto.md` igual à app: cada linha
  da tabela de regras contra `decision()` (dos dois lados do limiar e em pares),
  fenómenos de `decision()`, constantes, 52 pontos, superfície, MEF; e o ficheiro
  e o `piloto.md` não descrevem a app
- `tests/test_arquivo_congelado.py` — arquivo congelado: corte pelo carimbo do
  nome (fronteira, sem carimbo), cópia só até ao corte (gamets, sigmets,
  índice; o real intacto), sem arquivo, e os testes lêem exactamente a cópia
- `tests/test_v35_contra_34.py` — 400 subentradas geradas (qualificadores
  antes/depois do cardinal, AND/espaço, MAR/LAN/COT, janela, diagonais):
  nos 52 aeródromos e numa grelha de 0,2°, a decisão nunca é mais permissiva
  do que a do motor da **3.4**, carregado de `tests/referencia/app_3_4.py`
  (cópia fixa do `app.py` do main 46e8d8e; o checkout do CI não tem
  histórico). Não editar a cópia.
- `tests/conftest.py` — extrai o motor da app sem executar a UI. Repõe
  `sys.modules["__main__"]` depois de cada teste (`_repor_main`): a
  `user_simulation` da NiceGUI tira-o ao sair e os processos spawn/forkserver
  do `test_v461.py` rebentavam se uma simulação corresse antes (4.7). Os imports
  vêm da própria app (nunca de uma lista fixa — escondia imports em falta)

**Arquivo congelado (30-nov-2026, pedido do Duarte; recomendação do relatório
semanal W48).** Os testes do arquivo (todos os que lêem `dados/`) lêem uma
**cópia** só com os ficheiros recolhidos até `conftest.ARQUIVO_CONGELADO_ATE`
(`20261130T2359Z`; pelo carimbo `AAAAMMDDTHHMMZ` do nome, sem carimbo entra) e o
`indice.json` filtrado da mesma forma — `conftest.DADOS_TESTES`, criada no
arranque dos testes num directório temporário (`_arquivo_congelado`). Até aqui
cada GAMET novo lido de outra forma fazia falhar um conjunto fixo e dava um PR
de manutenção (3 na semana 48 e um a 30-nov). Os GAMETs mais recentes
continuam vigiados pelo relatório diário (`scripts/analisar.py`, piloto × app)
e pela comparação de versões do revisor (`comparar_versoes.py`), que usam o
arquivo **real**; a app não muda. Para alargar o corte: mudar a data num PR
próprio e confirmar os conjuntos fixos que falharem (revisor). Sem `dados/`
(CI) os testes do arquivo continuam a saltar. Testes em
`test_arquivo_congelado.py`.

`test_regioes_concordam_com_oraculo` é o teste mais importante: compara a
decisão de cada região com a decisão calculada directamente sobre os
fenómenos que contêm cada aeródromo, em 150 GAMETs aleatórios.

Os invariantes em `test_geometry.py` correm sobre uma lista de GAMETs
representativos e verificam propriedades que têm de se manter sempre.
Acrescentar um GAMET a `GAMETS_VARIADOS` fá-lo passar por todos.

**Nunca ajustes um teste ao output para o fazer passar.**

## Subagentes

- `testes` — escrever e correr testes após alterações
- `parser` — rever regex e lógica de extracção
- `dados-aero` — adicionar ou validar aeródromos e pistas UL

Usados pelo relatório diário (ver "Relatório diário com agentes"):

- `piloto` — lê um GAMET às cegas, como um piloto, e dá a decisão por aeródromo;
  só lê o texto do GAMET e `docs/regras-piloto.md` (nunca este ficheiro)
- `comparador` — compara parser × piloto e classifica cada diferença
- `editor` — corrige um erro confirmado, com teste do GAMET real
- `revisor` — revê a correcção de forma independente (testes + comparação
  de versões); APROVADO / REJEITADO / DÚVIDA

## Geografia

- **Área do GAMET** — os três sectores **inferiores** da FIR (ENR 2.1.3,
  SFC–FL245): NORTH LOWER 3.1, CENTRE LOWER 6.1, SOUTH LOWER 8.1, com as
  coordenadas oficiais do eAIP (ENR 2.1, 27-NOV-2025, fornecido pelo
  utilizador). Nunca usar vértices dos sectores superiores — incluem espaço
  aéreo delegado sobre Espanha.
- **Fronteira** — o ENR 2.1 só diz "along Portuguese/Spanish border". Traçado
  base da Natural Earth 1:10m (domínio público), forçado a passar pelos 14
  pontos do ENR 2.1 que iniciam/terminam "along border" (antes do ajuste
  desviava-se deles 0,04–3,3 km) e pelas fozes do Minho e do Guadiana.
- **Costa** — 67 pontos da NAV Portugal, fornecidos pelo utilizador. Os estuários do Tejo e
  do Minho contam como terra.
- **Relevo** — `_TERRAIN_MAX_FT`: MEF (Maximum Elevation Figure) do
  SkyDemon por quadrícula de **1° de longitude × 30' de latitude**, lidos
  das capturas de ecrã do utilizador (out-2026). O SkyDemon usa dados
  aeronáuticos oficiais; os MEF incluem obstáculos e margem. Quadrículas só de mar sem valor
  legível ficam a 600 ft. A app recusa arrancar se alguma quadrícula que
  toque a área não tiver valor.

## Dados aeronáuticos

52 pontos: 28 aeródromos ICAO + 24 pistas de ultraleves, todos com
coordenadas oficiais do eVFR da NAV Portugal (AD 2.2 e AD 4.2).
Nunca inventar coordenadas — se falta uma, dizer que falta.

## Ligação ao IPMA

Endpoint actual: `https://brief-ng.ipma.pt/pages/actuals/sigmet.php`

O IPMA já mudou o caminho (era `/showsigmet.php` na raiz até à migração
para single-page app). O fetch tenta 7 endpoints em sequência, aceita HTML
e JSON, e a app tem um campo de URL alternativo para o utilizador corrigir
sem editar código.

## Duas interfaces, um motor (2.6)

- **Streamlit** (`app.py`) — a interface **principal**, no Streamlit Cloud
  (https://gamet-vfr-app-bxdwwklaarl2kdpiprmhu5.streamlit.app/), a partir do
  ramo `main`. É a que o Duarte usa (decisão do Duarte a 3-nov-2026: volta a
  ser a principal; entre a 2.6 e a 4.7 foi a NiceGUI). Verificações no browser
  e prioridades olham primeiro para ela.
- **NiceGUI** (`nicegui_app/`) — reserva, publicada no Render
  (https://gamet-vfr-app.onrender.com/, plano gratuito: adormece após 15 min
  sem uso, ~1 min a acordar) a partir do ramo `main`. Continua testada e com o
  mesmo motor.
- O motor vive no `app.py`. `nicegui_app/motor.py` executa as mesmas secções
  que os testes extraem (`tests/conftest.py`) e a secção de rede. **Não há
  cópia do motor** — uma correcção no `app.py` vale para as duas.
- **O resultado volta por pickle** (4.6.1, revisor do PR #36): a NiceGUI corre
  `analisar` com `run.cpu_bound`, noutro processo. `motor.py` regista o módulo
  `motor_gamet` em `sys.modules` antes de o executar — sem isso, um resultado
  com AIRMETs lidos (`MetBlock` em `airmet_leituras`) dava `PicklingError` e o
  briefing não aparecia (GAMET 251500 do arquivo com os AIRMET 1 e 2). Os
  testes que trocam o `cpu_bound` por uma chamada local não apanham isto: o
  `test_v461.py` corre num processo a sério. Qualquer falha da análise
  (`analisar_e_desenhar` em `main.py`) tira o briefing anterior e mostra "Não
  foi possível analisar este GAMET — tipo: mensagem"; até à 4.6 ficava no ecrã
  o briefing do GAMET anterior (colado/arquivo) ou "A carregar…" para sempre.
- `analisar_gamet()` (secção `# ANÁLISE COMPLETA`) faz tudo o que vai do
  texto ao briefing: validade, regiões, SIGMETs (GAMET / IPMA / arquivo),
  faixa e avisos `(tipo, markdown)`. As duas interfaces só desenham.
- A recolha e o relatório diário correm no GitHub Actions e testam o motor —
  não dependem de nenhuma das interfaces.

## Interface (2.2)

Tema escuro "aeronáutico" em `.streamlit/config.toml`; o resto do aspecto
está em `_CSS` (início da app). Pensada primeiro para o telemóvel.

- Ordem no ecrã: briefing (`_c_brief`) no topo, controlos (`_c_ctrl`: texto,
  arquivo, ligação ao IPMA) no fim. Os contentores são criados no início e
  preenchidos depois — o Streamlit mostra-os pela ordem de criação.
- O GAMET do arquivo (ou do IPMA, se o arquivo não tiver um em vigor; 7.6.5) é
  analisado logo ao abrir.
- Faixa, veredicto, cartões e aeródromo são HTML gerado por funções puras
  (`html_faixa`, `html_veredicto`, `html_regiao`, `html_aerodromo`, secção
  `# UI — COMPONENTES HTML`), com `html.escape` em todo o texto. Os testes da
  app lêem o veredicto com `conftest.veredicto(at)`.
- A faixa nunca diz `NIL` se os SIGMETs não foram verificados (`N/VERIF.`).
- Alertas (SIGMET, AIRMET, validade, texto ilegível, vento) continuam a ser
  `st.error`/`st.warning` nativos.

**Briefing 5.1 — mapa em destaque e quadro por fenómeno** (pedido do Duarte a
17-nov-2026; maqueta "Briefing VFR — novo design", 2.ª proposta). Só
apresentação: regiões, decisões, motivos e avisos são os do motor (`comparar_
versoes.py` 5.0 → 5.1 no arquivo, com e sem `--indice`: 0/0). No Streamlit,
por esta ordem: faixa (e a linha "Sem SIGMET/AIRMET…"); veredicto com o
porquê (`porque_veredicto`: os motivos da pior decisão comuns a todas as
regiões com ela); avisos que ficam sempre abertos (`aviso_visivel`: erros,
GAMET fora da validade, GAMET do arquivo); "O meu aeródromo" numa linha
(`html_meu_aerodromo`, com a zona); o **mapa** (Folium, zonas numeradas, a
escolhida com contorno branco — desde a 5.1.2 desenhado depois de todas as zonas e
com os buracos, porque as zonas seguintes o tapavam nas fronteiras comuns —, o
aeródromo realçado; desde a 5.1.3, pedido do Duarte a 19-nov-2026, desenhado
com o `st_folium` do `streamlit-folium` e **tocar numa zona ou no número dela
escolhe-a** — `zona_do_clique` lê o tooltip "Zona n: …" do objecto tocado, a
chave do mapa muda com a zona escolhida para o clique anterior não voltar a
contar, o contorno branco não recebe toques e não há rectângulo de foco; sem o
`streamlit-folium` volta o `st.iframe` com `mapa_zonas_html`; desde a 5.1.4,
também pedido do Duarte a 19-nov-2026, a secção mapa + botões + painel + quadro
é um `st.fragment` — um toque só corre essa secção, não a análise nem o PDF —
e o mapa base (`mapa_zonas(…, None)`) não depende da zona escolhida e tem chave
fixa: o `st_folium` não o monta de novo, só troca a camada da zona
(`camada_zona`, `feature_group_to_add`); o toque é lido do `session_state`
pelo `last_object_clicked_count` no início da volta, sem `st.rerun()`. Medido
na app local: ~0,5 s por toque, dos quais 250 ms são a espera fixa do
componente, contra 0,85–1,2 s e 9 mosaicos pedidos de novo na 5.1.3); botões ZONA 1…n
(`st.segmented_control`, chave `zona_sel`; começa na zona do aeródromo e volta
a ela com um GAMET ou aeródromo novo); painel da zona (`html_zona`: % da FIR,
resto do período, motivos por extenso, alcance, aeródromos a abrir); quadro
"Porquê · por fenómeno e zona" (`html_quadro`/`quadro_zonas`); "A ter em
conta · n" (`st.expander` por aviso, título `titulo_aviso` + etiqueta
`etiqueta_aviso`: verificar / informativo / conta para a decisão; dentro, o
`st.warning`/`st.info` de sempre); separadores Vento/Temp, Secção II, Texto,
Legenda; PDF. As zonas são numeradas de **norte para sul** pelo centróide
(`zonas_ordem`; empate: a mais a oeste) e só têm número. Quadro: uma linha
por fenómeno presente em alguma zona; a cor de cada célula é o nível que esse
motivo causa, lido do texto de `decision()` por `classificar_motivo` (com o
limiar: `BASE 200ft < 500ft` → NO-GO; a base mostra sempre "AGL" — "200 ft AGL" —, porque a
que decide é AGL e as AMSL já vêm convertidas contra o MEF: 5.1.1, pedido do
Duarte a 18-nov-2026; desde a 5.1.2, também pedido do Duarte a 18-nov, a base
diz de onde vem — "(local)" se todos os blocos que a dão forem LCA, "(6000 ft
AMSL no GAMET, junto ao relevo)" se veio de uma base AMSL convertida, "(sem
referência no GAMET, lida como AGL)" se o texto não tinha AGL/AMSL —:
`info_base(região, r["blocos"])`, com `analisar_gamet` a devolver os blocos
que entraram nas regiões e `MetBlock.sem_ref` marcado pelo parser, fora da
igualdade; só texto, decisões iguais); desde a 5.1.5 (pedido do Duarte a
19-nov-2026, captura de "SIGMET U01 → NO-GO" sem mais nada) o motivo SIGMET diz
o que ele avisa — "SIGMET U01 — turbulência severa prevista, FL220–FL430,
desloca-se para E a 40 kt, a intensificar" (`descrever_sigmet`: fenómeno,
observado/previsto, níveis, MOV/STNR, INTSF/WKN/NC; o que não lê fica de fora)
e no quadro "U01 SEV TURB" (`_com_info_sigmet`, com o texto do SIGMET guardado
em `MetBlock.texto`, fora da igualdade; só referido no GAMET → "referido no
GAMET, sem o texto completo: conta em toda a área"); só texto, decisões
iguais; TURB/ICE MOD e o vento a 1000 ft das
estações dentro da zona entram como informativos; "Sem trovoada nem CB" quando
não há nenhum; `*` = só em parte da zona. `test_v51` verifica em todo o
arquivo (manual e `arquivo_hist`) e nos `GAMETS_VARIADOS` que o pior nível dos
motivos de cada região é exactamente a decisão dela e que não há motivos
desconhecidos — **um motivo novo em `decision()` tem de ser ensinado a
`classificar_motivo`**. O PDF segue a mesma organização: página 1 com o
veredicto, o mapa numerado e o quadro; página 2 (e seguintes) com cada zona
por extenso e o texto do GAMET; página 3 com a Secção II. A NiceGUI fica como
estava (decisão do Duarte a 17-nov-2026); `html_regiao`/`html_aerodromo`
continuam no motor para ela.

## Armadilhas conhecidas

**Streamlit e `st.button`** — devolve `True` só no ciclo imediatamente a
seguir ao clique. Widgets dentro de um `if st.button(...)` desaparecem
quando o utilizador interage com eles. Guarda o estado em
`st.session_state` (ver `_active_gamet_text`).

**Tiles do mapa** — usar `tiles="OpenStreetMap"`. Os alias de CartoDB do
Folium levam a serviços que passaram a exigir API key e o mapa aparece com
marca de água "API KEY REQUIRED".

**folium 1.1** (7.8.1, captura do Duarte de 1-jan-2027) — desde o 1.1.0 o `setIcon`
dos marcadores não chega ao `streamlit-folium` (0.29.0): os números das zonas apareciam
como imagens partidas. `requirements.txt` fica em `folium<1.1`; só subir se o
`test_v781.py` passar com a versão nova. Uma biblioteca nova pode entrar na app
publicada sem nenhuma mudança nossa, porque os `requirements` só dão mínimos.

**Intersecções degeneradas** — podem produzir `GeometryCollection`, cujo
`.boundary` é `None`, fazendo o fenómeno desaparecer do `polygonize`.
`_clean_poly()` existe para isso e é chamada após cada intersecção.

**Dia sem mês** — o GAMET indica o dia mas não o mês. `_build_utc_date()`
procura o mês certo à volta da data actual; `replace(day=31)` rebentava
quando o mês corrente não tinha dia 31.

## Arquivo de GAMETs (1.6)

A app lê o arquivo do ramo `dados` por `raw.githubusercontent.com`
(`_ARQUIVO_BASE`; nunca pela API do GitHub, que tem limite de pedidos),
através de `dados/indice.json`, que `scripts/recolher_gamet.py`
(`construir_indice`) reconstrói das pastas no fim de cada volta.

- **Recurso:** quando o fetch do IPMA não traz GAMET (o IPMA retira o
  anterior ~45 min antes do novo), `gamet_de_recurso` carrega o último GAMET
  arquivado em vigor — confirmado pela validade lida do próprio texto, não só
  pelo nome do ficheiro. SIGMETs = arquivo ∪ página do IPMA, se respondeu
  (`_IPMA_LAST["sem_gamet"]`). Corre no início de `# EXECUÇÃO`, porque o
  motor só está definido aí (flag `_tentar_recurso` + `st.rerun()`).
- **Consulta:** painel "📚 Arquivo de GAMETs". Um GAMET do arquivo usa os
  SIGMETs arquivados que se **sobrepõem à sua validade**
  (`boletins_do_periodo`; um SIGMET cancelado a meio conta).
- **Calendário (4.7, pedido do Duarte a 2-nov-2026):** escolhe-se o dia e
  depois o GAMET desse dia. A lógica está em funções puras na secção de rede
  (junto de `fetch_arquivo_indice`, porque o painel do Streamlit corre antes
  de o motor estar definido; testes com o fixture `net`):
  `arquivo_por_dia(indice)` → `{"AAAA-MM-DD": [{"entrada", "rotulo"}, …]}`
  por ordem cronológica — dia UTC do **início** da validade (2100/0300 fica no
  dia das 21Z), sem início o da recolha, sem data legível fica de fora;
  rótulos "09–15Z", "09–15Z AMD", "(2.ª emissão)" como até à 4.6, e
  "validade ilegível (recolhido às HH:MMZ)" —, `arquivo_dias_extremos` e
  `arquivo_dia_mais_proximo` (empate → o mais recente). NiceGUI: `ui.date`
  (QDate) com `options`/`events` = os dias do arquivo (formato `AAAA/MM/DD`),
  navegação limitada aos meses do arquivo, abre no dia mais recente, nomes em
  português; por baixo, um `ui.select` com os GAMETs do dia (o mais recente
  escolhido) e "Carregar e analisar" (fonte `arquivo_hist`, como antes; pelo
  `analisar_e_desenhar` da 4.6.1 — spinner, erro claro sem o briefing anterior —
  e depois volta ao topo).
  Streamlit: `st.date_input` com min/max do arquivo (estado em
  `session_state["_arquivo_dia"]`); dia sem GAMETs → "Não há GAMETs
  arquivados a …" com o dia mais próximo e um botão para lá ir (callback);
  depois o selectbox do dia (mais recente primeiro, como antes). O motor de
  decisão não muda.
- **Origem do GAMET** em `st.session_state["gamet_fonte"]`: `ipma`,
  `arquivo_recurso`, `arquivo_hist`. (O "Histórico de GAMETs analisados" da
  sessão foi retirado na 2.1 — para GAMETs antigos há o arquivo.)
  Só `ipma` e `arquivo_recurso` usam os SIGMETs de agora; texto editado ou
  colado é sempre "manual" (só conta o `SIGMET APPLICABLE` do texto).

## Teste contínuo com GAMETs reais

Ramos: `main` tem o código (é o que o Streamlit Cloud publica); `dados` tem
os GAMETs recolhidos (`gamets/AAAA/MM/`) e os relatórios (`relatorios/`).
Ficam separados para que cada recolha não reinicie a app publicada.

- `scripts/recolha_casa.sh` — a recolha em casa (uma volta; cron de 15 em 15 min),
  ver `docs/recolha-em-casa.md` (7.8).
- `.github/workflows/recolha-gamet.yml` — GitHub Actions, **em cadeia**:
  cada execução fica ligada ~5h30, recolhe de 15 em 15 minutos e, no fim,
  lança a seguinte (`gh workflow run` com o GITHUB_TOKEN). O `schedule`
  (:23 e :53) é só rede de segurança — o agendamento do GitHub não é fiável
  (a 15-out-2026 esteve 7 h sem correr). O grupo de concorrência impede
  recolhas em paralelo. Para testar sem encadear: `encadear=false` e
  `duracao_min` curto. Cada volta corre `scripts/recolher_gamet.py`, que usa o MESMO código de recolha da
  app, e guarda cada GAMET distinto no ramo `dados` (inclui AMD/COR).
  Guarda também os SIGMET/AIRMET LPPC em `sigmets/AAAA/MM/` (blocos com
  formato inesperado vão para `sigmets/desconhecidos/`). Falhas de recolha
  ficam em `gamets/falhas.log`. Correr à mão com "guardar_pagina" guarda a
  página do IPMA tal como vem, em `paginas/`, para diagnóstico.
- `scripts/analisar.py` — passa os GAMETs pela app e assinala: excepções,
  GAMET ilegível, **campos com conteúdo que não geraram fenómeno**,
  palavras fora do vocabulário e discrepâncias com o oráculo. Uso:
  `python scripts/analisar.py --dir dados/gamets --desde 24`.
- `scripts/comparar_piloto.py` — compara ponto a ponto a tabela do agente
  `piloto` com a app. Uso: `python scripts/comparar_piloto.py GAMET.txt
  PILOTO.md [GAMET2.txt PILOTO2.md …]` (ou `-` para ler o piloto do stdin;
  `--app` para outro motor). Compara duas colunas da tabela do piloto: a
  "Decisão" (pior caso do período) e, desde 14-dez-2026 (pedido do Duarte,
  g.4 do W50; GAMET real 120900/121500, em que a 7.4.2 dava no NE «Resto do
  período» MARGINAL em vez de NO-GO com o pior caso igual), a "Fim do período"
  (também "Fim", "Resto", "Última hora"…), contra o que a app mostra às fim da
  validade − 1 min: `analisar_gamet(texto, "manual", agora=fim − 1 min)` e,
  no ponto, `resto_par(r, ponto=…)` se for menos severo do que a principal (é
  quando `html_resto` o mostra), senão a principal. Havendo resto, os
  motivos mostrados são os da região do resto, também com a decisão igual (7.6.1;
  até aí vinham os do pior caso, ex.: TURB SEV 09/11 no 200900). Secção própria "Fim do
  período" com as duas listas e "Concordam no fim do período: n/52". Saída 0
  = concordam nos 52 pontos nas duas colunas, 1 = diferenças em qualquer uma,
  2 = tabela com problemas (também decisão do fim ilegível/em falta) ou **sem
  a coluna «Fim do período»** (compara só a principal e diz "não comparada":
  resposta incompleta, a tarefa diária relança o piloto).
- Relatórios diários em `relatorios/AAAA-MM-DD.md` e resumo mensal em
  `relatorios/resumo-AAAA-MM.md` (ramo `dados`). Sem data de fim.

## Relatório diário com agentes

Tarefa agendada às 08:00 (Lisboa). Cadeia:

1. `scripts/analisar.py` — leitura pelo parser (determinística, não é agente).
2. `piloto` × N — um por GAMET das últimas 24 h, em paralelo, **às cegas**: só o
   texto do GAMET e `docs/regras-piloto.md`. Lançam-se com o tipo de agente
   **`Explore`** (não recebe este ficheiro no contexto; verificado a
   21-dez-2026), com o corpo de `.claude/agents/piloto.md` como instruções, o
   caminho de `docs/regras-piloto.md` e o do ficheiro do GAMET. O tipo `piloto`
   traz o `CLAUDE.md` no contexto: só como recurso.
3. `scripts/comparar_piloto.py` — lê a tabela de cada piloto e a decisão da
   app (só o texto do GAMET, modo manual) e lista os pontos em que diferem,
   na decisão principal e na do **fim do período** (o «Resto do período» às
   fim − 1 min; desde 14-dez-2026, g.4 do W50) (determinístico; recomendação
   g.4 da W46). Tabela com pontos em falta, repetidos, desconhecidos, decisão
   ilegível (em qualquer das colunas) ou sem a coluna «Fim do período» →
   código 2, e a comparação não se dá por boa (relançar o piloto). Uma
   diferença "app mais severa" no fim do período por um bloco de janela
   ambígua é conservadora por desenho, não erro do piloto. `comparador` — só classifica as
   diferenças que o script listou (já não as conta).
4. Para cada erro do parser confirmado: `editor` (ramo `proposta/...` com
   teste do GAMET real) → PR → check "Testes" (GitHub Actions) →
   `revisor` (independente; inclui `scripts/comparar_versoes.py` sobre todo o
   arquivo, que lista as decisões que ficam MAIS PERMISSIVAS; com `--indice`
   inclui os SIGMETs arquivados).
5. Relatório e mensagem ao Duarte.

**Merge automático (decisão do Duarte, 17-out-2026):** um PR entra no
`main` sem intervenção quando o check "Testes" está verde **e** o revisor
diz APROVADO. **Na dúvida, não entra**: fica aberto com "[Precisa do
Duarte]" no título e a dúvida explicada na mensagem. É dúvida, sempre:
mudança de limiares/regras de decisão; decisão mais permissiva que o
revisor não consiga provar; leitura ambígua do GAMET; piloto e parser
discordarem sem se saber quem tem razão; qualquer funcionalidade nova
(não correcção).

**Excepção para erros CRÍTICOS (decisão do Duarte, 19-out-2026):** quando
um erro optimista confirmado só se corrige escolhendo entre duas ou mais
leituras (caso do PR #14: base sem referência como AGL ou AMSL), entra
sozinha a variante **mais conservadora**, desde que: check "Testes" verde;
revisor APROVADO para essa variante; a comparação de versões dá **0
decisões mais permissivas** (só mais severas); e não mexe em limiares. O
PR leva "[Entrou — escolha a confirmar]" no título e a escolha vai na
mensagem ao Duarte, que pode trocar de leitura depois. Fora disto, a regra
"na dúvida, não entra" mantém-se.

**Revisor obrigatório nos PRs de regras (decisão do Duarte, 16-nov-2026):**
um PR que mexa em regras de decisão ou limiares (tabela "Regras de decisão",
`decision()`, constantes de VIS/base/TS, leitura que muda decisões) só entra
no `main` com o veredicto do agente `revisor` escrito **no próprio PR**
(comentário com APROVADO/DÚVIDA/REJEITADO, suite e comparação de versões com
e sem `--indice`) — **também quando é o Duarte a fazer o merge**. O revisor
verifica que a implementação faz exactamente o que foi pedido e nada mais,
e lista todas as decisões mais permissivas com a prova. Sem esse comentário,
o PR não está pronto para merge. Caso que levou a esta regra: o #49 (5.0,
limiares do AIP) entrou a 16-nov sem veredicto; a revisão foi feita depois
do merge (APROVADO, 0 mais permissivas).
