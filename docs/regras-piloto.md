# Regras para o piloto

Tudo o que precisas para dizer, a partir do texto de um GAMET da FIR LPPC, qual
é a decisão VFR em cada aeródromo e pista.

## 1. Decisões

`GO` < `GO COND.` < `MARGINAL` < `NO-GO`. Em cada ponto conta **a pior** de
todas as condições que lá se aplicam. Com vários valores, conta o mais baixo:
`0400-5000M` → 400 m; `BKN 002-008/010HFT` → base 200 ft (`HFT` = centenas de
pés; o número depois de `/` é o topo).

Só a **Secção I** decide. A Secção II (nuvens, vento em altitude, isotérmica) é
informativa. Sem nada da tabela num ponto → `GO`.

| Condição | Decisão |
|---|---|
| VIS < 1500 m | NO-GO |
| VIS < 1500 m com `LCA` | MARGINAL |
| VIS < 5000 m (com ou sem `LCA`) | MARGINAL |
| Base das nuvens < 500 ft AGL (com ou sem `LCA`) | NO-GO |
| Base das nuvens < 1000 ft AGL (com ou sem `LCA`) | MARGINAL |
| TS `ISOL` | MARGINAL |
| TS `OCNL`, `FRQ`, `EMBD`, `ISOL/EMBD` ou sem qualificador | NO-GO |
| CB `ISOL` | MARGINAL |
| CB `OCNL`, `FRQ`, `EMBD`, `ISOL/EMBD` ou sem qualificador | NO-GO |
| TURB, ICE ou MTW severo (`SEV`, `MOD/SEV`, `HVY`) | NO-GO |
| TURB, ICE ou MTW severo só a partir do FL100 ou mais alto | GO COND. |
| TURB ou ICE `MOD` | GO |
| MTW `MOD` | MARGINAL |
| TURB, ICE ou MTW sem intensidade escrita, só com o nível | NO-GO |
| Vento à superfície ≥ 30 kt | NO-GO |
| SIGWX `SQL`, `FZRA`, `FZDZ`, `DS`, `SS`, `FC`, `TC` ou `GR` | NO-GO |
| `MT OBSC` | NO-GO |
| Cinzas vulcânicas (`VA`) | NO-GO |
| SIGMET em vigor | NO-GO |
| SIGMET só de TURB, ICE ou MTW severo, todo acima do FL195 | GO |
| SIGMET só de TURB, ICE ou MTW severo, com o limite inferior do FL100 ao FL195 | GO COND. |

Notas:

- **O `LCA` (localmente) só atenua a visibilidade.** Uma base baixa com `LCA` conta como
  qualquer outra: não se sabe onde é, pode ser em cima da pista.
- **Bases AGL e AMSL.** Uma base em SIG CLD sem referência é AGL. Uma base
  `AMSL` passa a AGL subtraindo o MEF da quadrícula do ponto (tabela 5; abaixo
  de zero conta como 0 ft).
- **`TCU` sozinho não conta**; `TCU/CB` é CB.
- **GO COND.** só quando o limite inferior está escrito (`ABV FL120`,
  `FL100/FL150`) e **todo** o fenómeno severo nesse ponto está a partir do FL100;
  se algum começa mais baixo, ou não se sabe onde começa, é NO-GO. O tecto é
  1000 ft abaixo do limite inferior: `ABV FL120` → "GO abaixo do FL110".
- **Sem intensidade escrita** (`TURB:N OF N4000 SFC/FL100`, sem `MOD` nem
  `SEV`): conta como severo, seja qual for o nível. Nunca é GO COND.
- **Vento com rajada:** conta o valor mais alto.
- **CB colado a outra nuvem.** Em SIG CLD, um CB escrito a seguir a uma camada
  de nuvens, sem área nem superfície própria imediatamente antes (`N OF N4000
  BKN 008/012HFT AGL ISOL TCU/CB 020/XXXHFT AGL`), vale em **toda a FIR e todo o
  período**, com a base escrita depois dele: o GAMET não diz onde ele está. Se
  tiver janela própria imediatamente antes (`15/18 ISOL TCU/CB`), toda a FIR mas
  só nessa janela. As outras nuvens da linha ficam na área delas.
- **`MT ABV nnnHFT AMSL` (montanhas acima de um nível).** O que vem depois conta
  só nas quadrículas com **MEF ≥ esse nível** (tabela 5; `045HFT` = 4500 ft),
  sem folga e na quadrícula inteira, dentro da área e da superfície da linha. Se
  vier logo a seguir à área, a linha inteira só conta aí. Se vier a meio, o que
  está antes vale em toda a área da linha, e o `LCA` de antes não passa para o
  que vem depois. O nível nunca é uma base de nuvem. Vale na visibilidade e nas
  nuvens.

**SIGMET e AIRMET:**

- **SIGMET:** conta na área dele alargada **10 NM** e estendida pelo movimento
  (`MOV`) até ao fim da validade. Sem área que se perceba, ou `ENTIRE FIR`:
  toda a FIR.
- **`SIGMET APPLICABLE` no GAMET** com um identificador (`U02`) e sem o texto do
  SIGMET → NO-GO em **toda a FIR**, nas duas decisões. `NIL` → nada.
- **AIRMET** em vigor: as mesmas regras da tabela, na área dele, sem margem,
  estendida pelo movimento. Um AIRMET severo de TURB, ICE ou MTW é sempre NO-GO.
  Fenómeno que não se perceba: MARGINAL.

## 2. Onde se aplica

- `N OF N4030` = a norte de 40°30'N; `E OF W00800` = a leste de 8°00'W; `BTN
  N3800 AND N3900` (ou com hífen) = entre os dois. `S BTN N3720 - N3800` = tudo
  a sul do limite mais a norte (o cardinal alarga a faixa nessa direcção).
- `N OF LINE N3800 W01000 - N4000 W00630` = o lado norte da linha, prolongada
  para lá dos dois pontos.
- **Vários qualificadores seguidos**, com ou sem `AND`, são uma só área: a
  **intersecção**. `N OF N4000 AND E OF W00800` = só o quadrante nordeste.
- **Superfície:** `LAN` = terra; `MAR` = mar; `COT` = faixa costeira, **10 km**
  para cada lado da costa. `MAR AND COT` = as duas juntas. A superfície recorta
  a área da linha: um ponto em terra a mais de 10 km da costa não está em `MAR
  AND COT`. Usa a coluna "Superfície" da tabela 4.
- **Sem área nenhuma** depois do nome do campo: toda a FIR.
- Um qualificador novo abre outra subentrada. Texto sem qualificador continua na
  área da subentrada em que está.
- Uma superfície a meio da linha (`LCA BKN 006/012HFT AGL MAR AND COT ISOL
  TCU/CB`) qualifica o que vem **depois** dela.
- Uma área que não se perceba, ou uma coordenada impossível: conta em toda a FIR,
  e di-lo nas dúvidas.
- As áreas do GAMET não têm margem.

## 3. Quando se aplica

- A janela `HH/HH` (horas UTC) vem **antes** da área ou do valor a que pertence
  e vale para essa subentrada: `09/12 N OF N4000 0800M FG 12/15 S OF N3900
  2000M BR` são duas subentradas, cada uma com as suas horas.
- `11/15 MAR AND COT …` a meio de uma linha abre uma subentrada nova: essa
  superfície em toda a FIR, nessas horas.
- Uma subentrada **sem janela** vale para **todo o período**, mesmo que a
  anterior tenha uma.

As duas decisões a dar:

- **Decisão** — o pior caso de todo o período de validade: contam todos os
  fenómenos, com ou sem janela.
- **Fim do período** — a decisão na última hora da validade. Uma janela ainda
  conta durante **1 h** depois de acabar (nevoeiro ou nuvem baixa que levantem
  tarde). Contam por isso os fenómenos sem janela e os das janelas que acabam a
  (fim − 1 h) ou depois.

## 4. Aeródromos e pistas

Latitude e longitude em graus decimais (oeste negativo) e em graus e minutos
arredondados. Junto a um limite, decide pelos graus decimais. MEF em pés, da
quadrícula do ponto.

| Nome | Indicativo | Lat | Lon | Graus e minutos | Superfície | MEF |
|---|---|---|---|---|---|---|
| Lisboa | LPPT | 38.7742 | -9.1342 | 38°46'N 009°08'W | LAN | 2100 |
| Porto | LPPR | 41.2356 | -8.6781 | 41°14'N 008°41'W | LAN + COT | 4400 |
| Faro | LPFR | 37.0144 | -7.9658 | 37°01'N 007°58'W | LAN + COT | 2300 |
| Beja | LPBJ | 38.0789 | -7.9325 | 38°05'N 007°56'W | LAN | 2400 |
| Cascais | LPCS | 38.7256 | -9.3553 | 38°44'N 009°21'W | LAN + COT | 2100 |
| Évora | LPEV | 38.5297 | -7.8919 | 38°32'N 007°54'W | LAN | 2500 |
| Vila Real | LPVR | 41.2756 | -7.7200 | 41°17'N 007°43'W | LAN | 5000 |
| Ponte de Sor | LPSO | 39.2117 | -8.0578 | 39°13'N 008°03'W | LAN | 2100 |
| Bragança | LPBG | 41.8567 | -6.7075 | 41°51'N 006°42'W | LAN | 5800 |
| Braga | LPBR | 41.5869 | -8.4450 | 41°35'N 008°27'W | LAN | 5400 |
| Castelo Branco | LPCB | 39.8483 | -7.4417 | 39°51'N 007°27'W | LAN | 3900 |
| Chaves | LPCH | 41.7219 | -7.4628 | 41°43'N 007°28'W | LAN | 5400 |
| Coimbra | LPCO | 40.1561 | -8.4692 | 40°09'N 008°28'W | LAN | 4400 |
| Ferreira do Alentejo | LPFA | 38.0392 | -8.1042 | 38°02'N 008°06'W | LAN | 2000 |
| Figueira dos Cavaleiros | LPFC | 38.0775 | -8.2358 | 38°05'N 008°14'W | LAN | 2000 |
| Espinho | LPIN | 40.9725 | -8.6450 | 40°58'N 008°39'W | LAN + COT | 4700 |
| Leiria | LPJF | 39.7822 | -8.8197 | 39°47'N 008°49'W | LAN | 3400 |
| Lousã | LPLZ | 40.1422 | -8.2400 | 40°09'N 008°14'W | LAN | 4400 |
| Mirandela | LPMI | 41.4703 | -7.2278 | 41°28'N 007°14'W | LAN | 5000 |
| Amendoeira - Montemor-o-Novo | LPMN | 38.7092 | -8.2753 | 38°43'N 008°17'W | LAN | 1800 |
| Mogadouro | LPMU | 41.3944 | -6.6844 | 41°24'N 006°41'W | LAN | 4200 |
| Portimão | LPPM | 37.1494 | -8.5839 | 37°09'N 008°35'W | LAN + COT | 3300 |
| Proença-a-Nova | LPPN | 39.7311 | -7.8747 | 39°44'N 007°52'W | LAN | 3900 |
| Santa Cruz | LPSC | 39.1236 | -9.3800 | 39°07'N 009°23'W | LAN + COT | 2500 |
| Seia | LPSE | 40.4533 | -7.6917 | 40°27'N 007°42'W | LAN | 6900 |
| Santarém | LPSR | 39.2086 | -8.6886 | 39°13'N 008°41'W | LAN | 2100 |
| Vilar de Luz/Maia | LPVL | 41.2792 | -8.5172 | 41°17'N 008°31'W | LAN | 4400 |
| Viseu | LPVZ | 40.7256 | -7.8892 | 40°44'N 007°53'W | LAN | 4900 |
| Alqueidão | LP48 | 39.0675 | -8.8061 | 39°04'N 008°48'W | LAN | 2100 |
| Atouguia da Baleia | LP49 | 39.3481 | -9.3200 | 39°21'N 009°19'W | LAN + COT | 2500 |
| Azambuja | LP50 | 39.0592 | -8.8264 | 39°04'N 008°50'W | LAN | 2100 |
| Beja UL | LP51 | 38.0603 | -7.8775 | 38°04'N 007°53'W | LAN | 2400 |
| Benavente | LP52 | 38.9133 | -8.7858 | 38°55'N 008°47'W | LAN | 1800 |
| Cabeceiras de Basto | LP53 | 41.5553 | -7.9878 | 41°33'N 007°59'W | LAN | 5400 |
| Campinho | LP54 | 38.3592 | -7.4658 | 38°22'N 007°28'W | LAN | 2400 |
| Cerval | LP55 | 41.9750 | -8.6733 | 41°58'N 008°40'W | LAN | 5400 |
| Herdade da Lameira | LP57 | 39.2778 | -7.7725 | 39°17'N 007°46'W | LAN | 3700 |
| Herdade da Zambujeira | LP58 | 37.6708 | -8.1239 | 37°40'N 008°07'W | LAN | 1600 |
| Lagos | LP59 | 37.1219 | -8.6789 | 37°07'N 008°41'W | LAN + COT | 3300 |
| Palma | LP61 | 38.5147 | -8.5761 | 38°31'N 008°35'W | LAN | 1800 |
| S. Miguel de Laúndos | LP62 | 41.4486 | -8.7086 | 41°27'N 008°43'W | LAN + COT | 4400 |
| Tojeira | LP63 | 38.8833 | -9.4275 | 38°53'N 009°26'W | LAN + COT | 2100 |
| Valdonas | LP64 | 39.5908 | -8.3714 | 39°35'N 008°22'W | LAN | 3400 |
| Cabeço da Vaca | LP66 | 40.3444 | -6.9800 | 40°21'N 006°59'W | LAN | 5700 |
| Herdade do Pontal - Pegões | LP68 | 38.7114 | -8.6100 | 38°43'N 008°37'W | LAN | 1800 |
| Casalinho Pombal | LP69 | 39.8864 | -8.6489 | 39°53'N 008°39'W | LAN | 3400 |
| Valadas - Ferreira do Zêzere | LP71 | 39.6819 | -8.2531 | 39°41'N 008°15'W | LAN | 3400 |
| Lezírias | LP75 | 38.9025 | -8.9369 | 38°54'N 008°56'W | LAN | 1800 |
| Casarão | LP76 | 40.5492 | -8.4061 | 40°33'N 008°24'W | LAN | 4700 |
| Alentejo Air Park | LP78 | 37.4656 | -8.7372 | 37°28'N 008°44'W | LAN + COT | 3300 |
| Faias | LP79 | 38.6878 | -8.7450 | 38°41'N 008°45'W | LAN | 1800 |
| Pias Longas | LP80 | 39.5978 | -8.5672 | 39°36'N 008°34'W | LAN | 3400 |

## 5. MEF por quadrícula (ft)

Quadrículas de 30' de latitude × 1° de longitude. O MEF é o ponto mais alto da
quadrícula (relevo e obstáculos), não a elevação da pista.

| Latitude (de – a) | 11–10°W | 10–9°W | 9–8°W | 8–7°W | 7–6°W |
|---|---|---|---|---|---|
| 42°00'–42°30'N | — | 600 | 4700 | 6200 | 7500 |
| 41°30'–42°00'N | — | 300 | 5400 | 5400 | 5800 |
| 41°00'–41°30'N | — | 300 | 4400 | 5000 | 4200 |
| 40°30'–41°00'N | — | 300 | 4700 | 4900 | 6000 |
| 40°00'–40°30'N | — | 300 | 4400 | 6900 | 5700 |
| 39°30'–40°00'N | — | 1000 | 3400 | 3900 | 3000 |
| 39°00'–39°30'N | — | 2500 | 2100 | 3700 | 3600 |
| 38°30'–39°00'N | — | 2100 | 1800 | 2500 | 3300 |
| 38°00'–38°30'N | — | 2000 | 2000 | 2400 | 3900 |
| 37°30'–38°00'N | 600 | 300 | 1600 | 2400 | 3400 |
| 37°00'–37°30'N | 600 | 400 | 3300 | 2300 | 1200 |
| 36°30'–37°00'N | 600 | 300 | 500 | 400 | 900 |
| 36°00'–36°30'N | 600 | 600 | 600 | 600 | — |
| 35°30'–36°00'N | 600 | 600 | 600 | 600 | — |
