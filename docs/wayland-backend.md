# Backend Wayland (wlmaker)

Um cliente Wayland comum não pode observar nem mover as janelas dos outros.
Por isso as zonas do Wayland moram **dentro do wlmaker**, como um módulo do
compositor (`src/zones.c` do fork, patches 0104 a 0116 do pacote `wlmaker`), que usa
o mesmo núcleo estático e o mesmo arquivo de configuração do X11.

## Mudanças no toolkit do wlmaker

* `wlmtk_desktop_events_t` ganha `window_move_begin/motion/end`, emitidos
  pela máquina de estados do movimento da área de trabalho
  (`pfsm_move_begin`, `pfsm_move_motion`, `pfsm_reset`), com a janela e a
  posição do ponteiro em coordenadas do layout.
* `wlmtk_window_request_bounding_box()`: põe a janela num retângulo
  **com** a decoração (a mesma conta do maximizar: elemento com borda menos
  o conteúdo) e pede o tamanho do conteúdo.
* `wlmtk_window_get_properties()`.
* `wlmtk_window_set_app_id()`/`get_app_id()`/`get_instance()` (0110): o
  `app_id` do xdg-shell ou, no XWayland, a classe e a instância do
  WM_CLASS (também quando mudam depois, `set_class`);
  `wlmtk_window_set_dialog()`: toplevel com janela-mãe, X11 modal ou do
  tipo diálogo, splash ou utilitário.
* A área de trabalho segura o ponteiro enquanto move ou redimensiona uma
  janela (0111): um evento que leve o ponteiro para fora da janela, antes
  de ela acompanhar, não termina mais o movimento; o fim de um
  redimensionamento vira o sinal `window_resize_end`.
* `wlmim_set_key_grab()` (0112): uma parte modal do compositor recebe
  todos os toques de tecla, antes dos atalhos; as solturas continuam indo
  para os clientes (nenhuma tecla fica presa neles).

## Módulo de zonas

* Overlay: um `wlmtk_panel_t` de tela cheia na camada `OVERLAY` do output,
  com um `wlmtk_buffer_t` desenhado em cairo (o mesmo visual do X11). O
  `pointer_accepts_motion` do buffer devolve falso: o contêiner passa o
  ponteiro para baixo e o arrasto continua. O buffer é solto ao esconder.
* Área útil: `wlmtk_desktop_get_usable_area()` (painéis layer-shell, Dock e
  Clip do wlmaker, patch 0031/0044).
* Esc: um atalho temporário (`wlmim_bind_key`) existe só durante o arrasto.
* Painel de layouts (primeiro o layout, depois a zona): desenhado no mesmo
  buffer do overlay, que não aceita o ponteiro; a miniatura sob o ponteiro
  vem das coordenadas do movimento e um timer (`LayoutDwell`) escolhe a
  que ficou parada.
* Seletor Super+Z: o overlay passa a aceitar o ponteiro (um clique numa
  zona encaixa, fora dela fecha) e o teclado vem pelo grab do `wlmim`.
* Foco ao lado: `wz_focus_pick` sobre as janelas visíveis da área de
  trabalho atual, em todas as saídas (ou só na da janela, `FocusEdge`);
  ativa e levanta a escolhida.
* Histórico: o mesmo do X11 (`wz-history`), com os ponteiros das janelas
  como identificadores; uma janela que sai do mapa é esquecida na hora.
* Regras: na primeira relayout depois de a janela aparecer (o `app_id`
  costuma vir antes do primeiro commit; sem ele, até cinco tentativas).
* Mosaico: janelas redimensionáveis, não minimizadas, que não são
  diálogos nem estão em tela cheia, da área de trabalho atual, por output,
  na ordem em que abriram; um timer de 40 ms agrupa rajadas de eventos.
  BSP com árvore persistente por output e área de trabalho; a proporção da
  principal é de cada conjunto e acompanha o redimensionamento pelo mouse
  (lida 150 ms depois de soltar, quando o cliente já adotou o tamanho).
* Comandos: a ação `Zones` (`(Zones, "move left")` no `KeyBindings` e no
  `RootMenu.plist`) e o socket `$XDG_RUNTIME_DIR/wmake-zones/wayland-<display>.sock`,
  com os mesmos comandos do X11 (`status`, `mode`, `zones`, `autotile`, `layout`,
  `snap`, `move`, `swap`, `focus`, `picker`, `undo`, `redo`, `arrange`,
  `restore`, `restore-all`, `float`, `promote`, `grow`, `shrink`,
  `preview`, `windows`, `overlay`, `prefs`, `reload`...).
* Recarrega com SIGHUP, `ReloadConfiguration` e o comando `reload`.
* Atalhos do niri (`[ScrollKeys] Profile`): ligados depois dos do
  `KeyBindings`, e a busca para no primeiro que casa; as teclas já
  configuradas continuam com a ação delas.

## Dockapp

`wmake-zones-wl`: cliente do protocolo de ícones do wlmaker
(`zwlmaker_icon_manager_v1`), sem XWayland, no Dock do wlmaker
(`Dock.Dockapps` do `State.plist` do Big WindowMaker). Desenho igual ao do
X11 (miniatura do layout em efeito, as janelas do mosaico ou as colunas da
faixa, e as teclas Z, M e R, que escolhem o modo); clique esquerdo na tela
passa à próxima opção do modo (layout, algoritmo ou largura da coluna), o
do meio desliga e religa, a roda troca o layout (ou o algoritmo,
ou a coluna) e pede ao wlmaker uma prévia breve das zonas, o direito abre o menu do
wlmaker com as ações do `Dockapps.plist` (0105, 0115). O estado vem do
arquivo de configuração por inotify e o layout em efeito, do `status`.

## Rolagem e memória por modo (0.5)

* A Rolagem fica no mesmo módulo (`zones.c`): uma faixa (`wz_scroll` do
  núcleo) por saída e área de trabalho; as janelas elegíveis são as do
  mosaico. Colunas fora da visualização vão para depois da caixa do
  `wlr_output_layout` (+256 px): nenhuma saída as mostra.
* A ativação de uma janela (`wlmtk_window_events_t::set_activated`, um
  ouvinte por janela, desligado ao desmapear e ao destruir o módulo) rola a
  faixa até ela.
* Memória do modo livre em `zones_window_t` (`free_box`, `free_zone`,
  `free_max`): guardada ao entrar no mosaico ou na Rolagem, devolvida ao
  voltar às Zonas ou desligar.
* `wlmtk_window_set_drag_modifier()` no toolkit: com `DragModifier`, o
  botão esquerdo começa um movimento e o direito um redimensionamento pela
  borda mais perto; o workspace também encerra o movimento ou o
  redimensionamento quando o botão direito é solto.
* Soltar uma janela da faixa a põe entre as colunas sob o ponteiro;
  redimensioná-la muda a largura da coluna (lida 150 ms depois, como no
  mosaico).

## Faixa contínua, áreas dinâmicas e visão geral (0.6)

* Faixa contínua: as colunas ficam lado a lado numa faixa maior que a
  saída, e a visualização (`wz_view` do núcleo) é um deslocamento dela.
  Uma coluna que sai da área útil é recortada (`wlmtk_element` com recorte,
  sem redimensionar nem esconder o cliente) e só a parte à vista recebe o
  ponteiro. A visualização mexe o mínimo para mostrar a coluna ativa, ou a
  centraliza (`CenterFocused`). Larguras em %, px, ±, `full` e `expand`;
  alturas por janela dentro da coluna.
* Vários monitores: cada saída tem a sua faixa, recortada na área útil dela.
  Com `Monitors=joined`, as faixas são uma só: a área de trabalho vale em
  todas as saídas, e antes de cada layout as colunas que não cabem passam
  inteiras para a saída ao lado (`_flow` em `scroll.c`). Só na ponta
  esquerda da primeira e na direita da última fica coluna fora de vista, e
  só com todas cheias; o foco e o mover atravessam a emenda.
* Abas: uma coluna com abas mostra só a janela ativa, com uma barra de
  títulos acima; clique, roda, arraste e as teclas da coluna trocam a aba.
* Áreas de trabalho por saída, com `Monitors=separate` (o toolkit liga cada uma a uma saída e move
  as janelas junto com ela). Na Rolagem, as dinâmicas: sempre uma vazia no
  fim de cada saída, e a que esvazia some, salvo a nomeada e a que está à
  vista. Janelas e colunas passam de uma área ou saída para outra sem
  desmapear, com o foco, a largura e o grupo. Barras externas as veem e
  trocam pelo `ext-workspace-v1`.
* Visão geral: uma árvore de cena acima das janelas
  (`wlmtk_desktop_set_overview_tree`) com as áreas uma sobre a outra, por
  saída. As janelas aparecem por espelhos dos buffers que o cliente já
  enviou (`mirror.c`): o conteúdo é ao vivo e nada é copiado. Parada, ela
  não gera quadros: os espelhos só mudam de ordem quando a ordem muda.
  Abre pelo comando `overview`, pelo atalho, por um deslize de quatro
  dedos (que ela acompanha) ou pelo canto (`HotCorner`); o teclado vem pelo
  grab do `wlmim`.
* Gestos: os deslizes do touchpad com o número de dedos configurado são do
  compositor (rolar a faixa, trocar de área, visão geral); os outros
  chegam ao programa. A faixa segue os dedos e, com inércia, continua
  depois de soltar até parar numa coluna.
* Animações: rolar a faixa e trocar de área animam pelo perfil de
  `ScrollAnimations`; um comando ou gesto no meio da animação parte de onde
  a faixa está.
* Eventos: um cliente que manda `events` ao socket fica conectado e recebe
  uma linha JSON por mudança (`mode`, `output`, `workspace`, `layout`,
  `focus`). O compositor compara um resumo do estado numa fonte ociosa do
  laço de eventos: uma rajada vira uma linha por tipo, e sem assinantes
  nada é calculado. O dockapp assina os eventos e, a cada um, pergunta o
  `status` e só redesenha se a faixa ou o layout mudou; sem assinatura (o
  socket ainda fechado ou assinantes demais), tenta de novo de 1 s a 1 min.

## Diferenças em relação ao X11

Nas Zonas e no Mosaico, nenhuma no que o usuário faz desde a 0.3 (teste
funcional do Wayland, com o wlmaker de verdade). A Rolagem do wlmaker vai
além da do X11, onde o Window Maker não recorta janelas nem tem áreas por
monitor (teste `wayland-strip.py`):

| Recurso | X11 | Wayland |
|---|---|---|
| Zonas ao arrastar, Esc, restaurar ao desencaixar | sim | sim |
| Primeiro o layout, depois a zona (painel de miniaturas) | sim | sim |
| Ativação só com modificador, pela borda | sim | sim |
| Seletor por teclado (Super+Z) | sim | sim (grab no compositor) |
| Focar janela ao lado (Super+Alt+setas) | sim | sim |
| Desfazer e refazer | sim | sim |
| Mosaico: 8 algoritmos, BSP persistente | sim | sim |
| Ajustar proporção arrastando a borda no mosaico | sim | sim |
| Regras por aplicativo | WM_CLASS | `app_id`; WM_CLASS no XWayland |
| Diálogos fora do mosaico | sim | sim |
| Dockapp: modos, roda, menu | sim (balão) | sim (prévia das zonas na roda; menu do wlmaker) |
| Preferências e editor | GTK 3 | GTK 3 nativo |
| Translucidez | com picom | sempre |
| Rolagem: colunas, grupos, larguras, memória por modo | sim | sim |
| Rolagem: coluna em parte à vista | não (só colunas inteiras) | sim |
| Rolagem: abas, `full`, `expand`, alturas | não | sim |
| Áreas de trabalho dinâmicas e por monitor | não | sim |
| Visão geral, gestos do touchpad, animações | não | sim |
| `events` (notificação das mudanças) | não | sim |

O que continua diferente por natureza: no X11 o Window Maker decora e
move as janelas e o wmake-zones pede (`XMoveResizeWindow`); no Wayland o
módulo está dentro do compositor e pede o tamanho ao cliente. Um diálogo
GTK criado antes de a janela-mãe aparecer não diz quem é a mãe ao
compositor e é tratado como janela comum.
