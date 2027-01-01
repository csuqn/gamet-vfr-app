# Recolha em casa

Uma máquina sempre ligada (Raspberry Pi, mini PC ou outro computador com Linux)
que lê a página do IPMA de 15 em 15 minutos e grava no ramo `dados`. Faz falta
enquanto o GitHub não conseguir ligar ao IPMA.

O programa é `scripts/recolha_casa.sh`. Actualiza-se sozinho a partir do `main`.
Cada volta em que o IPMA responde grava a hora em `dados/recolha/casa.json`, o
**sinal de vida**. A app usa-o assim:

| Sinal | O que a app mostra |
|---|---|
| Até 45 min, página com boletins e nenhum SIGMET em vigor | "SIGMET NIL", com a hora da recolha |
| Até 45 min, página ainda sem boletins (pouco antes de cada emissão) | "N/VERIF.", sem alerta |
| Mais de 45 min | "N/VERIF." e o aviso "Recolha do IPMA parada há …" |
| Nunca houve sinal | "N/VERIF.", sem alerta |

## Instalar

Precisa de Linux com `git` e `python3`. A máquina fica a poder escrever no
repositório, mas só neste, com uma chave própria (*deploy key*).

1. Programas: `sudo apt install git python3-requests`
2. Chave: `ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519` e depois
   `cat ~/.ssh/id_ed25519.pub`
3. No GitHub, em *Settings → Deploy keys → Add deploy key* deste repositório,
   colar o texto do passo 2 e marcar **Allow write access**.
4. Código: `git clone git@github.com:csuqn/gamet-vfr-app.git ~/gamet-vfr-app`
5. Experimentar: `~/gamet-vfr-app/scripts/recolha_casa.sh`
6. De 15 em 15 min: `crontab -e` e acrescentar a linha
   `9,24,39,54 * * * * $HOME/gamet-vfr-app/scripts/recolha_casa.sh >> $HOME/recolha.log 2>&1`

O relógio da máquina tem de estar certo (o Raspberry Pi OS acerta-o pela rede).

**Atenção à chave:** uma *deploy key* com escrita dá acesso ao repositório inteiro,
também ao `main`, que é o que a app publica. Não copies `~/.ssh/id_ed25519` para
outro lado. Mais seguro: proteger o `main` em *Settings → Branches*.

Deve haver **uma só** recolha em casa: ao passar para outra máquina, desligar a
anterior. Para retirar o acesso a uma máquina, apagar a *deploy key* dela.
