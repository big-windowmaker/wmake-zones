# Testes

```sh
meson test -C build                 # núcleo + X11 funcional (skip sem as ferramentas)
WLMAKER=/caminho/wlmaker tests/wayland-functional.sh build
WLMAKER=/caminho/wlmaker tests/wayland-strip.py [CASO...]
tests/perf-x11.sh build             # medições (não é um teste de passa/falha)
WLMAKER=/caminho/wlmaker tests/perf-wayland.py   # o mesmo na Rolagem do wlmaker
```

## Núcleo (`tests/test-engine.c`)

1.049.682 verificações, com o mesmo resultado em -O0, -O2, AddressSanitizer,
UBSan e Valgrind (o CI roda o núcleo com os sanitizers):

* análise e serialização (ida e volta estável; entradas inválidas
  recusadas; profundidade limitada; locale com vírgula decimal);
* 400 layouts aleatórios em áreas aleatórias e todos os layouts incluídos
  em 1366×768, 1920×1080, 2560×1080, 3440×1440, 1080×1920 e 800×600:
  zonas dentro da área, área positiva, sem sobreposição, cobertura exata sem
  gaps, gap interno exato, determinismo;
* alvo com abrangência de duas zonas, vizinhas por direção, divisórias;
* operações do editor (dividir, remover, colapsar);
* todos os algoritmos de mosaico com 1–50 janelas e as quatro posições da
  principal: sem sobreposição, dentro da área;
* BSP com 30 inserções, troca, redimensionamento e remoção total;
* zonas de mesmo peso do mesmo tamanho com gap (terços de 3440 px), pesos
  medidos sem o gap;
* foco espacial (`wz_focus_pick`): principal + pilha, vizinha logo ao
  lado vence a alinhada distante, janela que só encosta não conta como
  acima, sobrepostas, mesmo centro nunca escolhida, monitor ao lado, e 20
  mil casos aleatórios (determinismo, direção certa);
* histórico: profundidade, último primeiro, refazer, passo novo esvazia o
  refazer, passo vazio não expulsa um antigo, janelas fechadas esquecidas,
  chaves da configuração, limite de janelas por passo;
* padrões e modos da 0.3: zonas ligadas, layout pelo formato do monitor
  (21:9, 2560×1080, retrato, 16:9, 5:4), Zonas ↔ Mosaico, desligar e
  religar o último, layout gravado vence o automático, miniaturas do
  painel sem repetidos, cliques do dockapp, fluxo do arrasto;
* restrições (`wz_fit`), INI (comentários preservados, escrita atômica,
  escopos por monitor/área de trabalho, valores inválidos, espaços nas
  pontas, tab, CR/LF, arquivo com CRLF, link simbólico mantido).

## X11 (`tests/x11-functional.sh`, até 56 verificações; 50 sem o GTK 3 do Python)

Xvfb próprio (`-displayfd`, nunca o display do usuário) com o wmaker e
xterms: o serviço sobe, desliga o `WindowSnapping`; arrastar mostra o
overlay e encaixa no quadrante; restaurar; Esc devolve; snap/move/undo pelo
comando; Super+Z e tecla 3; troca de layout; mosaico com 3 e 4 janelas sem
sobreposição, `float`, desligar devolve as posições; regra `float`; repouso
sem acordadas; PSS; uma janela grande demais fica flutuando sem tirar do
mosaico outra que só cabe sem ela, e `windows -d` diz por quê; um cliente mudo não trava o serviço;
`windows -l`; `zones off` encerra o serviço e devolve o `WindowSnapping`;
nenhum overlay esquecido; o servidor X fecha com o serviço rodando e o
socket de controle é apagado. Da 0.3: o painel de layouts aparece no
arrasto sem zonas; soltar na metade direita da miniatura encaixa na metade
direita e o layout vira o do monitor; desfazer volta zona e layout num
passo só; refazer; parar sobre uma miniatura mostra as zonas dela e a
zona escolhida depois encaixa; Esc fecha o painel; o seletor esquecido
aberto fecha sozinho e solta o teclado (`WZX_GRAB_IDLE_MS` encurta os 30 s
para 2 s).

Fora da suíte (o Xvfb não troca de resolução), na VM: a troca de
resolução devolve a janela à zona (ver [Vários monitores](multi-monitor.md)).

## Vários monitores (`tests/x11-multimonitor.sh`, 17 verificações)

Dois heads de 1280x800 num Xephyr (`+xinerama`) dentro de um Xvfb próprio;
o RandR do Xephyr mostra um monitor só, como alguns drivers. Pula sem
Xephyr (`XEPHYR=/caminho/Xephyr`). Confere: os dois monitores pelo
Xinerama e um mosaico em cada; uma coluna de ladrilhos (o Dock) que aparece
e some refaz o mosaico; uma janela com tamanho mínimo que não cabe fica
flutuando e entra quando passa a caber; uma janela levada para o outro
monitor (como pelo teclado do Window Maker) entra no mosaico de lá. Na
Rolagem, uma faixa por monitor, nenhuma janela atravessa a divisa e as
colunas que sobram ficam estacionadas; de volta às Zonas, nenhuma janela
sobra à direita dos dois monitores.

## Dockapp (`tests/x11-dockapp.sh`, 35 verificações; também sem X Shape)

O ladrilho aberto com `--dockapp` (60x60 no quadro de 64): o modo na tela
pelos pixels (tecla Z verde, M amarela ou R azul-claro; contorno ciano e o
preenchimento das zonas ou das janelas e colunas, só o contorno na pausa;
nunca o amarelo de teste), as teclas Z, M e R e o clique esquerdo na tela
(próximo layout nas Zonas, algoritmo no Mosaico e, com um xterm, a largura
da coluna na Rolagem).
Cada borda das teclas e, fora da tela e das teclas (borda de 4 px, vão,
moldura), o clique do Window Maker, sem mudar o modo. O
`x11-dockapp-noshape` repete tudo com `WZX_NO_SHAPE=1` (como num servidor
sem a extensão: fundo do pai e cópia só das partes desenhadas). Depois, com o Window Maker: clique
direito na borda abre o menu dele e soltar fora o fecha; arrastar o
ladrilho solto até a coluna do Dock o encaixa; um clique sem arrastar
continua trocando o modo.

## Wayland (`tests/wayland-functional.sh`, até 53 verificações; suíte `wayland` do meson)

Sem o `swaylock` ficam 51; sem o GtkLayerShell do Python, outras 2 ficam de fora, e
com um wlmaker que não responde `windows -d`, outras 3.

wlmaker aninhado no Xvfb (`WLR_BACKENDS=x11`, pixman) e janelas GTK 3
nativas (`tests/tools/janela.py`): socket; arrasto encaixa exatamente no
quadrante; restaurar; Esc; snap/move; troca de layout; mosaico com 3 janelas
na geometria exata da principal + pilha; desligar; prévia; áreas de trabalho
contadas a partir de 1 (`[Workspace 1]`); cliente mudo não trava o
compositor. Da 0.3: `windows -l` com o `app_id`; regra pelo `app_id` abre
na zona 2; Super+Z com o teclado (tecla 3, setas e Enter, Esc); desfazer e
refazer; foco acima, abaixo e na borda; modos do dockapp (Zonas →
Mosaico → desligado → religa o último); BSP sem sobreposição; diálogo
fora do mosaico; um salto do ponteiro não termina o arrasto; painel de
layouts (soltar na miniatura, layout junto no desfazer, parar sobre a
miniatura); com o seletor aberto, o `swaylock` bloqueia e a tecla vai para
ele, não para o seletor (sem o swaylock, pulado).

## Rolagem e memória por modo (0.5)

* `tests/x11-scroll.sh` (43 verificações, wmaker de verdade): arrastar
  mantém o tamanho e tira a janela da zona; Ctrl+Alt move e redimensiona,
  e o clique com o modificador não chega ao aplicativo (janela de teste em
  python-xlib que registra os ButtonPress; um clique comum chega, como
  controle); Z → M → Z, R → Z, Z → R, R → M, M → R e R → desligado devolvem
  cada janela igual; abrir uma janela não muda a largura das outras;
  colunas estacionadas fora da tela; focar uma estacionada rola até ela;
  juntar, separar, largura 33%, reordenar arrastando; `mode scroll` com o
  serviço parado sobe o serviço; `quit` na Rolagem não deixa janela fora
  da tela.
* `tests/wayland-scroll.sh` (32 verificações, wlmaker de verdade): o
  mesmo no Wayland, inclusive Ctrl+Alt (mover, redimensionar pelo canto,
  reordenar a faixa).
* `tests/x11-multimonitor.sh` (+4): uma faixa por monitor, nenhuma janela
  atravessa a divisa entre os monitores, colunas demais estacionadas fora
  dos dois, tudo de volta nas Zonas.
* Núcleo: `test_scroll` com 3000 operações aleatórias (inserir, tirar,
  focar, mover, juntar, separar, rolar) e as invariantes da faixa
  verificadas a cada sete.

## Faixa contínua no wlmaker (0.6)

`tests/wayland-strip.py` (67 casos, suíte `wayland` do meson; precisa de um
wlmaker com a faixa, senão pula): larguras que não mudam ao abrir, coluna
parcial recortada, foco e visualização ao fechar, grupos, abas, larguras
predefinidas e fixas, maximizar, tela cheia, minimizar, diálogos e janelas
de tamanho fixo fora da faixa, R → Z → R e R → desligado → R, comandos e
fechamento no meio da animação, cliente lento sem vaivém de configures,
configuração ao vivo (a inválida é recusada), `--reset`, cliques, arrastos
e redimensionamento, dois monitores, monitor que sai e volta, escala
fracionária, áreas dinâmicas (com `ext-workspace-v1`), gestos falsos
(`LD_PRELOAD`), visão geral (teclas, cliques, arrastos, canto ativo,
nenhum quadro parada), os atalhos do niri, eventos do socket e memória numa sessão longa.

Com ASan e UBSan (`-fsanitize=address,undefined`), 66 casos passam sem
erro; o da memória pula, porque a quarentena do ASan infla o Rss. Na sessão
longa, o Rss que cresce até 4 MiB é uma falha conhecida (`TODO`) só com o
cairo 1.18.6 carregado pelo wlmaker; acima disso, ou qualquer outro erro do
caso, continua falha. Esse cairo erra a busca
das fontes "toy" no cache (commit 46d1e26c) e recria uma fonte a cada
texto desenhado até guardar 256: na Rolagem, o Rss subiu 3,5 MiB e
parou. Com essa linha desfeita num libcairo local, o caso passa.

## Valgrind (Memcheck)

O Valgrind não precisa de root: o pacote oficial extraído numa pasta
(`VALGRIND_LIB`) e, como o `ld.so` do Manjaro vem sem símbolos, o
`glibc-debug` da mesma versão (`--extra-debuginfo-path`). Resultados da
0.3.0:

* núcleo: 0 erros, 0 bytes em uso na saída (133 mil alocações);
* serviço X11 durante o teste funcional inteiro: 0 erros, 0 bytes
  perdidos (definitiva, indireta ou possivelmente); o que fica alcançável
  na saída são caches da libX11 (locale, banco de recursos). 48 das 49
  verificações passam sob o Valgrind: a que falha é a do PSS, que o próprio
  Valgrind infla;
* wlmaker com as zonas durante o teste do Wayland (43 de 43): nenhuma
  leitura ou escrita inválida nem valor não inicializado; os blocos que
  ele chama de perdidos são o cache de fontes "toy" do cairo (também nos
  menus e barras de título do wlmaker) e um bloco do `main` do wlmaker;
* preferências e editor (abertura e laço GTK): 0 erros.

## Feito à mão (registrado em capturas)

Overlay ARGB com picom e sem compositor, dockapp e os dois menus no X11,
preferências e editor com o tema OneStepBack, editor (dividir e salvar
preservando comentários), dois monitores com layouts diferentes, overlay e
dockapp no wlmaker (cliques e roda).

## Sessão real numa VM (live ISO do Big WindowMaker, QEMU/KVM)

Registro da 0.2.0 (2026-11-05). As capturas atuais do README (0.4.1,
2026-11-14) saíram de um Xvfb próprio com a sessão do Big WindowMaker
(Window Maker e wlmaker aninhado), nunca da tela do usuário.

* X11 (Window Maker + picom): arrasto do Thunar com o overlay translúcido,
  encaixe na zona; área útil respeitando Dock, Clip e Dock com abas;
  mosaico com terminal, Thunar e gedit (a calculadora, de altura mínima
  651 px, fica flutuando sem tirar as outras); preferências e editor em
  pt_BR; ao trocar para o Wayland o socket do X11 é apagado.
* Wayland (wlmaker): arrasto real pelo ponteiro encaixando na zona,
  `snap`, Super+Ctrl+setas, mosaico com Thunar, AshyTerm e gedit na mesma
  geometria do X11, `status` com `desktop=1` na primeira área, desligar
  devolvendo as posições, dockapp `wmake-zones-wl` no Clip, menus e atalhos
  migrados pelo `big-wm-firstrun`.

## Não testado

Kate, OBS e jogos.
Os testes automáticos usam xterm e janelas GTK 3; as sessões na VM, Thunar,
AshyTerm, gedit e a calculadora do GNOME.

## Uso real relatado

A 0.1.0 foi usada num computador com três monitores físicos (dois 3440×1440
e um 2560×1080), com VSCodium, Firefox e Thunar encaixados: as áreas úteis e
as zonas conferem com o cálculo. Não é um teste sistemático.
