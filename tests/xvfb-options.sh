# SPDX-License-Identifier: GPL-2.0-or-later
# shellcheck shell=bash disable=SC2034 # quem lê este arquivo usa XVFB_OPTIONS
#
# Lido pelos testes do X11, com XVFB já definido. Sem -crtcs, o Xvfb 26.1
# anuncia pelo RandR um monitor de 1280x1024 seja qual for o -screen, e o
# Window Maker posiciona tudo por ele; o 21.1 não conhece a opção.
XVFB_OPTIONS=()
[[ $("$XVFB" -help 2>&1) == *-crtcs* ]] && XVFB_OPTIONS=(-crtcs 1)
