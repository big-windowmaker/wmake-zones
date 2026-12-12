/* SPDX-License-Identifier: GPL-2.0-or-later
 *
 * wmake-zones: visualização contínua da Rolagem. Ver wz-view.h.
 */
#include "wz-view.h"

#include <math.h>
#include <stdlib.h>

static int
usable_w(const wz_view_ctx *c)
{
    int w = c->area.w - 2 * c->p->gap_out;
    return w > 1 ? w : 1;
}

static void
min_size(const wz_view_ctx *c, long id, int *w, int *h)
{
    *w = *h = 0;
    if (c->min_size)
        c->min_size(c->ud, id, w, h);
}

int
wz_view_col_w(const wz_scroll *s, const wz_view_ctx *c, int col)
{
    const wz_scroll_col *k = &s->col[col];
    int w = k->width < usable_w(c) ? k->width : usable_w(c);
    for (int r = 0; r < k->n; r++) {
        int mw, mh;
        min_size(c, k->id[r], &mw, &mh);
        if (w < mw)
            w = mw;
    }
    return w > 1 ? w : 1;
}

int
wz_view_col_x(const wz_scroll *s, const wz_view_ctx *c, int col)
{
    int x = 0;
    for (int i = 0; i < col && i < s->ncol; i++)
        x += wz_view_col_w(s, c, i) + c->p->gap_in;
    return x;
}

int
wz_view_total(const wz_scroll *s, const wz_view_ctx *c)
{
    return s->ncol > 0 ? wz_view_col_x(s, c, s->ncol) - c->p->gap_in : 0;
}

static double
clamp_total(const wz_view_ctx *c, int total, double view)
{
    int usable = usable_w(c);
    if (total <= usable)
        return c->p->align == WZ_SCROLL_ALIGN_CENTER ? (total - usable) / 2 : 0;
    return view < 0 ? 0 : view > total - usable ? total - usable : view;
}

double
wz_view_clamp(const wz_scroll *s, const wz_view_ctx *c, double view)
{
    return clamp_total(c, wz_view_total(s, c), view);
}

double
wz_view_centered(const wz_scroll *s, const wz_view_ctx *c)
{
    if (s->active < 0)
        return 0;
    return wz_view_col_x(s, c, s->active) + (wz_view_col_w(s, c, s->active) - usable_w(c)) / 2;
}

double
wz_view_fit(const wz_scroll *s, const wz_view_ctx *c, double view, int prev)
{
    if (s->active < 0 || s->active >= s->ncol)
        return 0;
    if (c->p->centering == WZ_CENTER_ALWAYS)
        return wz_view_centered(s, c);
    int usable = usable_w(c);
    int x = wz_view_col_x(s, c, s->active), w = wz_view_col_w(s, c, s->active);
    if (x >= view && x + w <= view + usable) {
        int total = wz_view_total(s, c);
        if (c->p->centering != WZ_CENTER_OVERFLOW || total <= usable)
            return clamp_total(c, total, view);
        /* A coluna de uma ponta, centrada, deixa espaço vazio além dela;
         * uma coluna que fechou não deixa. */
        int last = s->ncol - 1;
        double first_mid = wz_view_col_x(s, c, 0) + (wz_view_col_w(s, c, 0) - usable) / 2;
        double last_mid = wz_view_col_x(s, c, last) + (wz_view_col_w(s, c, last) - usable) / 2;
        double lo = first_mid < 0 ? first_mid : 0;
        double hi = last_mid > total - usable ? last_mid : total - usable;
        if (view < lo)
            return lo;
        return view > hi ? hi : view;
    }
    if (c->p->centering == WZ_CENTER_OVERFLOW && prev >= 0 && prev < s->ncol && prev != s->active) {
        int a = prev < s->active ? prev : s->active, b = prev < s->active ? s->active : prev;
        int span = wz_view_col_x(s, c, b) + wz_view_col_w(s, c, b) - wz_view_col_x(s, c, a);
        if (span > usable)
            return wz_view_centered(s, c);
    }
    view = w >= usable || x < view ? x : x + w - usable;
    return wz_view_clamp(s, c, view);
}

static int
col_whole(const wz_scroll *s, const wz_view_ctx *c, double view, int col)
{
    double x = wz_view_col_x(s, c, col) - view;
    return x > -1 && x + wz_view_col_w(s, c, col) < usable_w(c) + 1;
}

double
wz_view_snap(const wz_scroll *s, const wz_view_ctx *c, double view, int *col)
{
    *col = s->active;
    if (s->active < 0)
        return 0;
    int usable = usable_w(c), total = wz_view_total(s, c);
    double best = 0, dist = -1;
    int best_col = s->active;
    for (int i = 0, x = 0; i < s->ncol; i++) {
        int w = wz_view_col_w(s, c, i);
        double at[2] = { x, x + w - usable };
        if (c->p->centering == WZ_CENTER_ALWAYS)
            at[0] = at[1] = x + (w - usable) / 2;
        for (int k = 0; k < 2; k++) {
            double v = c->p->centering == WZ_CENTER_ALWAYS ? at[k] : clamp_total(c, total, at[k]);
            if (dist < 0 || fabs(v - view) < dist) {
                dist = fabs(v - view);
                best = v;
                best_col = i;
            }
        }
        x += w + c->p->gap_in;
    }
    if (c->p->centering == WZ_CENTER_ALWAYS) {
        *col = best_col;
        return best;
    }
    if (col_whole(s, c, best, s->active))
        return best;
    /* A inteira mais perto da que tinha o foco; nenhuma: a do alinhamento. */
    *col = best_col;
    for (int d = 1; d < s->ncol; d++) {
        if (s->active - d >= 0 && col_whole(s, c, best, s->active - d)) {
            *col = s->active - d;
            break;
        }
        if (s->active + d < s->ncol && col_whole(s, c, best, s->active + d)) {
            *col = s->active + d;
            break;
        }
    }
    return best;
}

void
wz_view_hidden(const wz_scroll *s, const wz_view_ctx *c, double view, int *nleft, int *nright)
{
    *nleft = *nright = 0;
    int x = 0, gap = c->p->gap_out;
    for (int i = 0; i < s->ncol; i++) {
        int w = wz_view_col_w(s, c, i);
        if (x + w <= view - gap)
            ++*nleft;
        else if (x >= view + usable_w(c) + gap)
            ++*nright;
        x += w + c->p->gap_in;
    }
}

/* Altura que a coluna tem para as linhas, com o gap entre elas em gap
 * (encolhido para cada linha ter 16 px) e o mínimo de cada janela em min,
 * zerados quando não cabem todos. */
static int
row_space(const wz_scroll_col *k, const wz_view_ctx *c, int *gap, int *min)
{
    int usable = c->area.h - 2 * c->p->gap_out;
    *gap = c->p->gap_in;
    if (usable < k->n)
        usable = k->n;
    if (k->n > 1 && usable - *gap * (k->n - 1) < k->n * 16)
        *gap = usable - k->n * 16 > 0 ? (usable - k->n * 16) / (k->n - 1) : 0;
    int avail = usable - *gap * (k->n - 1);
    long mins = 0;
    for (int r = 0; r < k->n; r++) {
        int mw;
        min_size(c, k->id[r], &mw, &min[r]);
        mins += min[r] > 1 ? min[r] : 1;
    }
    for (int r = 0; mins > avail && r < k->n; r++)
        min[r] = 0;
    return avail;
}

/* Divide left pelos pesos entre as linhas fora de fixed, cada uma com 1 px
 * ou mais; a que fica abaixo do mínimo passa a ele e entra em fixed.
 * Devolve o que sobra para as outras. */
static int
row_split(const wz_scroll_col *k, const int *min, int *fixed, int left, int *h)
{
    for (;;) {
        double tot = 0, acc = 0;
        int after = 0;
        for (int r = 0; r < k->n; r++)
            if (!fixed[r]) {
                tot += k->weight[r] > 0 ? k->weight[r] : 1;
                after++;
            }
        int prev = 0, grew = 0;
        for (int r = 0; r < k->n; r++) {
            if (fixed[r])
                continue;
            acc += k->weight[r] > 0 ? k->weight[r] : 1;
            after--;
            int end = (int)(left * acc / tot + 0.5);
            if (end > left - after)
                end = left - after;
            if (end < prev + 1)
                end = prev + 1;
            h[r] = end - prev;
            prev = end;
        }
        for (int r = 0; r < k->n; r++)
            if (!fixed[r] && h[r] < min[r]) {
                h[r] = min[r];
                fixed[r] = grew = 1;
                left -= min[r];
            }
        if (!grew)
            return left;
    }
}

/* Alturas das linhas: pelos pesos, sem passar do mínimo de cada janela
 * enquanto a coluna comporta. Devolve o gap entre elas. */
static int
row_heights(const wz_scroll_col *k, const wz_view_ctx *c, int *h)
{
    int gap, min[WZ_SCROLL_MAX_ROWS], fixed[WZ_SCROLL_MAX_ROWS] = { 0 };
    int avail = row_space(k, c, &gap, min);
    row_split(k, min, fixed, avail, h);
    return gap;
}

int
wz_view_place(const wz_scroll *s, const wz_view_ctx *c, double view, wz_view_item *out, int max)
{
    int n = 0, x = c->area.x + c->p->gap_out - (int)floor(view + 0.5);
    int top = c->area.y + c->p->gap_out;
    for (int i = 0; i < s->ncol; i++) {
        const wz_scroll_col *k = &s->col[i];
        int w = wz_view_col_w(s, c, i), y = top;
        int on = x < c->area.x + c->area.w && x + w > c->area.x;
        int h[WZ_SCROLL_MAX_ROWS];
        int gap = k->tabbed ? 0 : row_heights(k, c, h);
        for (int r = 0; r < k->n && n < max; r++) {
            out[n].id = k->id[r];
            if (k->tabbed) {
                int full = c->area.h - 2 * c->p->gap_out;
                out[n].r = (wz_rect){ x, top, w, full > 1 ? full : 1 };
                out[n].visible = on && r == k->active;
            } else {
                out[n].r = (wz_rect){ x, y, w, h[r] };
                out[n].visible = on;
                y += h[r] + gap;
            }
            n++;
        }
        x += w + c->p->gap_in;
    }
    return n;
}

int
wz_view_drop(const wz_scroll *s, const wz_view_ctx *c, double view, int x, int y, long skip,
             int *col, int *row)
{
    int left = c->area.x + c->p->gap_out - (int)floor(view + 0.5);
    *row = 0;
    for (int i = 0; i < s->ncol; i++) {
        const wz_scroll_col *k = &s->col[i];
        int w = wz_view_col_w(s, c, i);
        /* A coluna só da janela arrastada não recebe nada: solta ali, ela
         * volta para o lugar. */
        int only = k->n == 1 && k->id[0] == skip;
        /* O quarto de cada lado é "entre colunas". */
        int edge = only ? w / 2 : w / 4;
        if (x < left + edge) {
            *col = i;
            return 0;
        }
        if (!only && x < left + w - edge) {
            int h[WZ_SCROLL_MAX_ROWS], top = c->area.y + c->p->gap_out;
            *col = i;
            if (k->tabbed) {
                *row = k->active + 1;
                return 1;
            }
            int gap = row_heights(k, c, h);
            for (int r = 0; r < k->n; r++) {
                if (y < top + h[r] / 2)
                    break;
                top += h[r] + gap;
                *row = r + 1;
            }
            return 1;
        }
        left += w + c->p->gap_in;
    }
    *col = s->ncol;
    return 0;
}

int
wz_view_expand(wz_scroll *s, const wz_view_ctx *c, double view)
{
    if (s->active < 0)
        return 0;
    int used = 0;
    for (int i = 0; i < s->ncol; i++)
        if (i == s->active || col_whole(s, c, view, i))
            used += wz_view_col_w(s, c, i) + (used > 0 ? c->p->gap_in : 0);
    int left = usable_w(c) - used;
    if (left <= 0)
        return 0;
    s->col[s->active].width = wz_view_col_w(s, c, s->active) + left;
    return 1;
}

int
wz_view_set_height(wz_scroll *s, const wz_view_ctx *c, int height)
{
    if (s->active < 0)
        return 0;
    wz_scroll_col *k = &s->col[s->active];
    if (k->n < 2 || k->tabbed)
        return 0;
    int gap, min[WZ_SCROLL_MAX_ROWS], fixed[WZ_SCROLL_MAX_ROWS] = { 0 }, h[WZ_SCROLL_MAX_ROWS];
    int usable = row_space(k, c, &gap, min);
    int max = usable - 16 * (k->n - 1);
    height = height > max ? max : height;
    height = height < 16 ? 16 : height;
    if (usable <= height)
        return 0;
    /* As vizinhas dividem o resto como em row_heights; o peso da ativa é o
     * que lhe dá height ao lado das que ficam livres. */
    fixed[k->active] = 1;
    int left = row_split(k, min, fixed, usable - height, h);
    double rest = 0;
    for (int r = 0; r < k->n; r++)
        if (!fixed[r])
            rest += k->weight[r] > 0 ? k->weight[r] : 1;
    if (left <= 0 || rest == 0)
        return 0;
    k->weight[k->active] = rest * height / left;
    return 1;
}
