# Mudanças

## 0.6.3 — 2027-01-02

- A página do programa na central de aplicativos mostra as mesmas capturas do
  README, com o logo novo do Big WindowMaker; antes eram as da versão 0.2.0.

## 0.6.2 — 2026-12-29

- No X11, o menu raiz do Window Maker mostra ao lado de cada item o atalho que
  o wmake-zones agarrou, também depois de trocá-lo nas Preferências. Pede o
  Window Maker do Big WindowMaker, pacote 1:0.96.0.r130.g558e67f-36.
- `wmake-zones editor` e `wmake-zones prefs` abrem também com o serviço parado
  (tudo desligado e sem o ladrilho); antes só diziam no terminal que ele não
  estava rodando.
- Preferências em telas pequenas: os textos quebram a linha e a janela cabe
  entre o Dock e o Clip em 1024×768, com Sobre e Fechar à vista. Antes pedia
  971 pixels de largura. O editor de zonas cabe também com letra grande e acima
  do teclado virtual acoplado.

## 0.6.1 — 2026-12-13

- **Importar configurações** e **Restaurar padrões** com o arquivo num link
  simbólico (dotfiles) gravam no destino do link; antes importar trocava o
  link por um arquivo, e restaurar movia o link para o `.bak`.
- Um link que não leva a lugar nenhum (dotfiles fora do lugar) é recusado em
  toda gravação, não trocado por um arquivo: as Preferências avisam e não
  mexem em nada, e as outras gravações falham com erro.
- O ladrilho do Dock no Wayland vigia também a pasta do destino do link e
  acompanha uma configuração importada sem precisar reabrir.

## 0.6.0 — 2026-12-12

Rolagem contínua no Wayland, com o wlmaker do Big WindowMaker (pacote
1:0.8.r96.g5576886-17). O X11 continua com colunas inteiras.

- **Faixa contínua**: a visualização rola por pixel e mostra a coluna ao
  lado pela metade, recortada na área útil. Colunas com abas, larguras
  predefinidas, fixas e relativas, centralizar a ativa (`CenterFocused`) e
  rolagem pela borda ao arrastar.
- **Vários monitores** (`[Scroll] Monitors`, em *Preferências > Rolagem*):
  cada um com a sua faixa (`separate`), ou todos juntos (`joined`), com as
  colunas seguindo inteiras de um para o outro.
- **Áreas de trabalho dinâmicas** (`[DynamicWorkspaces]`): sempre uma vazia
  no fim, uma faixa por monitor, mover janela ou coluna entre áreas e
  monitores; barras externas as veem pelo `ext-workspace-v1`.
- **Visão geral** (`overview on|off|toggle`, `[ScrollOverview]`): as áreas
  uma sobre a outra, ao vivo; clique, teclas e arrastar entre áreas; canto
  ativo opcional. Parada, não desenha nenhum quadro.
- **Gestos do touchpad** (`[ScrollGestures]`): três dedos rolam a faixa e
  trocam de área, quatro abrem a visão geral; os outros gestos chegam ao
  programa.
- **Animações** (`[ScrollAnimations] Profile=off|economy|balanced|fluid`).
- **Atalhos do niri** (`[ScrollKeys] Profile=niri`): somados aos do Big
  WindowMaker, sem trocar nenhum; `niri-ws` inclui Alt+W e Alt+S para a área
  acima e abaixo.
- **Eventos**: `wmake-zones events` imprime uma linha JSON por mudança
  (modo, monitor, área, layout, foco); o dockapp do wlmaker acompanha cada
  um, e não só as mudanças do arquivo de configuração.
- **Preferências**: a página da Rolagem ganha as opções que só o wlmaker
  usa, e o leitor de tela diz o nome de cada controle, não só o valor;
  `wmake-zones-prefs --help` lista as páginas, e uma página desconhecida
  abre a Geral dizendo qual página não existe.
- **Colunas no wlmaker**: `column full` (a largura toda e a de antes),
  `expand` (o que sobra ao lado das outras) e `tabbed on|off|toggle`.
- A largura padrão de 66% no ciclo de larguras (`[Scroll] Widths`) passa a
  67%, também no X11.
- Uma chave inválida dessas seções recusa o arquivo inteiro e mantém a
  configuração anterior; o motivo aparece em `status --json`, e as
  Preferências avisam e oferecem voltar a chave ao padrão. Na página da
  Rolagem, escolher para rolar o número de dedos da visão geral troca os
  dois.

## 0.5.3 — 2026-11-24

A troca de layout volta ao ladrilho do Dock, no lugar das setas antigas.

- **Clique na tela do ladrilho**: passa à próxima opção do modo. Nas Zonas,
  o próximo layout; no Mosaico, o próximo algoritmo; na Rolagem, a próxima
  largura da coluna ativa (25, 33, 50, 66, 75, 100%); desligado, religa. Os
  modos ficam nas teclas Z, M e R. Novo valor `next` de
  `[Dockapp] LeftClick`, o padrão; `mode` continua passando pelos modos.

## 0.5.2 — 2026-11-24

O ladrilho do Dock volta ao jeito dos outros dockapps (como o wmpulsemixer).

- **Dockapp**: o ladrilho do Window Maker (ou do tema, no wlmaker) aparece
  em volta, a tela é afundada e escura com o LED ciano, e as teclas Z, M e
  R são cinza em relevo; a do modo aceso fica na cor dele (Z verde, M
  amarelo, R azul-claro). O conteúdo da tela continua o da 0.5.1.
- **Arrastar pela borda**: fora da tela e das teclas (a borda de 4 px, o
  vão entre a tela e as teclas, a moldura delas) o clique é do Window
  Maker ou do wlmaker, que arrastam o ladrilho para o Dock, o Clip ou um
  gaveteiro, como nos outros dockapps.

## 0.5.1 — 2026-11-24

Visual novo do ladrilho do Dock, igual no X11 e no Wayland.

- **Dockapp**: corpo grafite, tela escura e as regiões em ciano: as zonas
  numeradas com contorno tracejado, as janelas do mosaico, as colunas da
  Rolagem (a ativa clara, um pedaço de coluna com seta de cada lado quando
  há colunas escondidas). As teclas Z, M e R acendem na cor do modo: Z
  verde, M amarelo, R azul-claro. As setas da fileira saíram: a roda e o
  menu trocam layout, algoritmo e coluna. O do wlmaker não segue mais as
  cores do tema, para ficar igual ao do X11.
- Um clique no vão entre as teclas não troca mais o modo.
- Rolagem no X11: uma janela que abre depois de rolar sem foco
  (`scroll view-left`/`view-right`) traz a visualização de volta para ela;
  antes ficava ativa fora da tela.

## 0.5.0 — 2026-11-24

Um terceiro modo, Rolagem, memória própria em cada modo e mover janelas de
qualquer ponto com Ctrl+Alt, no X11 e no Wayland.

- **Rolagem** (scrollable tiling, como no niri, implementado do zero no
  núcleo em C): as janelas de cada monitor e área de trabalho viram
  colunas de uma faixa mais larga que a tela. Abrir uma janela acrescenta
  uma coluna ao lado da ativa sem mudar a largura das outras; colunas com
  várias janelas, larguras do ciclo, centralizar, rolar sem mudar o foco,
  arrastar para reordenar. Só aparecem colunas inteiras: as outras ficam
  fora de todos os monitores, então nada vaza para o monitor vizinho, com
  ou sem compositor. Comandos `scroll` e `column`, atalhos novos
  (Super+Shift+R liga), seção `[Scroll]`.
- **Memória por modo**: Zonas, Mosaico, Rolagem e desligado guardam cada um
  a sua organização; voltar a um modo põe cada janela onde estava. Antes,
  Zonas -> Mosaico -> Zonas devolvia a janela encaixada ao tamanho de antes
  do encaixe, fora da zona.
- **Arrastar mantém o tamanho**: `RestoreSizeOnUnsnap` passa a `false`; a
  janela solta fora das zonas fica com o último tamanho dado pelo usuário
  (e sai da zona). O comportamento antigo continua na opção.
- **Ctrl+Alt** (`DragModifier`): botão esquerdo move, direito redimensiona
  pelo canto mais perto, de qualquer ponto da janela; o clique não chega ao
  aplicativo. No X11 pelo próprio Window Maker (`_NET_WM_MOVERESIZE`), no
  Wayland pelo wlmaker.
- Dockapp com as teclas Z, M e R e a prévia das colunas; menu com a Rolagem.
- Preferências: seletor de modo, página Rolagem, o modificador; rótulo do
  atalho Refazer (faltava).
- `wmake-zones mode scroll|tiling|zones` com o serviço parado grava o modo e
  sobe o serviço (antes só `zones on` e `autotile on`).
- Sair da Rolagem ou encerrar o serviço nunca deixa janela fora da tela.
- Testes: `x11-scroll` e `wayland-scroll` (Rolagem, memória, Ctrl+Alt, o
  clique que não chega ao aplicativo), Rolagem em dois monitores, 3000
  operações aleatórias na faixa; ASan e UBSan limpos.
- Requer o wlmaker com os patches da Rolagem (pacote `wlmaker` -10).

## 0.4.1 — 2026-11-12

- Dockapp do Wayland (`wmake-zones-wl`) volta a ser arrastável para o Dock e
  o Clip do wlmaker: desde a 0.3.1 ele desenha o ladrilho inteiro (64 px) e
  cobria a borda de 3 px por onde o wlmaker arrasta os dockapps; agora a
  borda fica fora da região de entrada da superfície (o desenho continua no
  ladrilho inteiro). Os cliques no meio continuam indo para o dockapp.

## 0.4.0 — 2026-11-11

Mosaico que lida com janelas GTK4, dockapp no estilo LCD e arrastável, e o
dockapp do Wayland do tamanho do ladrilho.

- Mosaico: janelas GTK4 que não cabem na célula trocam de lugar ou flutuam,
  com o motivo nas Preferências (#5, #6).
- Dockapp do X11: arrastar para o Dock e o Clip e o menu do Window Maker
  (#5, #6); estilo LCD, ícone transparente e controles mais claros (#9).
- Dockapp do Wayland: o ladrilho inteiro, no tamanho configurado, nunca
  menos de 64 px (#7, #8).
- Tradução pt_BR revisada (vocabulário do Window Maker: Ocultar,
  Miniaturizar, Enrolar), teste dos catálogos.
- Sobre: mantenedores do Big WindowMaker (Rafael Ruscher, Barnabé Di
  Kartola) e agradecimentos (Window Maker, wlmaker, BigLinux,
  BigCommunity). Metainfo: as versões 0.3.0 a 0.4.0 e o contato.
- Testes: o dockapp espera o ladrilho e pula sem o xwininfo (#3, #4); CI com
  os testes do dockapp e de vários monitores (#9).

## 0.3.1 — 2026-11-06

Mosaico confiável em vários monitores e um dockapp que mostra o modo.

### Mosaico em vários monitores

- Monitores pelos heads do Xinerama quando o RandR não descreve a tela
  toda (o Window Maker usa os do Xinerama): antes, as janelas do outro
  monitor contavam como do primeiro e o mosaico as juntava lá.
- O Dock ou o Clip que muda de lugar (o Window Maker o leva para a borda
  nova depois de uma troca de monitores) refaz o mosaico na área útil nova;
  no Wayland, o mesmo com qualquer painel de zona exclusiva e com monitores
  ligados, desligados ou com outra resolução ou escala (wlmaker 18, patch
  0119). Antes as células ficavam por baixo do Dock até aplicar de novo.
- "Não coube na célula" vale só para a rodada: com outro monitor, outra área
  ou menos janelas, a janela entra. Antes ficava fora até o serviço
  reiniciar. A regra Float continua permanente.
- Janela do mosaico levada para outro monitor pelo Window Maker (teclado,
  menu) entra no mosaico de lá, e o de origem se refaz.

### Dockapp

- A tela mostra o modo: Zonas (as regiões do layout), Mosaico (quatro
  janelas na disposição do algoritmo do monitor, calculada na área útil de
  verdade) e desligado (a pausa). Embaixo, setas ◀ ▶ (layout nas Zonas,
  algoritmo no Mosaico) e as teclas Z e M, que escolhem o modo; a acesa
  desliga. Igual no X11 e no Wayland.
- No Mosaico, a roda troca o algoritmo; o balão mostra o algoritmo.
- `wmake-zones algorithm next|prev`; o `status` do X11 informa `mode=`.

### Testes

- `tests/x11-multimonitor.sh`: dois heads num Xephyr dentro de um Xvfb (13
  casos; sem as correções, 6 falham).
- `tests/x11-dockapp.sh`: cliques nas teclas e nas setas, o modo na tela
  pelos pixels (13 casos).
- `tests/wayland-functional.sh`: painel layer-shell com zona exclusiva e
  `algorithm next/prev` (48 casos).

## 0.3.0 — 2026-11-05

Zonas ligadas por padrão, primeiro o layout e depois a zona, o Wayland com
tudo o que o X11 tem e um dockapp que alterna Zonas e Mosaico num clique.

### Primeiro o layout, depois a zona

- Ao arrastar uma janela aparece um painel com as miniaturas dos layouts,
  no estilo dos menus do Window Maker. Parar o ponteiro sobre uma
  miniatura (250 ms, `LayoutDwell`) mostra as zonas daquele layout no
  monitor; soltar numa zona de uma miniatura encaixa direto, sem esperar.
  Tudo no mesmo arrasto: o painel não pega o ponteiro.
- O painel fica longe do ponteiro (embaixo se ele está no terço de cima),
  só começa a valer depois que o ponteiro sai de cima dele e se ajusta à
  fonte do tema (Xft.dpi). Soltar no painel fora das miniaturas deixa a
  janela onde foi solta; Esc cancela.
- O layout escolhido vira o do monitor, no mesmo passo do desfazer que o
  encaixe.
- `DragFlow`: `layouts` (padrão), `zones` (as zonas do layout atual, como
  antes), `layouts-modifier` (o painel só com o modificador) e
  `layouts-edge` (o painel na borda de cima). `DragLayouts` escolhe as
  miniaturas; os layouts do usuário entram sempre.

### Padrões novos

- Zonas ligadas por padrão; o mosaico continua desligado (nenhuma janela
  muda de lugar sozinha). Quem desligou as zonas tem `Zones=false` gravado
  e continua assim; layouts e configurações existentes não mudam.
- Sem layout escolhido, o padrão vem do formato do monitor: `ultrawide` a
  partir de 21:9, `portrait` num monitor em pé, metades nos outros. As
  preferências oferecem "Automático".

### Dockapp

- Clique esquerdo alterna Zonas e Mosaico; o do meio desliga e religa o
  último modo; a roda troca o layout; o direito abre o menu. Tudo
  configurável em `[Dockapp]` e nas preferências.
- O ladrilho mostra a miniatura do layout e duas teclas com LED: Z (zonas,
  verde) e M (mosaico, âmbar); nenhuma acesa, desligado. Um balão discreto
  diz o modo e o layout a cada troca (X11); no Wayland a roda mostra uma
  prévia breve das zonas.
- Menu no estilo do Window Maker, com submenus: modo, layout, algoritmo do
  mosaico, desfazer, refazer, restaurar, organizar, flutuante/mosaico,
  configurações (editor, preferências, atalhos, regras, monitores), ajuda
  e "Tudo flutuante agora", a saída de emergência.
- No Big WindowMaker o ladrilho já vem no Dock, na coluna da direita.

### Wayland igual ao X11

- Seletor Super+Z: o teclado inteiro vai para ele (grab no compositor);
  números, setas, Enter, Tab, Esc e clique numa zona.
- Focar a janela ao lado (Super+Alt+setas).
- Desfazer e refazer (Super+Ctrl+Backspace, com Shift para refazer).
- Regras por aplicativo pelo `app_id` (Wayland) ou pela classe e instância
  do WM_CLASS (XWayland), nunca só pelo título: flutuante, mosaico, zona,
  ignorar, e o monitor e a área de trabalho em que a janela abre. Diálogos
  (com janela-mãe, modais) ficam fora do mosaico e das zonas.
- Ativação só com o modificador, BSP com árvore persistente, proporção da
  principal pelo mouse (redimensionar a janela) e células do mosaico ao
  arrastar uma janela do mosaico.
- Um movimento rápido do mouse não termina mais o arrasto de uma janela no
  wlmaker (antes, um evento que tirasse o ponteiro de cima da barra de
  título encerrava o movimento onde ele estava).
- `windows -l` traz o `app_id`; `status` traz a escala de cada saída.

### Histórico, foco e regras (os dois ambientes)

- Histórico no núcleo, com refazer: encaixes, trocas de layout, modo,
  mosaico ligado/desligado, algoritmo, proporção da principal, trocas de
  lugar e flutuar. Profundidade em `HistoryDepth` (20); cada passo guarda
  só a geometria e os estados das janelas tocadas (56 bytes por janela).
  Janelas fechadas são esquecidas; uma geometria de um monitor
  que saiu volta para dentro do mais perto.
- Foco espacial determinístico: a janela mais natural na direção, sem
  saltar para uma alinhada distante quando há uma ao lado; na borda,
  `FocusEdge`: `cross` (segue para o monitor ao lado), `stop` ou `wrap`.
- Regras: `Action=none` (só o monitor ou a área de trabalho), `Monitor` e
  `Workspace` levam a janela ao abrir, `ignore` tira a janela de tudo,
  `tile` vale até para janelas fixas em todas as áreas.

### Monitores

- X11: além de `RRScreenChangeNotify`, as mudanças de CRTC e de saída
  (monitor desligado sem mudar o tamanho da tela, outro principal,
  reorganização) refazem os monitores, uma vez por lote; janelas que
  ficaram fora de todos os monitores voltam para o mais perto.
- X11: uma janela encaixada num monitor que mudou de resolução volta para
  a mesma zona, refeita na geometria nova (antes ficava com o tamanho
  antigo e podia cobrir o Dock).

### Tela de bloqueio

- X11: o seletor e o menu do dockapp fecham sozinhos depois de 30 s
  parados, soltando teclado e ponteiro (antes, esquecidos abertos,
  impediam a tela de bloqueio de pegar o teclado).
- Wayland: com o seletor aberto, a sessão bloqueada recebe as teclas (a
  senha); antes o seletor as consumia (patch 0117 do wlmaker).

### Comandos

- Novos: `mode zones|tiling|off|toggle|enable`, `redo`, `overlay`
  (diagnóstico), `prefs PÁGINA`; `status` mostra a janela ativa.

### Testes e medições

- 931.773 verificações no núcleo (histórico, foco, modos, layout
  automático); 52 no X11 (painel de layouts, desfazer/refazer com o
  layout, seletor parado fecha sozinho); 45 no Wayland (seletor, foco,
  regras pelo app_id, modos, BSP, diálogo, movimento rápido, painel,
  seletor aberto durante o bloqueio).
- Valgrind (Memcheck): núcleo, serviço X11 durante o teste funcional e
  wlmaker com as zonas durante o teste do Wayland, sem nenhum acesso
  inválido nem memória perdida do nosso código.
- Desempenho igual ao da 0.2: 0,77 MiB em repouso, nenhuma acordada,
  mosaico de 50 janelas em 6,6 ms, overlay em 11,4 ms (2,9 ms só com o
  painel), encaixe em 25 µs.

### wlmaker (pacote do Big WindowMaker)

- 0110: a janela guarda o `app_id` ou o WM_CLASS e se é diálogo.
- 0111: a área de trabalho segura o ponteiro durante mover e redimensionar
  e avisa o fim de um redimensionamento.
- 0112: grab de teclado para partes modais do compositor.
- 0113: seletor, foco, desfazer/refazer, regras, painel de layouts.
- 0114-0116: textos em pt_BR, menu do dockapp e estilo dos ícones da
  bandeja.
- 0117: o seletor larga o teclado quando a sessão é bloqueada.

## 0.2.0 — 2026-11-05

Zonas iguais com gap, serviço e editor mais firmes, mouse de canhoto e
documentação completa. Os achados vieram de uma revisão do código, do
analisador estático do gcc, dos sanitizers e do uso numa sessão real do Big
WindowMaker (X11 e Wayland, numa VM) e num computador com três monitores.

### Zonas e mosaico

- Zonas de mesmo peso ficam do mesmo tamanho quando há gap: o espaço é
  dividido depois de descontar os gaps. Antes, a zona do meio perdia um gap a
  mais (terços de 3440 px saíam 1140/1136/1140; agora 1139/1138/1139). Os
  pesos valem para o tamanho da zona.
- Mosaico: uma janela que não cabe na célula sai uma por vez, a que está
  mais longe de caber primeiro, e o layout é refeito. Antes, todas as que não
  cabiam saíam juntas, até as que caberiam depois.
- Mosaico: janelas não ficam presas no mosaico depois de trocar monitores;
  sombrear ou maximizar não muda mais a proporção da principal; mais de 256
  janelas no mesmo monitor não usam mais retângulos sem valor.
- Wayland: as áreas de trabalho são contadas a partir de 1, como no
  `[Workspace N]` (antes `[Workspace 2]` valia na primeira).

### Serviço e comandos

- Arrasto com os botões trocados (mouse de canhoto): o botão 1 lógico vem do
  servidor X. O soltar do botão é sempre tratado, então o arrasto não fica
  mais preso depois de um menu ou do seletor.
- Programas abertos pelo serviço (preferências, editor, Sobre) não herdam
  mais os sinais bloqueados e fecham normalmente.
- O serviço e as preferências não apagam mais as mudanças um do outro (trava
  ao gravar); links simbólicos da configuração são mantidos; espaços nas
  pontas, tab e quebras de linha sobrevivem à gravação.
- Um cliente que conecta e não manda nada não trava mais o serviço; no
  wlmaker o socket é lido pelo laço de eventos e nunca bloqueia o
  compositor. O cliente confere o dono do socket.
- Fim da sessão X11: o socket de controle é apagado. `zones on` com o serviço
  parado sobe o mesmo binário, não o primeiro do `PATH`.
- Troca de layout de teclado (`setxkbmap`) refaz os atalhos.
- Seletor (Super+Z): Tab troca o layout do monitor mostrado; não herda mais a
  prévia do editor.
- Restaurar todas as janelas é um passo só no desfazer.
- Novos: `wmake-zones help` e `wmake-zones windows -l` (monitor, zona,
  mosaico e geometria, nos dois ambientes).

### Editor

- Teclas ignoradas durante o arrasto de uma divisória (desfazer ou excluir
  nesse momento podia usar memória já liberada).
- Divisões limitadas à profundidade que o leitor de layouts aceita: um layout
  salvo não é mais descartado ao carregar.

### Empacotamento e documentação

- Página de manual `wmake-zones(1)` e metadados AppStream (validados no
  `meson test`).
- Mensagens da linha de comando em inglês com tradução pt_BR completa
  (233 mensagens).
- README novo com capturas da sessão real; documentação de testes,
  desempenho e monitores atualizada.
- Testes: 925.058 verificações no núcleo (iguais em -O0, -O2, ASan e UBSan),
  40 no X11 e 15 no Wayland.

### wlmaker (pacote do Big WindowMaker)

- 0107: socket de controle lido pelo laço de eventos; `windows` com as
  colunas do X11.
- 0108: ícones fora das pastas XDG não são mais procurados na árvore de
  compilação (no pacote, um diretório de `/tmp` que qualquer usuário poderia
  criar).
- 0109: áreas de trabalho contadas a partir de 1.
- O menu `RootMenuDebian.plist` instalado não aponta mais para o diretório
  de compilação.

## 0.1.0 — 2026-11-04

Primeira versão: zonas ao arrastar e pelo teclado, mosaico automático com
oito algoritmos, quinze layouts, editor visual, preferências, dockapps para
o X11 e o wlmaker, regras por aplicativo, configuração por monitor e área de
trabalho, e o módulo de zonas dentro do wlmaker.
