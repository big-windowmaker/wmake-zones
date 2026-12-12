/* SPDX-License-Identifier: GPL-2.0-or-later
 *
 * wmake-zones: visualização contínua da Rolagem, pixel a pixel.
 *
 * A faixa de colunas (wz-scroll) tem posições próprias, a partir de 0; a
 * visualização é a coordenada da faixa na borda esquerda da área útil (já
 * sem o gap externo). Colunas podem aparecer pela metade: o backend recorta
 * o que passa da área. Por isso este cálculo é só para quem sabe recortar
 * (o wlmaker); no X11 vale wz_scroll_layout, só com colunas inteiras.
 *
 * O limite da área e o tamanho mínimo das janelas valem só na hora de
 * desenhar; a largura e os pesos guardados mudam só a pedido, por
 * wz_view_expand e wz_view_set_height.
 */
#ifndef WZ_VIEW_H
#define WZ_VIEW_H
#include "wz-scroll.h"

typedef struct {
    const wz_scroll_params *p;
    wz_rect area;
    /* Tamanho mínimo da janela (com a decoração; 0 = sem mínimo).
     * Opcional. */
    void (*min_size)(void *ud, long id, int *w, int *h);
    void *ud;
} wz_view_ctx;

/* Uma janela posta: o retângulo na tela e se algo dela aparece (fora da
 * área, ou numa aba que não é a ativa, não). */
typedef struct {
    long id;
    wz_rect r;
    int visible;
} wz_view_item;

/* Posição da coluna na faixa, largura dela como aparece, e da faixa toda. */
int wz_view_col_x(const wz_scroll *s, const wz_view_ctx *c, int col);
int wz_view_col_w(const wz_scroll *s, const wz_view_ctx *c, int col);
int wz_view_total(const wz_scroll *s, const wz_view_ctx *c);

/* Visualização que mostra a coluna ativa, a partir de view: mexe o mínimo,
 * ou centraliza conforme p->centering. prev é a coluna ativa de antes (-1:
 * nenhuma), para WZ_CENTER_OVERFLOW. */
double wz_view_fit(const wz_scroll *s, const wz_view_ctx *c, double view, int prev);
/* Com a coluna ativa no meio, mesmo nas pontas da faixa. */
double wz_view_centered(const wz_scroll *s, const wz_view_ctx *c);
/* Dentro da faixa: sem vazio nas pontas. */
double wz_view_clamp(const wz_scroll *s, const wz_view_ctx *c, double view);
/* Onde um gesto solto em view para: alinhado a uma coluna, o mais perto
 * possível. *col: a coluna que fica com o foco (a ativa, se continua
 * inteira na tela; senão a inteira mais perto dela). */
double wz_view_snap(const wz_scroll *s, const wz_view_ctx *c, double view, int *col);

/* Colunas sem nada à mostra, de cada lado. */
void wz_view_hidden(const wz_scroll *s, const wz_view_ctx *c, double view, int *nleft, int *nright);
/* Retângulos de todas as janelas, na ordem das colunas e linhas. */
int wz_view_place(const wz_scroll *s, const wz_view_ctx *c, double view, wz_view_item *out, int max);
/* Lugar de uma janela solta em (x, y): 1 se dentro da coluna *col, na linha
 * *row; 0 se entre colunas, na posição *col. skip: a janela arrastada. */
int wz_view_drop(const wz_scroll *s, const wz_view_ctx *c, double view, int x, int y, long skip,
                 int *col, int *row);

/* A coluna ativa toma o espaço que sobra ao lado das que estão inteiras na
 * tela. 1 se mudou. */
int wz_view_expand(wz_scroll *s, const wz_view_ctx *c, double view);
/* Altura da janela ativa em px, na coluna; as outras dividem o resto como
 * estavam. 1 se mudou. */
int wz_view_set_height(wz_scroll *s, const wz_view_ctx *c, int height);

#endif
