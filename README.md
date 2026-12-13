<p align="center">
  <img src="data/icons/wmake-zones.svg" width="96" alt="Ícone do wmake-zones">
</p>

<h1 align="center">wmake-zones</h1>

<p align="center">
  <b>Zonas, mosaico e rolagem de janelas para o Window Maker e o wlmaker.</b><br>
  Flutuante primeiro, organizado quando você quiser. X11 e Wayland.
  Parte do <a href="https://github.com/big-windowmaker">Big WindowMaker</a>.
</p>

<p align="center">
  <a href="https://github.com/big-windowmaker/wmake-zones/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/big-windowmaker/wmake-zones/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/big-windowmaker/wmake-zones/tags"><img alt="Versão 0.6.1" src="https://img.shields.io/badge/vers%C3%A3o-0.6.1-4a5a8a"></a>
  <img alt="Licença GPL-2.0-or-later" src="https://img.shields.io/badge/licen%C3%A7a-GPL--2.0--or--later-4a5a8a">
  <img alt="X11 e Wayland" src="https://img.shields.io/badge/sess%C3%B5es-X11%20%C2%B7%20Wayland-4a5a8a">
</p>

<p align="center">
  <img src="docs/screenshots/x11-painel-layouts.png" width="100%" alt="Big WindowMaker no X11 (0.6.0): o Thunar é arrastado e o painel Organização de janelas mostra as miniaturas dos layouts; parado sobre Principal + pilha, as três zonas desse layout aparecem numeradas na tela, com o Ashyterm e o Kate por baixo">
</p>
<p align="center"><sub>Arrastar uma janela no X11 (0.6.0): primeiro o layout (o painel no alto), depois a zona (os números na tela).</sub></p>

## 📑 Sumário

- [O que é](#-o-que-é)
- [Capturas](#-capturas)
- [X11 e Wayland](#-x11-e-wayland)
- [Instalar](#-instalar)
- [Compilar](#-compilar)
- [Usar](#-usar): [comandos](#comandos), [atalhos](#atalhos), [dockapp](#dockapp), [configuração](#configuração)
- [Desempenho](#-desempenho)
- [Ajuda e problemas](#-ajuda-e-problemas)
- [Contribuir](#-contribuir) · [Créditos](#-créditos) · [Licença](#-licença) · [In English](#-in-english)

## ✨ O que é

O wmake-zones é o organizador de janelas do Big WindowMaker. Ele não troca o gerenciador de janelas: no
X11 o Window Maker continua decorando, focando e empilhando, e no Wayland o wlmaker continua sendo o
compositor. O wmake-zones só decide **onde** as janelas ficam, e só quando você pede.

**Três modos, uma tecla para cada no ladrilho do Dock:** **Z**onas (organizar à mão, soltando a janela
numa região), **M**osaico (organização automática) e **R**olagem (uma faixa de colunas mais larga que a
tela, como no niri). As zonas vêm ligadas: as janelas continuam flutuando como no Window Maker tradicional
e só mudam de lugar quando você as solta numa zona. **Cada modo lembra a própria organização**: trocar de
modo e voltar põe cada janela onde estava. O clique do meio desliga tudo (e, desligado, nenhum processo
fica rodando no X11).

| Recurso | O que faz |
|---|---|
| **Primeiro o layout, depois a zona** | Ao arrastar uma janela, um painel no estilo dos menus do Window Maker mostra as miniaturas dos layouts. Pare o ponteiro sobre uma e as zonas dela aparecem no monitor; ou solte direto numa zona da miniatura. Tudo no mesmo arrasto. |
| **Zonas ao arrastar** | Painéis chanfrados do OpenStep, translúcidos com um compositor e em contorno (o destino em listras) sem ele. Perto da fronteira entre duas zonas, o alvo é a união delas. **Esc** cancela e devolve a janela; uma janela encaixada arrastada para fora mantém o tamanho que você deu a ela (`RestoreSizeOnUnsnap` traz o comportamento antigo). |
| **Rolagem** | As janelas viram colunas de uma faixa mais larga que a tela; abrir uma janela acrescenta uma coluna ao lado da ativa **sem redimensionar as outras**. Colunas com várias janelas, larguras de 25% a 100%, centralizar, rolar sem mudar o foco, arrastar para reordenar. No wlmaker a faixa é contínua: a coluna ao lado aparece pela metade, recortada, e as colunas podem ter abas. No X11 só colunas inteiras aparecem: as outras esperam fora de todos os monitores, sem vazar para o vizinho, com ou sem compositor. Focar uma coluna escondida (Alt+Tab, lista de janelas) rola até ela. |
| **Visão geral, gestos e áreas dinâmicas** (Wayland) | Todas as áreas de trabalho uma sobre a outra, ao vivo, com clique, teclas e arrasto entre áreas; três dedos no touchpad rolam a faixa e trocam de área, quatro abrem a visão geral; sempre uma área vazia no fim; animações em quatro perfis; os atalhos do niri como opção. |
| **Memória por modo** | Zonas, Mosaico, Rolagem e desligado guardam cada um a sua organização: posição, tamanho, zona, maximização, as colunas e a ordem da faixa. Z, M, R e Z de novo devolvem cada janela exatamente onde estava; janelas abertas no meio do caminho ganham um lugar sem desarrumar as outras. |
| **Ctrl+Alt + mouse** | Botão esquerdo move, direito redimensiona pelo canto mais perto, de **qualquer ponto** da janela, sem procurar a barra de título; o clique não chega ao aplicativo (não seleciona texto nem aperta botões). Com as zonas, o encaixe funciona como num arrasto pela barra; na Rolagem, reordena as colunas. |
| **Mosaico automático** | Oito algoritmos: principal + pilha, colunas, linhas, grade, BSP (árvore persistente), monóculo, espiral e subdivisão. Arrastar uma janela sobre outra troca as duas; puxar a borda da principal muda a proporção; desligar devolve cada janela ao lugar de antes. Janelas que não cabem na célula (tamanho mínimo grande, como em GTK4) e diálogos ficam flutuando, e as Preferências mostram o motivo. |
| **Desfazer e refazer** | Encaixes, trocas de layout e de modo, o mosaico, trocas de lugar e a proporção da principal (20 passos por padrão). |
| **Teclado** | Super+Z escolhe a zona, Super+Alt+setas foca a janela ao lado, Super+Ctrl+setas move entre zonas e monitores; [todos os atalhos](#atalhos) se trocam. |
| **Regras por aplicativo** | Pelo `app_id` (Wayland) ou pelo WM_CLASS (X11 e XWayland): sempre flutuante, sempre no mosaico, numa zona fixa, num monitor ou numa área de trabalho, ou fora de tudo. |
| **Quinze layouts prontos** | Metades, quadrantes, terços, principal + pilha, grades, 70/30, ultrawide, desenvolvimento, tela pequena e retrato. O padrão vem do formato do monitor (ultrawide a partir de 21:9, retrato em pé, metades no resto). Um **editor visual** no feitio do WPrefs cria os seus. |
| **Por monitor e por área de trabalho** | Layout, mosaico e algoritmo próprios. Cada monitor tem a sua área útil, sem cobrir o Dock, o Clip e o Dock com Abas; monitores conectados e desconectados são acompanhados. |
| **Dockapp** | O ladrilho do Dock mostra o modo em uso (as zonas, quatro janelas de exemplo na disposição do algoritmo ou as colunas da faixa) e troca o modo com as teclas Z, M e R; um clique na tela passa ao próximo layout, algoritmo ou largura de coluna ([detalhes](#dockapp)). |
| **Leve** | No X11, um processo de 0,8 a 2,9 MiB que não acorda em repouso; no Wayland, um módulo do próprio wlmaker, sem XWayland. |

## 📸 Capturas

A legenda de cada captura diz de que versão do wmake-zones ela é.

### Rolagem

| | |
|---|---|
| ![Rolagem no X11 (0.6.0): o Ashyterm com o wmake-zones status e o Thunar como duas colunas de meia tela; o Kate e a Calculadora esperam fora da tela, e o ladrilho do Dock mostra a tecla R acesa, a coluna ativa clara e a seta para as colunas escondidas à direita](docs/screenshots/x11-rolagem.png) | ![Rolagem contínua no Wayland (0.6.0): colunas de 40% da tela; o gedit aparece pela metade, recortado na borda esquerda, ao lado do Minas e do Mahjongg inteiros](docs/screenshots/wayland-rolagem.png) |
| X11 (0.6.0): duas colunas inteiras na tela, as outras esperando ao lado | Wayland (0.6.0): a faixa contínua, com a coluna do gedit pela metade (wlmaker aninhado) |

<p align="center">
  <img src="docs/screenshots/prefs-rolagem.png" width="70%" alt="Preferências do wmake-zones na página Rolagem: largura de uma coluna nova, larguras de Aumentar e Diminuir, onde a janela nova abre, colunas que não enchem a tela e espaçamento">
</p>
<p align="center"><sub>Preferências (0.6.0), página Rolagem: a largura das colunas, onde a janela nova abre e o espaçamento.</sub></p>

### X11 (Window Maker)

| | |
|---|---|
| ![Mosaico automático no X11 (0.6.0): o Ashyterm com o wmake-zones status à esquerda, dois Thunar empilhados à direita; Dock, Clip e Dock com Abas livres](docs/screenshots/x11-mosaico.png) | ![Sem compositor: o Thunar é arrastado para a zona 1, que fica em listras; as zonas 2 e 3 aparecem em contorno, e o painel de layouts continua no alto](docs/screenshots/x11-zonas-sem-compositor.png) |
| Mosaico automático (0.6.0): principal + pilha na área útil, sem cobrir o Dock | Sem compositor (0.4.1): contornos, e o destino em listras |
| ![Seletor de zonas no X11: as três zonas do layout Principal + pilha numeradas sobre as janelas, a zona atual em listras](docs/screenshots/x11-seletor.png) | ![Menu do dockapp no X11, no estilo dos menus do Window Maker, com o submenu Algoritmo do mosaico aberto](docs/screenshots/dockapp-menu.png) |
| Seletor (0.4.1): Super+Z ou `wmake-zones picker` escolhe a zona pelo teclado | Menu do ladrilho (0.4.1), no clique direito: modos, layout, algoritmo, desfazer e configurações |

### Wayland (wlmaker)

| | |
|---|---|
| ![Painel de layouts no Wayland, desenhado pelo wlmaker: parado sobre Principal + pilha, as três zonas aparecem numeradas](docs/screenshots/wayland-painel-layouts.png) | ![Zonas no Wayland: o gedit é arrastado e a zona 3 fica destacada em translúcido](docs/screenshots/wayland-zonas.png) |
| O mesmo painel, desenhado pelo próprio compositor (0.4.1) | Zonas translúcidas (0.4.1): o wlmaker não precisa de compositor à parte |
| ![Mosaico no Wayland: principal + pilha, com o wmake-zones status mostrando backend=wlmaker](docs/screenshots/wayland-mosaico.png) | ![Seletor Super+Z no Wayland: zonas numeradas e a dica 1 a 9 ou setas, Enter encaixa, Tab troca o layout, Esc cancela](docs/screenshots/wayland-seletor.png) |
| Mosaico (0.4.1): principal + pilha no wlmaker | Seletor (0.4.1) com a dica de teclado embaixo |

### Preferências e editor

| | |
|---|---|
| ![Preferências do wmake-zones na página Geral: o modo Zonas, o layout Principal + pilha desenhado, o botão Editar zonas e, embaixo, Comportamento](docs/screenshots/preferencias.png) | ![Preferências na página Mosaico: algoritmo, posição e tamanho da área principal, janelas na principal, espaço entre as janelas, margem e sem espaçamento com uma janela só](docs/screenshots/preferencias-mosaico.png) |
| `wmake-zones-prefs` (0.6.0): as seções do WPrefs (Geral, Zonas, Mosaico, Rolagem, Monitores, Aparência, Atalhos, Regras, Avançado) | Mosaico (0.6.0): algoritmo, área principal e espaçamento |

<p align="center">
  <img src="docs/screenshots/editor.png" width="70%" alt="Editor de zonas com o layout Principal + pilha: a zona 1 selecionada, botões para dividir, renomear, excluir, importar e exportar, e o espaçamento">
</p>
<p align="center"><sub>Editor de zonas (0.4.1; <code>wmake-zones-prefs --editor</code> ou Super+Alt+Z): dividir, mover a divisória, dar nome, importar e exportar.</sub></p>

## 💻 X11 e Wayland

O núcleo (`libwmake-zones-engine.a`: layouts, mosaico, histórico, configuração) é o mesmo nos dois. Muda
quem aplica a geometria: no X11, o serviço `wmake-zones` pede ao Window Maker; no Wayland, o wlmaker do Big
WindowMaker liga no núcleo e faz tudo dentro do compositor.

| | X11 (Window Maker) | Wayland (wlmaker) |
|---|---|---|
| Quem organiza | serviço `wmake-zones` (sobe com as zonas ou o mosaico; desligado, sai) | o próprio wlmaker (patches do pacote `wlmaker`, a partir do 0104) |
| Primeiro o layout, depois a zona; Esc; união de zonas | ✅ | ✅ |
| Zonas translúcidas | com um compositor (picom); sem ele, contornos e listras | ✅ sempre (desenhadas pelo compositor) |
| Mosaico (8 algoritmos, BSP persistente), troca por arrasto, proporção pelo mouse | ✅ | ✅ |
| Seletor Super+Z, focar ao lado, desfazer e refazer | ✅ | ✅ (o seletor cede o teclado à tela de bloqueio) |
| Mover entre zonas e monitores pelo teclado | ✅ | ✅ |
| Regras por aplicativo | WM_CLASS | `app_id`; WM_CLASS no XWayland |
| Layouts por monitor e por área de trabalho | ✅ (monitores pelo RandR ou pelo Xinerama) | ✅ (com a escala de cada saída) |
| Atalhos | do serviço; trocam em *Preferências > Atalhos* | ação `Zones` no `Config.plist` do wlmaker |
| Rolagem: faixa contínua (coluna pela metade), abas nas colunas | só colunas inteiras | ✅ |
| Rolagem com vários monitores: uma faixa em cada ou todos juntos | uma faixa em cada | `[Scroll] Monitors=joined` ou *Preferências > Rolagem* |
| Visão geral, gestos do touchpad, áreas dinâmicas, animações | não | ✅ (*Preferências > Rolagem*) |
| `wmake-zones events` (uma linha JSON por mudança) | não | ✅ |
| Atalhos do niri, somados a esses | não | `[ScrollKeys] Profile=niri` ou *Preferências > Rolagem* |
| Dockapp | `wmake-zones --dockapp` | `wmake-zones-wl`, nativo, com o mesmo visual |
| Encaixe nas bordas do próprio WM | o `WindowSnapping` do Window Maker fica desligado enquanto as zonas estão ativas (`--reset` devolve) | não se aplica |

Os comandos do terminal são os mesmos nas duas sessões: o cliente fala com quem organiza por um socket em
`$XDG_RUNTIME_DIR/wmake-zones/`. Cada item da tabela tem teste funcional que sobe o Window Maker ou o
wlmaker ([o que cada teste cobre](docs/testing.md)).

## 📥 Instalar

**No Big WindowMaker ele já vem instalado** pela ISO (é dependência do `big-wm-session`).

Em outro Manjaro ou BigLinux, ative o repositório assinado `[big-wm]` (o passo a passo completo está no
[README do repositório](https://github.com/big-windowmaker/repo#ativar)):

```sh
curl -fsSLO https://raw.githubusercontent.com/big-windowmaker/repo/main/keys/big-wm.asc
gpg --show-keys big-wm.asc      # 2F36 D64F 633B BA80 052F  4893 4AF5 FC29 61C2 E4AF
sudo pacman-key --add big-wm.asc
sudo pacman-key --lsign-key 2F36D64F633BBA80052F48934AF5FC2961C2E4AF
```

Em `/etc/pacman.conf`, **antes** do primeiro repositório (`[core]`, ou `[biglinux-priority]` no
BigLinux):

```ini
[big-wm]
SigLevel = Required
Server = https://github.com/big-windowmaker/repo/releases/download/$arch
```

Depois:

```sh
sudo pacman -Syu big-wm-keyring
sudo pacman -S wmake-zones
```

Zonas e mosaico no Wayland precisam do `wlmaker` do Big WindowMaker, que vem do mesmo repositório.

| Pacote | Para quê |
|---|---|
| `libx11`, `libxi` (XInput 2.1), `libxrandr`, `libxinerama`, `libxext` (Shape), `libxrender`, `libxft`, `fontconfig` | serviço X11, overlay e dockapp |
| `gtk3`, `glib2`, `at-spi2-core` | preferências e editor (só enquanto abertos); o nome de cada controle no leitor de tela |
| `wayland`, `cairo` | dockapp nativo do wlmaker |
| `glibc`, `hicolor-icon-theme` | base e ícones |
| `windowmaker` (opcional) | sessão X11; o `wdread`/`wdwrite` dele ligam e desligam o `WindowSnapping` |
| `wlmaker` do Big WindowMaker (opcional) | zonas e mosaico na sessão Wayland |
| `picom` (opcional) | zonas translúcidas no X11 |

Remover: `wmake-zones --reset` (devolve o `WindowSnapping` ao Window Maker) e depois
`sudo pacman -R wmake-zones`. A configuração do usuário fica em `~/.config/wmake-zones/`.

## 🔧 Compilar

Para compilar: `meson`, `gcc`, `pkgconf`, `wayland-protocols`, `librsvg` (ícones PNG do Dock),
`gettext` e as bibliotecas de [Instalar](#-instalar).

```sh
git clone https://github.com/big-windowmaker/wmake-zones.git
cd wmake-zones
meson setup build --prefix=/usr
meson compile -C build               # build/wmake-zones, build/wmake-zones-prefs e build/src/wayland/wmake-zones-wl
meson test -C build                  # tudo; o Wayland pula sem o wlmaker das zonas
WLMAKER=/caminho/wlmaker meson test -C build --suite wayland
meson install -C build --destdir "$PWD/destino"   # ver o que seria instalado
sudo meson install -C build                       # instalar no sistema
```

Use `--prefix=/usr`: com o prefixo padrão (`/usr/local`), o autostart vai para `/usr/local/etc/xdg/autostart`,
que a sessão não lê.

| Opção do Meson | Padrão | Efeito |
|---|---|---|
| `x11` | auto | serviço X11 e dockapp do Window Maker |
| `prefs` | auto | preferências e editor (GTK 3) |
| `wayland_dockapp` | auto | dockapp nativo do wlmaker |
| `engine_lib` | true | instala o núcleo estático e o `.pc` para o wlmaker |
| `nls`, `tests` | true | traduções e testes |

Os testes `wayland-functional` e `wayland-scroll` usam o cliente `wmake-zones`, que só existe com o X11:
num build com `-Dx11=disabled` a suíte `wayland` fica só com o `wayland-strip`, que fala direto com o socket
do wlmaker.

Os testes funcionais sobem o próprio Xvfb, com o Window Maker ou o wlmaker dentro, mandam as entradas
para ele e pulam (SKIP) sem as ferramentas:

| Teste | Verificações | O que cobre |
|---|---|---|
| `engine` | 1,05 milhão | layouts, mosaico, faixa e visualização contínua, foco espacial, histórico e INI; também com sanitizers no CI |
| `x11-functional` | 56 | arrasto, Esc, painel de layouts, seletor, mosaico, regras, repouso e PSS |
| `x11-multimonitor` | 17 | dois heads no Xephyr (`+xinerama`): mosaico por monitor, Dock que aparece e some |
| `x11-dockapp` (e `-noshape`) | 35 | modos pelos pixels, teclas Z, M e R e as bordas delas, a borda de arrastar, menu e arrasto para o Dock |
| `x11-scroll` | 43 | Rolagem no Window Maker: colunas inteiras, foco, larguras, memória por modo |
| `wayland-functional` | 53 | o mesmo no wlmaker aninhado, com janelas GTK nativas |
| `wayland-scroll` | 32 | Rolagem, memória por modo e Ctrl+Alt dentro do wlmaker |
| `wayland-strip` | 67 casos | a faixa contínua: recorte, grupos, abas, foco, monitores, áreas dinâmicas, visão geral, gestos, eventos e memória |
| `metainfo`, `po` | | AppStream (`appstreamcli`) e catálogos de tradução |

Para os testes: `xorg-server-xvfb`, `xorg-server-xephyr`, `windowmaker`, `xdotool`, `xorg-xprop`,
`xorg-xwininfo`, `xterm`, `imagemagick`, `python-gobject`, `python-xlib`, `python-pillow`, `appstream` e
`gettext` (sem o `xgettext`, o `msgcmp` e o `msgfmt`, o teste `po` pula); no Wayland, `grim` e `wlr-randr`,
e para os gestos falsos um compilador C e os cabeçalhos do `wlroots0.20`. Detalhes em
[Testes](docs/testing.md).

**Pacote do Arch/Manjaro.** O PKGBUILD fica no repositório
[big-windowmaker/packages](https://github.com/big-windowmaker/packages/tree/main/wmake-zones) e compila a
tag da versão; `WMAKE_ZONES_SOURCE` troca a fonte, por exemplo para o commit atual do seu clone:

```sh
git clone https://github.com/big-windowmaker/packages
cd packages/wmake-zones
WMAKE_ZONES_SOURCE="git+file:///caminho/do/wmake-zones#commit=$(git -C /caminho/do/wmake-zones rev-parse HEAD)" makepkg -sif
```

O makepkg clona o repositório local, então o pacote leva só o que já foi **commitado**. O `#commit=` fixa o
commit atual mesmo com um espelho antigo em cache, e o `-f` refaz o pacote, que mantém a mesma versão. Se
antes você compilou com a fonte padrão, apague o espelho `packages/wmake-zones/wmake-zones/` (e `src/`);
senão o makepkg para com "não é um clone de".

## 🚀 Usar

No Big WindowMaker tudo já vem pronto: as zonas ligadas e o ladrilho no Dock. O resto se ajusta pelo
ladrilho, pelo menu do Big WindowMaker (**Configurações > Organização de janelas** ou **Áreas de trabalho >
Organização de janelas**: ligar as zonas e o mosaico, próximo layout, restaurar, **Editar zonas...** e
**Preferências...**), pelas preferências (`wmake-zones-prefs`) ou pelo terminal.

### Comandos

```sh
wmake-zones mode toggle         # Zonas -> Mosaico -> Rolagem
wmake-zones mode scroll         # Rolagem (zones, tiling, off; sobe o serviço no X11)
wmake-zones mode enable         # desliga / religa o último modo (o clique do meio)
wmake-zones zones on            # zonas ao arrastar (sobe o serviço no X11)
wmake-zones layout thirds       # halves, quarters, thirds, main-stack, grid-3x3...
wmake-zones layouts             # os layouts disponíveis, com a árvore de cada um
wmake-zones autotile on         # mosaico automático
wmake-zones algorithm bsp       # master, columns, rows, grid, bsp, monocle, spiral, dwindle
wmake-zones snap 2              # a janela ativa na zona 2
wmake-zones picker              # escolher a zona pelo teclado (Super+Z)
wmake-zones status              # estado, monitores, áreas úteis e layouts
wmake-zones windows -l          # janelas: monitor, zona, mosaico, geometria e aplicativo
wmake-zones windows -d          # por que cada janela está (ou não) no mosaico
wmake-zones undo                # desfaz a última organização (redo refaz)
wmake-zones scroll first        # Rolagem: primeira coluna (last, left, right, center)
wmake-zones column width 33%    # Rolagem: largura da coluna ativa (+ e - andam no ciclo)
wmake-zones column merge        # Rolagem: junta à coluna da esquerda (split separa)
wmake-zones column tabbed toggle  # wlmaker: abas na coluna ativa (full, expand, height...)
wmake-zones workspace next      # wlmaker: próxima área (move-window, move-column, add, name...)
wmake-zones monitor focus right # wlmaker: o monitor ao lado (move-window, move-column)
wmake-zones overview toggle     # wlmaker: visão geral de todas as áreas
wmake-zones events              # wlmaker: uma linha JSON por mudança, até ele sair
wmake-zones prefs               # preferências (editor abre o editor de zonas)
wmake-zones --reset             # desliga tudo e devolve o WindowSnapping ao Window Maker
wmake-zones help                # todos os comandos
```

A página de manual (`man wmake-zones`) descreve todos, inclusive `move`, `swap`, `focus`, `restore`,
`float`, `promote`, `grow`, `shrink`, `arrange`, `preview` e `reload`.

### Atalhos

| Atalho | Ação |
|---|---|
| Super+Z | Escolher a zona da janela ativa (1 a 9, setas, Enter; Tab troca o layout) |
| Super+Shift+Z | Ligar/desligar o mosaico automático |
| Super+Shift+R | Rolagem |
| Super+Alt+Z | Editor de zonas |
| Super+Ctrl+Z | Próximo layout |
| Super+Ctrl+setas | Mover a janela para a zona ao lado (ou para o monitor ao lado) |
| Super+Alt+setas | Focar a janela ao lado (na Rolagem, a coluna ou a janela da coluna) |
| Super+Shift+setas | Trocar de lugar no mosaico (na Rolagem, mover a coluna) |
| Super+Ctrl+0 | Restaurar tamanho e posição |
| Super+Ctrl+F | Tirar do mosaico / devolver |
| Super+Ctrl+Enter | Tornar a janela principal |
| Super+Ctrl+= / − | Aumentar / diminuir a área principal (na Rolagem, a largura da coluna) |
| Super+Ctrl+Home / End | Rolagem: primeira / última coluna |
| Super+Ctrl+C | Rolagem: centralizar a coluna ativa |
| Super+Ctrl+[ / ] | Rolagem: juntar à coluna da esquerda / tirar a janela da coluna |
| Ctrl+Alt + arrastar | Mover (botão esquerdo) ou redimensionar (direito) de qualquer ponto da janela |
| Super+Ctrl+Backspace | Desfazer a última organização |
| Super+Ctrl+Shift+Backspace | Refazer |

No X11 os atalhos se trocam em *Preferências > Atalhos* (seção `[Keys]` do arquivo; vazio desliga); no
Wayland, no `Config.plist` do wlmaker (ação `Zones`). Um atalho que outro programa já usa não é tomado e
aparece como conflito no `status`.

### Dockapp

<p align="center">
  <img src="docs/screenshots/dockapp.png" width="512" alt="Ladrilho do X11 em cada modo, no estilo dos outros dockapps (borda do ladrilho, tela afundada com LED ciano, teclas cinza): Zonas com as duas metades numeradas e a tecla Z verde; Mosaico com as janelas e a tecla M amarela; Rolagem com a coluna ativa acesa, colunas escondidas à esquerda e a tecla R azul-claro; desligado com o sinal de pausa">
  <br>
  <img src="docs/screenshots/wayland-dockapp.png" width="512" alt="O ladrilho nativo do wlmaker nos mesmos quatro estados, com o mesmo visual">
</p>
<p align="center"><sub>Em cima, o ladrilho do X11; embaixo, o do wlmaker (0.5.2). Zonas, Mosaico, Rolagem e desligado.</sub></p>

| Ação | Efeito |
|---|---|
| Clique esquerdo na tela | a próxima opção do modo: o layout nas Zonas, o algoritmo no Mosaico, a largura da coluna ativa na Rolagem; desligado, religa (`[Dockapp] LeftClick` muda) |
| Clique do meio | desliga e religa o último modo |
| Roda | troca o layout (Zonas), o algoritmo (Mosaico) ou a coluna em foco (Rolagem) |
| Teclas Z, M e R | escolhem o modo (Z verde, M amarelo, R azul-claro quando acesas); a acesa desliga |
| Borda, vão e moldura das teclas | arrastar o ladrilho (Dock, Clip, gaveteiro), como nos outros dockapps |
| Clique direito | o menu: modos, layout, algoritmo, desfazer, refazer, restaurar, organizar, configurações |

No modo Mosaico a tela mostra quatro janelas de exemplo na disposição do algoritmo do monitor, na proporção
da área útil; um ladrilho por algoritmo (0.5.2):

<img src="docs/screenshots/dockapp-algoritmos.png" alt="Oito ladrilhos do X11 no modo Mosaico: principal + pilha, grade, colunas, linhas, monóculo, BSP, subdivisão e espiral">

### Configuração

Tudo se ajusta nas preferências; o arquivo é `~/.config/wmake-zones/wmake-zones.conf` (INI, compatível com
GKeyFile):

```ini
[General]
Zones=true
Layout=main-stack
Gap=6

# Um monitor com layout próprio
[Monitor HDMI-A-1]
Layout=ultrawide

# Mosaico só na área de trabalho 2
[Workspace 2]
Autotile=true

# Layout do usuário: árvore de divisões com pesos e nomes
[Layout estudo]
Name=Estudo
Tree=H(2"Leitura",1:V(1"Notas",1"Terminal"))

# Regra por aplicativo (app_id no Wayland, WM_CLASS no X11)
[Rule obs]
Class=com.obsproject.Studio
Action=float

# Ladrilho do Dock: o clique esquerdo mostra os layouts em vez de passar ao próximo
[Dockapp]
LeftClick=layouts
```

As mudanças feitas pelo serviço ou pelas preferências preservam comentários e chaves desconhecidas, seguem
links simbólicos (dotfiles) e são gravadas atomicamente. Todas as chaves e os padrões estão em
[Configuração](docs/configuration.md); o exemplo comentado fica em
`/usr/share/doc/wmake-zones/wmake-zones.conf.example`.

## 📊 Desempenho

Medido na 0.5.0 (`tests/perf-x11.sh`, Xvfb com o Window Maker, a mesma máquina e a 0.4.1 para
comparar; [detalhes](docs/performance.md)):

| | 0.4.1 | 0.5.0 |
|---|---|---|
| Memória do serviço X11 (PSS) em repouso | 0,79 MiB | 0,83 MiB |
| Depois do primeiro overlay e de 60 ciclos | 2,95 MiB, estável | 2,99 MiB, estável |
| Repouso (10 s) | zero acordadas, zero tiques | zero acordadas, zero tiques |
| Ligar o mosaico com 10 / 30 / 50 janelas | 1,4 a 3,1 / 5,1 a 5,8 / 7,5 ms | 5,0 a 6,4 / 6,7 a 8,3 / 10,3 a 12,8 ms |
| Overlay das zonas / painel de layouts | 12,9 a 13,5 / 2,8 a 3,2 ms | 12,1 a 12,4 / 2,9 a 3,4 ms |
| Encaixe (pedido ao Window Maker) | 23 a 27 µs | 20 a 22 µs |

Ligar o mosaico custa alguns milissegundos a mais porque cada janela guarda a memória do modo livre
(posição, zona e maximização) na hora: uma vez por troca de modo, sempre abaixo de um quadro de 16 ms. ASan
e UBSan limpos nos testes do X11 e do Wayland.

No Wayland, com a faixa contínua da 0.6.0, a memória do wlmaker na Rolagem ficou até 3% menor que a da
versão anterior (36,1 contra 37,2 MiB com 100 janelas) e, com as zonas desligadas, até 2% maior; o repouso
segue em zero, e abrir uma janela com 250 abertas na Rolagem caiu de 7,7 para 1,8 ms de CPU.

## 🆘 Ajuda e problemas

- **Uma janela não entra no mosaico:** `wmake-zones windows -d` diz o motivo de cada uma (tamanho mínimo
  maior que a célula, diálogo, regra). As Preferências mostram o mesmo.
- **Um atalho não funciona:** outro programa já usa a tecla; o `wmake-zones status` mostra o conflito. No X11,
  troque em *Preferências > Atalhos*; no Wayland, no `Config.plist` do wlmaker.
- **As zonas aparecem só em contorno no X11:** falta um compositor; o picom as deixa translúcidas.
- **Quero o Window Maker como antes:** `wmake-zones --reset` desliga tudo e devolve o `WindowSnapping` ao
  Window Maker.
- **No Wayland, o que mudo nas Preferências não vale:** um valor inválido numa chave que só o wlmaker usa
  (as seções da Rolagem) recusa o arquivo inteiro, e a sessão continua com a configuração anterior. A chave
  errada aparece em `config_error` no `wmake-zones status --json`, e as Preferências avisam e oferecem o
  padrão ([Configuração](docs/configuration.md)).

Ainda com problema? Abra uma [issue](https://github.com/big-windowmaker/wmake-zones/issues) com a sessão
(X11 ou Wayland), a saída de `wmake-zones status` e, se puder, uma captura.

## 🤝 Contribuir

- Código: um *pull request* por assunto, com `meson test -C build` passando e o teste de regressão do que foi
  corrigido; leia o [guia de contribuição](https://github.com/big-windowmaker/.github/blob/main/CONTRIBUTING.md).
- Tradução: `po/pt_BR.po`, com o glossário em `po/glossary/pt_BR.tsv` (o teste `po` confere o catálogo).
- Interface: os testes rodam num Xvfb próprio, com o Window Maker ou o wlmaker, e mandam as entradas para ele.

Documentação: [Arquitetura](docs/architecture.md) · [Backend X11](docs/x11-backend.md) ·
[Backend Wayland](docs/wayland-backend.md) · [Layouts](docs/layouts.md) ·
[Editor de zonas](docs/zones-editor.md) · [Mosaico](docs/auto-tiling.md) ·
[Monitores](docs/multi-monitor.md) · [Configuração](docs/configuration.md) ·
[Desempenho](docs/performance.md) · [Rolagem (desenvolvimento)](docs/scrollable-tiling/README.md) ·
[Testes](docs/testing.md) · [Desenvolvimento](docs/development.md) · [Mudanças](CHANGELOG.md)

## 🙏 Créditos

**Mantenedores do Big WindowMaker:** Rafael Ruscher <rruscher@gmail.com> e
Barnabé Di Kartola <barnabedikartola@gmail.com>.

**Colaboradores:** Rui Santana ([deleterium](https://github.com/deleterium)), pelo estilo LCD do dockapp,
a transparência do ícone e os controles (#9).

**Agradecimentos especiais:** Alfredo Kojima (pelo [Window Maker](https://www.windowmaker.org/) e pelo
legado que inspirou este projeto), Philipp Kaeser (pelo [wlmaker](https://github.com/phkaeser/wlmaker), que
leva a inspiração do Window Maker ao Wayland), Bruno Gonçalves (pelo [BigLinux](https://www.biglinux.com.br/))
e Tales A. Mendonça (pela [BigCommunity](https://communitybig.org)).

O [niri](https://github.com/niri-wm/niri) (Ivan Molodetskikh e colaboradores) é a referência de
comportamento da Rolagem. Nenhum código do niri é usado: a Rolagem do wmake-zones foi escrita do zero em C,
sobre o núcleo comum do X11 e do wlmaker.

## 📄 Licença

GPL-2.0-or-later. Veja [LICENSE](LICENSE). O protocolo de ícones do wlmaker (`src/wayland/protocols/`) é
Apache-2.0, do projeto wlmaker. Os metadados AppStream são CC0-1.0.

## 🌐 In English

**wmake-zones** adds snap zones, automatic tiling and scrollable tiling (a strip of columns wider than the
screen, as in niri, written from scratch in C) to Big WindowMaker, on X11 with Window Maker and on Wayland
with wlmaker, without replacing the window manager: windows keep floating until you drop them on a zone,
and tiling is one click away on the Dock tile. On wlmaker the strip scrolls by the pixel, with tabbed
columns, an overview of every workspace, touchpad gestures and dynamic workspaces. Each mode remembers its
own arrangement, and Ctrl+Alt with the left or right button moves or resizes a window from anywhere in it.

- **Install:** it ships with the Big WindowMaker ISO. On another Manjaro or BigLinux, enable the signed
  [`[big-wm]` repository](https://github.com/big-windowmaker/repo#ativar), then run
  `sudo pacman -S wmake-zones`.
- **Build:** `meson setup build && meson compile -C build && meson test -C build`; the PKGBUILD lives in
  [big-windowmaker/packages](https://github.com/big-windowmaker/packages/tree/main/wmake-zones).
- **Use:** drag a window to see the layouts and zones, press Super+Z to pick a zone, or use the Z, M and R
  keys of the Dock tile; `wmake-zones help` lists every command and `man wmake-zones` describes them.

Maintainers: Rafael Ruscher and Barnabé Di Kartola. Special thanks to Alfredo Kojima (Window Maker), Philipp
Kaeser (wlmaker), Bruno Gonçalves (BigLinux) and Tales A. Mendonça (BigCommunity). License:
GPL-2.0-or-later.
