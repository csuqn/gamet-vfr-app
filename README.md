# LPPC GAMET – Motor Cartográfico

**Briefing meteorológico VFR para Portugal Continental, a partir do GAMET.**

### 👉 [Abrir a app](https://gamet-vfr-app-bxdwwklaarl2kdpiprmhu5.streamlit.app/)

<sub>Versão de reserva, com o mesmo motor: [NiceGUI](https://gamet-vfr-app.onrender.com/)
(se estiver parada há mais de 15 minutos, a primeira abertura demora cerca de
1 minuto — plano gratuito do Render).</sub>

Uma app web que lê o GAMET da FIR de Lisboa, percebe o que ele diz e onde, e
mostra num mapa onde se pode voar em VFR (**GO**), onde se pode voar abaixo de
um tecto (**GO COND.**, a azul), onde é preciso cautela (**MARGINAL**) e onde não
se deve voar (**NO-GO**), zona a zona e aeródromo a aeródromo. Pensada para pilotos de ultraleves e de aviação geral em VFR.

> ⚠️ **Ferramenta de apoio à decisão, não de decisão.** Não substitui o
> briefing oficial nem a leitura do GAMET, METAR, TAF e SIGMET pelo próprio
> piloto. Uma previsão pode falhar, e a app pode ter erros. A responsabilidade
> da decisão de voo é sempre do piloto em comando.

---

## Índice

1. [O problema que resolve](#1-o-problema-que-resolve)
2. [O que é um GAMET](#2-o-que-é-um-gamet)
3. [Como usar a app](#3-como-usar-a-app)
4. [Como ler o briefing](#4-como-ler-o-briefing)
5. [Exemplo real](#5-exemplo-real)
6. [Como a app decide](#6-como-a-app-decide)
7. [Como a app desenha as zonas](#7-como-a-app-desenha-as-zonas)
8. [Limitações conhecidas](#8-limitações-conhecidas)
9. [Fontes dos dados](#9-fontes-dos-dados)
10. [Qualidade e testes](#10-qualidade-e-testes)
11. [Para programadores](#11-para-programadores)
12. [Perguntas frequentes](#12-perguntas-frequentes)

---

## 1. O problema que resolve

O GAMET é a previsão oficial para voos a baixa altitude, mas é escrito num
código compacto, pensado para meteorologistas e controladores:

```
SFC VIS:N OF N3840 MAR AND COT LCA 0200-5000M FG/BR
SIG CLD:N OF N3840 MAR AND COT LCA BKN 002-008/012HFT AGL
```

Para saber se se pode voar de Alqueidão para Évora é preciso descodificar cada
campo, imaginar no mapa onde fica "a norte de 38°40'", perceber se "MAR AND
COT" inclui a rota, e cruzar tudo com os mínimos VFR. É lento e fácil de
errar, sobretudo quando o GAMET tem vários fenómenos sobrepostos.

A app faz esse trabalho: lê o texto, desenha cada fenómeno na sua área real e
dá uma decisão clara para cada zona, sem perder o detalhe de **porquê**.

## 2. O que é um GAMET

O GAMET (*GAMET Area Forecast*) é emitido pelo IPMA para a área continental da
FIR de Lisboa, abaixo do FL150, a cada 6 horas (períodos de validade 03–09,
09–15, 15–21 e 21–03 UTC, com emendas `AMD` quando a previsão muda). Tem duas
secções:

- **Secção I — fenómenos significativos:** visibilidade à superfície
  (`SFC VIS`), nuvens significativas (`SIG CLD`), trovoada e tempo severo
  (`SIGWX`), turbulência (`TURB`), gelo (`ICE`), onda de montanha (`MTW`),
  vento generalizado à superfície (`SFC WSPD` ou `SFC WIND`), montanhas obscurecidas
  (`MT OBSC`), cinzas vulcânicas (`VA`) e os SIGMET aplicáveis.
- **Secção II — informação geral:** sistemas de pressão, nebulosidade,
  vento e temperatura por níveis em seis estações, nível de congelação
  (`FZLVL`) e QNH mínimo.

Cada fenómeno pode vir limitado no espaço (`N OF N3840`, `BTN N3900 AND
N4130`, `E OF W00800`, `N OF LINE N3800 W01000 - N4000 W00630` = a norte da
linha entre esses pontos), à superfície (`MAR` mar, `LAN` terra, `COT` costa), no
tempo (`11/15` = só das 11 às 15 UTC) e na extensão (`ISOL`, `OCNL`, `FRQ`,
`LCA` = localmente).

## 3. Como usar a app

1. **Abre a [app](https://gamet-vfr-app.onrender.com/).** O GAMET em vigor é carregado do IPMA e analisado logo — o briefing aparece no topo.
   - A app foi desenhada primeiro para o telemóvel (tema escuro, que se lê
     bem ao sol); no computador o mapa e o quadro ocupam a largura do ecrã.
   - Se o IPMA não responder, a app explica o que falhou. Podes colar o GAMET
     à mão na caixa de texto (no fundo da página), ou indicar um endereço
     alternativo no painel "📡 Ligação ao IPMA".
   - O botão **🔄 Recarregar do IPMA** vai ao site do IPMA buscar a versão mais recente (ao abrir, a app usa o último GAMET recolhido).
   - **Entre GAMETs:** o IPMA retira o GAMET anterior cerca de 45 minutos
     antes de publicar o novo. Nesse intervalo a app carrega o último GAMET
     do arquivo que ainda está em vigor, com um aviso bem visível, e os
     SIGMETs em vigor (da página do IPMA e do arquivo).
2. **Lê o resultado**, de cima para baixo:
   - faixa com a validade, o tempo que falta para expirar e o estado dos
     SIGMETs (`NIL`, `ACTIVO` ou `N/VERIF.` quando não foi possível verificar);
   - veredicto global (ex.: "NO-GO em 11% da FIR"), com o porquê numa frase e
     uma barra das três decisões; logo a seguir, os avisos que não podem
     passar despercebidos (SIGMET, texto ilegível, GAMET fora da validade);
   - o teu aeródromo, numa linha (decisão e zona);
   - o **mapa**, com as zonas numeradas de norte para sul, e os botões
     ZONA 1, 2, 3…;
   - o painel da zona escolhida e o quadro "Porquê · por fenómeno e zona";
   - "A ter em conta": os outros avisos, um por linha, com o texto completo a
     um toque;
   - em separadores, o vento e temperatura, a Secção II, o texto do GAMET e a
     legenda; e o PDF.
3. **🔍 Analisar GAMET** (no fundo) só é preciso se colares ou editares o texto.

A app também funciona sem internet, com o GAMET colado à mão.

**📚 Arquivo de GAMETs.** No painel com esse nome podes abrir qualquer GAMET
recolhido desde 14/10/2026 e analisá-lo como se fosse o actual: escolhe o dia
num calendário (só os dias com GAMETs estão marcados e se podem escolher; o
dia é o do início da validade, em UTC — o GAMET das 21Z fica no dia em que
começa), depois o GAMET desse dia, e carrega em "Carregar e analisar". É analisado com os SIGMETs que estiveram em vigor durante a
sua validade — nunca com os de agora — e aparece sempre com o aviso "GAMET
DO ARQUIVO — não é o GAMET actual". Serve para rever situações passadas,
não para planear um voo.

## 4. Como ler o briefing

**Avisos.** Os mais importantes ficam abertos logo a seguir ao veredicto;
os outros estão em "A ter em conta", com um título curto e uma etiqueta —
*verificar*, *informativo* ou *conta para a decisão* — e o texto completo a um
toque.
- 🚨 **SIGMET:** NO-GO na área do SIGMET, com 10 NM de margem (e estendida
  na direcção do movimento, se o SIGMET se desloca). Se a área não for legível,
  ou se o GAMET só indicar o identificador do SIGMET sem o texto completo estar
  disponível, NO-GO em toda a área. Um SIGMET referido pelo GAMET que já
  expirou ou foi cancelado deixa de contar (com aviso). Um SIGMET só de
  turbulência, gelo ou onda de montanha severos, todo acima do FL195, é só
  informativo (a faixa diz `ACIMA FL195`). Lê sempre o SIGMET completo.
- ⚠️ **AIRMET:** desde a 4.0 entra na decisão com as mesmas regras do GAMET
  (visibilidade, base, trovoada/CB, onda de montanha, montanhas obscurecidas,
  vento), só na área do AIRMET (sem margem). O aviso diz o que a app leu de
  cada AIRMET e o efeito; os motivos das zonas dizem "AIRMET n — …". Um AIRMET
  que a app não consiga ler dá MARGINAL na sua área, com aviso.
- ⚠️ **Nenhum campo reconhecido:** a app não percebeu o texto. Isto **não**
  significa que o tempo está calmo; confirma o GAMET.
- 💨 **Vento forte a 1000 ft AGL** (20 kt ou mais numa estação): aviso
  informativo, para confirmares os limites de vento cruzado da tua aeronave.
- ⏳ **GAMET a expirar ou fora de validade:** espera pelo próximo, ou confirma
  que estás a ver o actual.

**✈️ O meu aeródromo.** Escolhe um aeródromo ou pista de ultraleves (52
pontos, com coordenadas oficiais do eVFR) e vês logo, numa linha, a decisão
nesse local e a zona onde fica. A app lembra-se do último que escolheste e
abre o briefing nessa zona.

**🗺️ Mapa e zonas.** O mapa vem logo a seguir, com as zonas a verde, azul, âmbar e
vermelho e um número em cada uma — a zona 1 é a mais a norte. Os botões ZONA
1, 2, 3… por baixo escolhem a zona (a escolhida fica com contorno branco);
também se pode tocar na zona, ou no número dela, no próprio mapa. O
painel da zona diz a decisão, a percentagem da FIR, os motivos por extenso
(ex.: "Base das nuvens 200–800 ft AGL (local) — abaixo de 500 ft → NO-GO": o
intervalo escrito no GAMET, com a decisão pela mais baixa; a
base diz também quando vem de um valor AMSL convertido contra o relevo, ou
quando o GAMET não indicava AGL/AMSL), o alcance
restrito (ex.: "só sobre o mar", "apenas 11–15Z — já terminou") e os
aeródromos que lá caem.

**📊 Porquê · por fenómeno e zona.** Um quadro com uma linha por fenómeno
(base, visibilidade, trovoada, CB, turbulência, gelo, vento…) e uma coluna por
zona. Vermelho: dá NO-GO; amarelo: dá MARGINAL; azul: dá GO COND. (abaixo do
tecto); cinzento: só informativo (ex.:
turbulência ou gelo moderados, vento a 1000 ft, precipitação, uma base de
1000 ft ou mais). A precipitação escrita na visibilidade (chuva, chuvisco,
aguaceiros, granizo pequeno) aparece a cinzento, e com chuva forte ou
aguaceiros vem a nota "pistas de terra podem estar encharcadas — confirmar o
estado da pista". Só aparecem os fenómenos que
existem neste GAMET; `*` quer dizer "só em parte da zona".

**🌡️ Secção II e Vento/Temp** (separadores). Nível de congelação mínimo, QNH
mínimo e tabela de vento e temperatura por níveis nas seis estações (Bragança, Porto, Viseu, Lisboa,
Évora e Faro).

**📄 PDF.** A mesma organização do ecrã: na 1.ª página o veredicto, o mapa
com as zonas numeradas e o quadro por fenómeno; na 2.ª, cada zona por extenso
e o texto original do GAMET; na 3.ª, a Secção II. Para guardar ou imprimir.

## 5. Exemplo real

GAMET de 14/10/2026, válido das 15 às 21 UTC:

```
SFC VIS:N OF N3840 MAR AND COT LCA 0200-5000M FG/BR
SIG CLD:N OF N3840 MAR AND COT LCA BKN 002-008/012HFT AGL
TURB:S OF N3700 LCA MOD SFC/FL040
SIGMET APPLICABLE: AT TIME OF ISSUE NIL
```

Em linguagem corrente: nevoeiro e neblina, localmente com visibilidade até
200 m, e nuvens com base entre 200 e 800 ft, a norte de 38°40' (latitude de
Lisboa), mas só sobre o mar e a faixa costeira; turbulência moderada no
Algarve.

O que a app mostra:
- **NO-GO** no mar e na faixa costeira a norte de 38°40' (cerca de 11% da
  área): base das nuvens a 200 ft, abaixo do mínimo de 500 ft.
- **GO** no resto do país. A turbulência moderada no Algarve aparece como
  informação, porque não altera a decisão.

## 6. Como a app decide

Em cada zona, a app aplica estas regras. Fica a pior decisão que se aplicar.

| Condição | Decisão | Porquê |
|---|---|---|
| Visibilidade < 1500 m | NO-GO | Abaixo de qualquer mínimo VFR, mesmo reduzido |
| Visibilidade < 1500 m, mas local (`LCA`) | MARGINAL | Pode ser contornável |
| Visibilidade < 5000 m | MARGINAL | Abaixo do mínimo VMC do SERA no espaço G (5 km); a redução a 1500 m não está publicada no AIP |
| Base das nuvens < 500 ft AGL | NO-GO | Não dá para cumprir a altura mínima de 500 ft (AIP, ENR 1.2) e ficar livre de nuvens |
| Base das nuvens < 1000 ft AGL | MARGINAL | Margem reduzida (GAFOR: MIKE) |
| Trovoada isolada (`ISOL TS`) | MARGINAL | Contornável com cuidado |
| Trovoada ocasional, frequente ou embebida | NO-GO | Não contornável em segurança |
| Cumulonimbos isolados em `SIG CLD` (`ISOL CB`) | MARGINAL | Mesmo sem trovoada no `SIGWX`; `TCU` sozinho não conta |
| Cumulonimbos embebidos, ocasionais, frequentes ou sem qualificador | NO-GO | Escondidos ou difíceis de contornar |
| Turbulência ou gelo **severos** | NO-GO | A maioria dos ultraleves não tem margem estrutural nem degelo |
| Turbulência, gelo ou onda de montanha severos **só a partir do FL100** (GAMET `ABV FL100`, ou SIGMET `FL120/210`) | GO COND. (desde a 7.0) | GO abaixo de um tecto 1000 ft abaixo do limite ("GO abaixo do FL110"): o voo VFR baixo não chega lá |
| Turbulência ou gelo moderados | informativo | Mostrado, mas não muda a decisão |
| Precipitação (`RA`, `DZ`, `SHRA`, `GS`…) | informativo (desde a 7.2) | Conta a visibilidade da mesma linha; com chuva forte ou aguaceiros, a nota sobre as pistas de terra |
| Onda de montanha (`MTW`) severa | NO-GO | Risco severo |
| Onda de montanha (`MTW`) moderada | MARGINAL | Descendentes junto ao relevo que podem exceder a razão de subida de uma aeronave com pouca potência |
| Vento generalizado à superfície (`SFC WSPD` / `SFC WIND`) ≥ 30 kt | NO-GO | Fora dos limites de qualquer ultraleve |
| Linha de borrasca, chuva ou chuvisco que gela, tempestade de poeira ou areia, granizo, nuvem funil (`SQL`, `FZRA`, `FZDZ`, `DS`, `SS`, `GR`, `FC`) | NO-GO | Fenómenos severos |
| Montanhas obscurecidas (`MT OBSC`) | NO-GO | Risco de voo controlado contra o terreno |
| Cinzas vulcânicas (`VA`) | NO-GO | — |
| AIRMET em vigor | As regras acima, na área do AIRMET (sem margem, estendida pelo movimento) | Área ilegível → toda a FIR; fenómeno ilegível → MARGINAL, com aviso |
| SIGMET em vigor | NO-GO na área do SIGMET + 10 NM (estendida pelo movimento) | O SIGMET completo do IPMA traz a área (polígono, círculo ou qualificadores). Sem área legível, ou só com o identificador no GAMET: NO-GO em toda a área |
| SIGMET só de turbulência, gelo ou onda de montanha severos, todo acima do FL195 (ex.: `FL220/430`) | informativo | O VFR não se faz acima do FL195 (SERA.5005). Mostrado na zona e nos avisos, mas não muda a decisão. Na dúvida (outro nível, outro fenómeno, níveis por ler), conta como qualquer SIGMET |

**Princípios por trás das regras**
- **Na dúvida, a leitura conservadora.** Errar para o lado pessimista é
  incómodo; errar para o lado optimista é perigoso. Quando há vários valores
  numa zona, conta o pior (visibilidade e base mínimas).
- **Montanha acima de um nível** (`SFC VIS:… MT ABV 035HFT AMSL 0200-5000M SN`,
  desde a 7.1, só na visibilidade): o valor que vem depois conta só nas quadrículas de relevo (MEF) com
  3500 ft ou mais — junto às serras, não necessariamente na pista —, e a app
  avisa-o com os aeródromos abrangidos. Desde a 7.6, com o `MT ABV` logo a
  seguir à área (`N OF N3900 MT ABV 050HFT AMSL LCA BKN 002-008/010HFT AGL`), na
  visibilidade e nas nuvens, a linha inteira conta só nas quadrículas dessa área
  com relevo a esse nível ou mais, com o aviso sempre aberto.
- **Bases em AMSL** são convertidas para AGL contra a **elevação máxima** do
  terreno na zona (MEF do SkyDemon por quadrícula de 1° × 30'), ou seja, a
  pior situação que se encontra lá.
- **Falhar em voz alta.** Se a app não perceber o texto, avisa. Nunca mostra
  um GO silencioso. Desde a 3.9, uma parte da Secção I que a app não consegue
  ler (ex.: gralha do IPMA numa base de nuvem) aparece no briefing como
  "Campo não interpretado" — e não entra na decisão.
- **Sem IA.** A app usa regras fixas e expressões regulares. O mesmo GAMET dá
  sempre o mesmo resultado, e um erro é sempre localizável e corrigível.

## 7. Como a app desenha as zonas

Não há sectores fixos. Cada fenómeno do GAMET é desenhado na sua área exacta:

1. A área do GAMET, isto é, os limites oficiais da FIR abaixo do FL245, com a
   fronteira terrestre e a linha de costa.
2. Cada qualificador corta essa área: `N OF N3840` fica com a parte a norte de
   38°40'; `MAR` só com o mar; `COT` com uma faixa de 10 km para cada lado da
   costa.
3. Todos os fenómenos são sobrepostos, e o mapa fica dividido nas zonas onde a
   combinação é a mesma.
4. Em cada zona é aplicada a tabela de decisão; zonas vizinhas com o mesmo
   resultado e os mesmos motivos são juntas.

Assim, um nevoeiro no Minho não põe Bragança em NO-GO, e uma trovoada no
Algarve não afecta Lisboa.

## 8. Limitações conhecidas

- **SIGMETs:** a app lê os que estão em vigor na página do IPMA no momento
  em que o GAMET é carregado (e indica a hora da verificação). Um SIGMET que
  saia depois disso só aparece ao carregares de novo. Com um GAMET colado à
  mão, só conta o campo `SIGMET APPLICABLE` do próprio GAMET.
- **Arquivo:** é recolhido de 15 em 15 minutos, por isso um GAMET ou SIGMET
  que tenha estado publicado menos tempo do que isso pode faltar. No recurso
  entre GAMETs, um SIGMET emitido há menos de 15 minutos só aparece se a
  página do IPMA o mostrar.
- **AIRMETs** (desde a 4.0) entram na decisão, como os SIGMETs só quando o
  GAMET vem do IPMA ou do arquivo. Os níveis (`FL015`) não restringem a
  decisão.
- **Janelas horárias** (`11/15`) são anotadas, com indicação de se já
  começaram ou terminaram, mas não mudam a decisão: a previsão pode
  atrasar-se ou antecipar-se. Desde a 4.2, quando uma janela já terminou e
  isso muda a decisão, o veredicto, os cartões e o aeródromo mostram também,
  numa linha secundária, a decisão do **resto do período** (ex.: "Resto do
  período (12–15Z): GO · pior do período: MARGINAL"). A decisão principal
  continua a ser a pior de todo o período. Desde a 7.5, na área de um texto
  que a app não conseguiu ler ("Campo não interpretado"; em toda a FIR se a
  área também não se ler), o resto do período e a linha do tempo da zona
  ficam iguais ao pior caso.
- **Os limiares de decisão** foram definidos pelo autor para ultraleves e
  aviação geral VFR; não são uma norma oficial.
- **Áreas do GAMET que a app não sabe ler com segurança** (diagonais como
  `NW OF W00800` ou `NE OF LINE …`, coordenadas só com graus como `N38`, uma
  linha quase paralela à direcção indicada, ou uma linha com `EXC`/`OR`) são
  aplicadas a **toda a FIR**, com um aviso "Área não reconhecida".
- **Coordenadas com algarismos a mais** (gralha do IPMA, ex.: `N OF N39300`) são
  lidas pelos primeiros algarismos (N3930), sempre com um aviso para confirmar.
  Se essa leitura não for possível ou não der nenhuma área, o fenómeno conta em
  toda a FIR. O mesmo para minutos que não existem (`S OF N3390`), desde a 7.6.1.
- **Estuários** (Tejo, Minho) contam como terra para efeitos de `MAR`/`LAN`.
- **A faixa costeira** (`COT`) usa 10 km para cada lado da costa; a OACI não
  fixa uma largura.
- **O GAMET é uma previsão.** A app pode descodificá-lo na perfeição e o
  tempo real ser diferente.

## 9. Fontes dos dados

| Dado | Fonte |
|---|---|
| GAMET e SIGMET | IPMA — Self-Briefing |
| Limites da área do GAMET | eAIP Portugal, ENR 2.1 — sectores inferiores da FIR (SFC–FL245) |
| Fronteira terrestre | Natural Earth 1:10m, forçada a passar pelos pontos de fronteira do ENR 2.1 |
| Linha de costa | NAV Portugal |
| Aeródromos e pistas de ultraleves | eVFR da NAV Portugal (AD 2.2 e AD 4.2) |
| Relevo (MEF) | SkyDemon |
| Mapa de fundo | OpenStreetMap |

## 10. Qualidade e testes

- **3416 testes automáticos** cobrem a leitura do texto, a geometria, as
  decisões, os dados aeronáuticos e a app completa. Cada erro alguma vez
  encontrado tem um teste que impede que volte a aparecer.
- **Verificação cruzada:** em centenas de GAMETs gerados, a decisão de cada
  zona é comparada com um cálculo feito directamente ponto a ponto, em cada
  aeródromo.
- **Teste contínuo com boletins reais:** desde Outubro de 2026, os GAMETs e
  SIGMETs do IPMA são recolhidos de 15 em 15 minutos pelo GitHub Actions e
  analisados todos os dias (um script automático e uma revisão manual). Os
  boletins e os relatórios diários estão no ramo [`dados`](../../tree/dados).
- **Nenhuma alteração entra sem aprovação:** qualquer correcção é proposta
  como *pull request*, com o boletim real que expôs o problema, e só é
  aplicada depois de aprovada pelo autor.

## 11. Para programadores

```bash
pip install -r requirements.txt -r requirements-dev.txt
streamlit run app.py               # a app principal (Streamlit)
cd nicegui_app && python main.py   # a versão de reserva (NiceGUI), http://localhost:8080
python3 -m pytest                  # os testes (3416)
```

| Ficheiro / pasta | Conteúdo |
|---|---|
| `app.py` | O motor (recolha, leitura, geometria, decisão, análise, PDF) e a interface principal (Streamlit) |
| `nicegui_app/` | A interface de reserva (NiceGUI, publicada no Render); usa o motor do `app.py` |
| `tests/` | Testes automáticos |
| `docs/regras-piloto.md` | As regras de decisão em linguagem de piloto, os 52 pontos e o relevo (o que os agentes `piloto` lêem) |
| `scripts/recolher_gamet.py` | Recolha de GAMETs e SIGMETs (GitHub Actions) |
| `scripts/analisar.py` | Análise automática de boletins reais |
| `.github/workflows/` | Recolha contínua, de 15 em 15 minutos |
| `CLAUDE.md` | Notas técnicas: arquitectura, princípios, armadilhas conhecidas |
| ramo `dados` | Boletins recolhidos, `indice.json` (lido pela app) e relatórios diários |

## 12. Perguntas frequentes

**A app diz GO. Posso voar?**
Não só por isso. GO significa que o GAMET não prevê nada que viole os mínimos
VFR nessa zona. Continuas a ter de ver METAR, TAF, SIGMET, NOTAM e as
condições reais, e de decidir tu.

**Porque é que a minha zona está NO-GO se o aviso é "local" (`LCA`)?**
Para a visibilidade, `LCA` baixa a decisão para MARGINAL. Para nuvens baixas e
trovoada não: uma base a 200 ft, mesmo local, pode fechar um vale ou uma
aproximação.

**Porque é que há turbulência no cartão mas a zona está GO?**
Turbulência e gelo moderados são mostrados como informação, mas não mudam a
decisão. Só os severos dão NO-GO.

**O que acontece se o IPMA mudar o site?**
A app tenta vários endereços conhecidos e explica o que falhou. Podes colar o
GAMET à mão ou indicar o novo endereço nas opções.
