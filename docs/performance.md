# Desempenho

Medições da versão 0.3.0, de 2026-11-05, num Xvfb 1920×1080 com o Window Maker 0.96
(`tests/perf-x11.sh`) e no wlmaker aninhado num Xvfb pelo backend X11 do
wlroots com o renderizador pixman (`tests/wayland-functional.sh` e os
roteiros da mesma pasta). Valores do ambiente de teste, não de hardware real.

## 0.6.0 (2026-12-10): faixa contínua no wlmaker

Ryzen 7 5700G, Xvfb, backend X11 do wlroots com o pixman, janelas GTK 3 de
uma coluna cada, sem animação. Os pacotes do wlmaker são os do CI (-15 com a
0.5.3, -16 com a 0.6.0), em duas rodadas alternadas com a mesma carga:

| PSS do wlmaker (MiB), janelas | 1 | 10 | 50 | 100 | 250 |
|---|---|---|---|---|---|
| Rolagem, 0.5.3 | 10,9 | 15,1–15,2 | 25,2 | 37,2 | 68,4–68,5 |
| Rolagem, 0.6.0 | 11,0–11,1 | 14,8–14,9 | 25,2–25,3 | 36,1–36,2 | 67,1–67,2 |
| Zones desligado, 0.5.3 | 10,2 | 13,0 | 20,8–20,9 | 30,7 | 59,7–59,8 |
| Zones desligado, 0.6.0 | 10,3 | 13,1–13,2 | 21,1–21,2 | 31,1–31,2 | 60,8–60,9 |

| CPU do wlmaker (ms), janelas | 1 | 10 | 50 | 100 | 250 |
|---|---|---|---|---|---|
| Abrir uma janela na Rolagem, 0.5.3 | 2,4–2,6 | 1,4 | 1,8 | 3,6 | 7,6–7,8 |
| Abrir uma janela na Rolagem, 0.6.0 | 2,2–2,3 | 1,2 | 1,0 | 1,2 | 1,7–1,8 |
| Ir de uma ponta da faixa à outra, 0.5.3 | 0,05 | 0,5 | 0,9–1,0 | 1,6–1,7 | 3,8 |
| Ir de uma ponta da faixa à outra, 0.6.0 | 0,05 | 0,9 | 1,3–1,4 | 2,0 | 3,7–3,8 |

Ir de uma ponta à outra custa mais com poucas janelas porque a coluna parcial
passa a ser desenhada. Em repouso, zero CPU e zero trocas de contexto em 10 s,
em todos os tamanhos e nas duas versões.

O que só existe na 0.6.0 (`tests/perf-wayland.py`, CPU do wlmaker por comando):

| Comando (ms), janelas | 1 | 5 | 10 | 25 | 50 | 100 | 250 |
|---|---|---|---|---|---|---|---|
| Trocar de área na Rolagem | 0,5 | 0,6 | 0,7 | 0,8 | 1,2 | 1,6–1,9 | 3,5–4,2 |
| Abrir ou fechar a visão geral | 0,7 | 1,1 | 1,1 | 1,2–1,3 | 1,5 | 2,1–2,2 | 3,6–4,0 |

Na Rolagem, a mediana da resposta no socket fica abaixo de 1 ms e o pior caso em
4,4 ms, com 250 janelas. Os números não incluem a GPU: o pixman desenha na CPU.

## 0.5.0 (2026-11-24): Rolagem e memória por modo

Medido com `tests/perf-x11.sh` na mesma máquina, duas a três execuções de
cada versão (Xvfb, Window Maker de verdade):

| Medida | 0.4.1 | 0.5.0 |
|---|---|---|
| PSS em repouso | 804–809 KiB | 844–869 KiB |
| PSS depois do overlay e de 20 / 60 ciclos | 3017–3018 KiB, estável | 3056–3064 KiB, estável |
| Acordadas e tiques em 10 s de repouso | 0 / 0 | 0 / 0 |
| Ligar o mosaico, 10 / 30 / 50 janelas | 1,4–3,1 / 5,1–5,8 / 7,5–7,6 ms | 5,0–6,6 / 6,7–8,3 / 9,9–12,8 ms |
| Overlay das zonas / painel de layouts | 12,9–13,5 / 2,8–3,2 ms | 12,1–12,4 / 2,9–3,4 ms |
| Encaixe | 23–27 µs | 20–22 µs |

* Repouso: +40 a +60 KiB (código da Rolagem e as 64 faixas em memória).
* Ligar o mosaico: cada janela que entra guarda a memória do modo livre
  (geometria e zona, idas ao servidor X) uma vez por troca de modo; depois
  disso a rodada do mosaico custa o mesmo de antes (a presença da memória
  fica em cache na janela). Abaixo de um quadro de 16 ms com 50 janelas.
* A faixa (`wz_scroll_layout`) é linear no número de colunas; 3000
  operações aleatórias com verificação completa rodam em menos de 20 ms no
  teste do núcleo.
* ASan + UBSan: núcleo, `x11-functional`, `x11-scroll`, `x11-multimonitor`,
  `wayland-functional` e `wayland-scroll` sem erro (no wlmaker com ASan, um
  uso depois de liberar ao sair do compositor foi achado e corrigido antes
  da versão: os ouvintes de ativação são desligados ao destruir o módulo).

## X11 (serviço `wmake-zones`)

| Medida | 0.2.0 | 0.3.0 |
|---|---|---|
| PSS em repouso, overlay nunca mostrado | 0,73 MiB | 0,77 MiB |
| PSS depois do primeiro overlay (Xft e fontconfig carregados) | 2,79 MiB | 2,93 MiB |
| PSS depois de mais 20 e de mais 60 ciclos (mosaico liga/desliga, troca de layout, prévia) | 2,79 / 2,79 MiB | 2,93 / 2,93 MiB |
| Acordadas em 10 s de repouso | 0 | 0 |
| Tiques de CPU em 10 s de repouso | 0 | 0 |
| Mosaico: cálculo e pedidos, 10/30/50 janelas | 2,6 / 5,5 / 5,2 ms | 2,5 / 5,2 / 6,6 ms |
| Overlay com as zonas: primeira vez, com carga das fontes | 11,4 ms | 11,4 ms |
| Overlay com o painel de layouts (fluxo padrão da 0.3) | — | 2,9 ms |
| Encaixe: pedido ao Window Maker | 34 µs | 25 µs |
| Histórico do desfazer, 20 passos de uma janela (calculado, não medido: 2 × 21 passos de 136 B + 20 × 4 × 56 B) | — | ~10 KiB |
| Vazamentos (Valgrind Memcheck, teste funcional inteiro) | — | 0 bytes perdidos, 0 erros |

Em repouso, ~22 KiB a mais que a 0.2.0 (770 contra 748 KiB): o código
novo e as duas pilhas do histórico. Depois do primeiro overlay, ~0,14 MiB
a mais: a fonte em negrito do título do painel de layouts.

Os tempos de mosaico e de encaixe medem o lado do wmake-zones (cálculo e
envio dos pedidos); a janela chega ao lugar quando o Window Maker e o
aplicativo atendem.

## Wayland

| Medida | Valor |
|---|---|
| PSS do wlmaker com o módulo de zonas / sem (mesmo commit, 3 rodadas) | 9,47 / 9,42 MiB (+48 KiB, dentro do ruído) |
| Dockapp `wmake-zones-wl` | 0,65 MiB PSS, 0 acordadas em 10 s |

## Preferências

`wmake-zones-prefs` (GTK 3): 15,3 MiB de PSS **só enquanto aberto**; nada
dele fica residente.

## Como o repouso fica em zero

* Nenhum timer em repouso: `poll()` sem timeout. Timers só durante um
  arrasto (atraso do overlay), numa prévia (1,8 s) e para agrupar o
  mosaico (30–40 ms).
* Com Zones e Auto Tiling desligados, o serviço nem pede eventos de botão;
  sem nada ligado e sem `KeepRunning`, ele nem roda (o autostart sai na
  hora).
* Teclas brutas só durante um arrasto; a posição do ponteiro é lida uma vez
  por lote de eventos.
* O overlay é criado ao mostrar e destruído ao esconder; redesenha só
  quando a zona destacada muda.
* A lista de ladrilhos do Dock vem dos eventos de estrutura, sem varrer a
  árvore de janelas.
* O arquivo de configuração só é escrito por ação do usuário.

## Tela de bloqueio (big-wm-lockscreen, mesma rodada)

| Medida | Valor |
|---|---|
| Fundo desfocado (captura 1600×900, redução, 3 passadas de caixa, escurecer, PNG 0600) | 29 ms |
| Fundo do papel de parede: primeira vez (JPEG pelo glycin) / do cache | ~270 ms / ~60 ms |
| Do `big-wm-lock` até a tela bloqueada no wlmaker (gtklock) | ~210 ms |

## Não medido

* Latência ponta a ponta em hardware real (do clique ao pixel).
* Consumo com dois ou três monitores físicos e hotplug.
* Impacto em jogos e aplicativos em tela cheia (eles ficam fora por
  construção: tela cheia nunca é encaixada nem entra no mosaico).
