# Relatório semanal — 2026-W52 (21 a 27 de dezembro de 2026)

Fontes: os relatórios diários de 21 a 28-dez, o histórico de `main` e de `dados`, os PRs #87 a #95 e os comentários neles, as execuções do workflow "Testes" e o relatório da W51.

Os números contam os **GAMETs recolhidos de 21 a 27-dez** (20). Os três últimos (270900, 271500, 272100) foram analisados hoje.

## a. Resumo executivo

- **A app leu bem tudo o que recebeu.** Parser e pilotos concordaram em **1040/1040** pontos no pior caso e em **1040/1040** no fim do período. É a sexta semana seguida sem diferenças no pior caso.
- **Foi uma semana fácil para o parser.** 15 dos 20 GAMETs tinham o mesmo desenho: nevoeiro e nuvem baixa num quadrante do nordeste. A concordância total prova menos do que parece.
- **O ponto fraco foi a recolha.** Desde 22-dez às 16:27Z o GitHub não consegue ligar ao IPMA. Faltam 8 GAMETs. Desde 25-dez, tudo o que chega ao arquivo vem da recolha em tua casa.
- **Houve um problema optimista, fora do parser:** a app dizia "SIGMET NIL" sem ter visto a página do IPMA. Foi corrigido na 7.6.4. Não conheço nenhum SIGMET que tenha escapado.
- **Entraram 9 PRs** (da 7.6 à 7.7), com 0 reversões e 0 decisões mais permissivas na decisão principal.
- **Recomendação principal:** pôr a recolha em casa a dar sinal de vida (g.2). A app depende só dela e, se parar, quase nada o mostra.

## b. Recolha

| Dia | GAMETs (AMD/COR) | SIGMET / AIRMET | Linhas no `falhas.log` | Das quais `ConnectTimeout` |
|---|---|---|---|---|
| 21-dez (seg) | 4 (0) | 3 / 0 | 29 | 20 |
| 22-dez (ter) | 3 (0) | 0 / 0 | 34 | 27 |
| 23-dez (qua) | **0** | 0 / 0 | 86 | 86 |
| 24-dez (qui) | **0** | 0 / 0 | 82 | 82 |
| 25-dez (sex) | 5 (0) | 0 / 0 | 82 | 82 |
| 26-dez (sáb) | 4 (0) | 1 / 2 | 82 | 82 |
| 27-dez (dom) | 4 (0) | 3 / 0 | 81 | 81 |
| **Total** | **20 (0)** | **7 / 2** | 476 | **460** |

- **Duas falhas de ligação.** A primeira durou das 15:20Z às 20:50Z de 21-dez e não perdeu nenhum GAMET. A segunda começou a 22-dez às 16:27Z e ainda dura: mais de 5 dias e meio, a mais longa desde o início do teste (as anteriores duraram cerca de 5 h 30).
- **Causa provável, não confirmada:** o IPMA recusa ou não encaminha as ligações vindas dos servidores do GitHub. A 23-dez abriste o site no browser e o GAMET estava lá. A troca de máquina (#91) não resolveu.
- **8 GAMETs em falta:** 222100, 230300, 230900, 231500, 232100, 240300, 240900 e 241500. Também qualquer AMD/COR e SIGMET/AIRMET entre 22-dez 16:27Z e 25-dez 00:04Z.
- **Recolha em casa:** grava desde 25-dez às 00:04Z. Desde então não falhou nenhum GAMET de rotina e apanhou 4 SIGMETs e 2 AIRMETs, quase sempre antes da hora de início.
- **Workflows:** "Recolha GAMET LPPC" activo e em cadeia (219 execuções na semana, porque desde o #91 cada uma acaba ao fim de duas voltas sem ligação). "Testes" com 21 execuções, 2 vermelhas, ambas no PR #95 antes de ser corrigido. O main esteve sempre verde.
- `sigmets/desconhecidos/` não existe.

## c. Qualidade da app

**Problemas da semana:**

| Data | Gravidade | Boletim | Causa | Estado |
|---|---|---|---|---|
| 21-dez (vinha da W51) | MENOR (app mais severa) | 200900 de 20-dez: `N OF N3900 MT ABV 050HFT AMSL …` | O `MT ABV` logo a seguir à área contava em toda a área | **Corrigido** na 7.6 (#87), com a tua opção A |
| 21-dez (vinha da W51) | MENOR (texto e diagnóstico); optimista em potência no `S OF N3390` | 191500 e outros | Aviso do SIGMET trocado, tabela do PDF, minutos impossíveis descartados em silêncio | **Corrigido** na 7.6.1 (#88) |
| 22-dez | Leitura a decidir | 211500 de 21-dez: `TURB:18/21 N OF N4000 LAN AND COT LCA SFC/FL100` | TURB sem intensidade: não gera fenómeno, só aviso | **À espera da tua decisão** (g.3) |
| 22-dez | MENOR (só texto) | — | O aviso do GAMET de recurso dava a razão errada | **Corrigido** na 7.6.3 (#90) |
| 25-dez | **CRÍTICO em potência** | GAMET vindo do arquivo | "SIGMET NIL" sem a página do IPMA ter sido vista | **Corrigido** na 7.6.4 (#93), com a tua opção |
| 27-dez | MENOR (só apresentação) | 270300: `S OF N4100T` | Gralha lida bem, mas sem aviso | **Corrigido** na 7.7 (#95), com a tua opção |

**Formatos novos do IPMA:**
- TURB sem intensidade — um só caso em 288 GAMETs do arquivo.
- `N4100T`, letra colada à coordenada — lido como N4100, agora com aviso.
- Topo truncado na Secção II (`012-025/03HFT`, 270300 e 270900) — sem efeito, conta a base.

**SIGMET e AIRMET — 9, todos tratados como mandam as regras:**

| Tipo | Nº | Boletins | Efeito |
|---|---|---|---|
| SIGMET, limite inferior FL100 a FL195 | 3 | U01, I01 e U02 de 21-dez | GO COND. na área |
| SIGMET, limite inferior acima do FL195 | 4 | U01 de 26-dez; U01, U02 e U03 de 27-dez | Informativo |
| AIRMET | 2 | 01 e 02 de 26-dez (nevoeiro e nuvem baixa no nordeste) | Regras normais na área, NO-GO |

- **Os AIRMETs mostraram para que servem.** O 261500 só previa nevoeiro até às 18Z. Os AIRMETs observaram-no das 18 às 21Z, numa área um pouco maior. Com eles, Vila Real passa de GO a NO-GO, e Bragança, Chaves, Mirandela e Mogadouro continuam NO-GO no «Resto do período».

**Ainda não coberto:**
- TURB, ICE ou MTW sem intensidade;
- `MT ABV` fora da SFC VIS e do SIG CLD, e a meio da linha no SIG CLD (lido de forma mais severa);
- algarismos a mais no 2.º limite de um `BTN` e nos SIGMET;
- `EXC`/`OR` sem `LINE`; nome de campo desconhecido sem `:`; qualificadores só com graus no GAMET;
- gralhas com ar de texto certo (`N3805` por `N3800`). No estudo com 4000 gralhas simuladas, a app deu melhor do que devia em 7,2% dos casos. Escolheste avisar, sem corrigir.

**Padrão:** anticiclone de inverno. Nuvem LCA a 100–400 ft no nordeste em quase todos os GAMETs, com turbulência severa a sul em alguns.

## d. Avaliação do processo com agentes

| | W51 | W52 |
|---|---|---|
| GAMETs comparados | 27 | 20 |
| Pontos comparados, pior caso | 1404 | 1040 |
| Concordância no pior caso | 100% | **100%** |
| Concordância no fim do período | 98,3% (1329/1352) | **100%** (1040/1040) |
| Diferenças: optimista / pessimista / erro do piloto / ambíguo / por desenho | 0 / 23 (1 causa) / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| Falsos alarmes (erros do piloto ÷ diferenças) | 0% (0/23) | sem diferenças |
| Erros do parser apanhados pelos pilotos e não pelo `analisar.py` | 0 | 0 |
| Alertas do `analisar.py` | 2 formatos | 2 (`TURB` sem intensidade, `N4100T`) |
| Agentes que falharam ou deram resposta incompleta | 0 | 0 |
| Tabelas com código 2 | 0 | 0 |
| Tempo das tarefas diárias | 35–55 min | 32–55 min |

- **Agentes lançados:** 20 pilotos e revisores em 5 PRs (#87, #88, #93, #94 e #95). Nenhum comparador para GAMETs desta semana. Os relatórios não dizem se houve `editor`.
- **Os pilotos ficaram às cegas.** Desde 22-dez correm com o tipo `Explore`, só com `docs/regras-piloto.md` e o GAMET. Confirmei hoje, no registo de um deles, que o `CLAUDE.md` não estava no contexto. A excepção é o primeiro GAMET da semana (210300), ainda com o método antigo.
- **A concordância não caiu sem o `CLAUDE.md`.** Era a dúvida da W51: se os pilotos acertavam por lerem como a app lê. Em 19 GAMETs com o método novo, 0 diferenças. Com GAMETs tão parecidos, a prova ainda é fraca.
- **Valor acrescentado:** mais uma semana sem um erro que o `analisar.py` não assinale. O problema mais sério (o "SIGMET NIL") não veio dos pilotos nem do script: apareceu ao correr a app completa sem IPMA.

## e. Merge automático, PR a PR

**Nenhum PR entrou sozinho.** Os 9 vieram de pedidos ou escolhas tuas. Todos tinham o check "Testes" verde no momento do merge.

| PR | O quê | Revisor no PR | Autorização |
|---|---|---|---|
| #87 | 7.6: `MT ABV` a seguir à área, só no relevo | APROVADO | Tua, 21-dez |
| #88 | 7.6.1: correcções pequenas; regras à parte para os pilotos | DÚVIDA, depois APROVADO | Tua, 21-dez |
| #89 | 7.6.2: precipitação em destaque | Sem revisor (só apresentação) | Tua, 22-dez |
| #90 | 7.6.3: aviso do GAMET de recurso | Sem revisor (só texto) | Tua, 22-dez |
| #91 | Recolha: trocar de máquina sem ligação | Sem revisor (não mexe na app) | Não ficou escrita no PR |
| #92 | Recolha com duas máquinas | Sem revisor (não mexe na app) | Não ficou escrita no PR |
| #93 | 7.6.4: "N/VERIF." em vez de "NIL" | APROVADO | Tua, 25-dez |
| #94 | 7.6.5: abrir com o arquivo | APROVADO | Pedido teu, 25-dez |
| #95 | 7.7: aviso de possível gralha | APROVADO | Tua, 27-dez |

- **"[Precisa do Duarte]":** o #91 e o #92 entraram ainda com esse título. Não encontrei no PR quem autorizou.
- **Decisões mais permissivas.** Repeti hoje a comparação da semana inteira (7.5.1 → 7.7, 288 GAMETs, com e sem `--indice`): **0 mais permissivas, 0 mais severas** na decisão principal.
  - No «Resto do período», a 7.6 é mais permissiva em 23 pontos do 200900, das 12 às 15Z. É o que pediste. O revisor provou-os um a um: todos em quadrículas com MEF abaixo de 5000 ft.
  - Nos GAMETs recolhidos desde 21-dez, 0 pontos mudam no fim do período.
- **Reversões:** 0.
- **Qualidade dos veredictos:** não encontrei nada aprovado que não devesse ter sido.
  - No #88, a DÚVIDA era certa: o PDF dizia "já passou" sobre fenómenos que ainda contavam. Foi corrigido antes do merge.
  - No #95, o revisor condicionou o merge à suite completa. O check falhou duas vezes e o PR só entrou depois de corrigido.
  - No #93 e no #94, deixou escritos riscos que continuam por tratar (secção f).

## f. Riscos e incidentes

- **"SIGMET NIL" sem verificação (até à 7.6.3).** Com o IPMA inacessível e o GAMET a vir do arquivo, a app dizia que não havia SIGMET sem ter visto a página.
  - **Quando pode ter acontecido nesta semana:** a 21-dez das 15:20 às 20:50Z, a 22-dez das 16:27 às 21Z e a 25-dez das 00:04 às 11:33Z, se a app publicada também não chegava ao IPMA. A 22-dez às 17:25Z não chegava (foi o que levou ao #90).
  - **Consequência conhecida:** nenhuma. As decisões pelo GAMET estavam certas. Não se sabe se houve SIGMETs ou AIRMETs nesses intervalos que ninguém recolheu.
- **23 e 24-dez, sem GAMET em vigor no arquivo.** Testada aqui sem IPMA, a app dá erro e não mostra veredicto. É o comportamento certo.
- **Risco em aberto: a recolha em casa é o único caminho.**
  - Desde a 7.6.5 a app abre com o arquivo e não vai ao IPMA sozinha.
  - Se a recolha em casa parar, um SIGMET, AIRMET ou AMD novo falta na decisão. O único sinal é "N/VERIF." na faixa, que já lá está sempre. Aceitaste este risco a 25-dez, a título provisório.
  - Ela só deixa rasto quando há boletim novo, por isso nem a app nem este relatório distinguem "nada de novo" de "está parada".
- **Resíduo:** um GAMET aberto pelo painel do arquivo continua a dizer "NIL", com o aviso de que não é o GAMET actual (revisor do #93).

## g. Recomendações

1. **Manter o merge automático tal como está.** Não foi usado nesta semana e não há razão para o mudar.
2. **Dar sinal de vida à recolha em casa** (prioridade). A cada volta com resposta do IPMA, grava a hora num ficheiro do ramo `dados`. A app mostra "recolha há 12 min" e avisa se passar, por exemplo, de 45 min.
   - Fecha o risco da secção f sem voltar aos alertas permanentes que retiraste.
   - Com uma hora recente, a faixa pode voltar a dizer "NIL" com verdade.
   - Custo: mais um commit por volta no ramo `dados`, e mudar o programa que corre em tua casa.
3. **Ler TURB, ICE e MTW sem intensidade como severos.** Hoje, sozinhos numa zona, dariam GO com um aviso. Severo é a leitura conservadora, só torna decisões mais severas e só há um caso no arquivo, em que nada muda. Precisa do teu "sim", porque é mudança de leitura.
4. **Escrever a autorização no PR** quando um "[Precisa do Duarte]" entra, e tirar-lhe o prefixo do título. Faltou no #91 e no #92.
5. **Tarefa agendada:** juntar a NiceGUI ao passo 2 (`-r nicegui_app/requirements.txt`). Sem ela, os testes que a usam são saltados e têm de correr à parte.

**Prioridades para a W53:** o sinal de vida da recolha (g.2), a TURB sem intensidade (g.3) e continuar a vigiar a janela `H/HH`.

## h. Decisões do Duarte

**Tomadas nesta semana:**
- 21-dez: `MT ABV` a seguir à área só no relevo, sem folga (g.2 da W51 → 7.6, #87).
- 21-dez: PR com as correcções pequenas e regras à parte para os pilotos (g.3 e g.4 da W51 → 7.6.1, #88).
- 22-dez: texto da tarefa agendada actualizado (g.5 da W51).
- 22-dez: precipitação em destaque (7.6.2, #89) e razão certa no aviso de recurso (7.6.3, #90).
- 25-dez: "N/VERIF." quando a página não foi vista (7.6.4, #93); depois, abrir com o arquivo e sem alertas, provisório (7.6.5, #94).
- 25-dez: recolha em casa a gravar no ramo `dados`.
- 27-dez: só avisar das gralhas, sem as corrigir (7.7, #95).

**Pendentes:**
- **Novo:** sinal de vida da recolha em casa (g.2).
- Desde 22-dez: TURB sem intensidade (g.3).
- Desde 25-dez: voltar a ir ao IPMA primeiro, quando a ligação estabilizar (a 7.6.5 é provisória).
- Desde 5-dez: pintar a zona com a cor de agora (adiado por ti).
- Desde a 4.6: qualificadores só com graus (`S OF N38`) no GAMET.
