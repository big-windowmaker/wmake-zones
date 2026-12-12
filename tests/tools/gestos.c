/* SPDX-License-Identifier: GPL-2.0-or-later
 *
 * Gestos de touchpad num wlmaker aninhado, que não tem touchpad: carregado
 * com LD_PRELOAD, lê comandos da FIFO em $GESTOS e os emite no primeiro
 * ponteiro que o compositor liga ao cursor.
 *
 *   begin DEDOS | update DX DY MS | end CANCELADO MS
 *
 * MS é o tempo desde o evento anterior: a velocidade não depende da máquina.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <wayland-server-core.h>
#define WLR_USE_UNSTABLE
#include <wlr/types/wlr_cursor.h>
#include <wlr/types/wlr_input_device.h>
#include <wlr/types/wlr_pointer.h>

static struct wl_display *display;
static struct wlr_pointer *pointer;
static uint32_t agora = 1000, dedos;

static void
comando(const char *linha)
{
    double dx, dy;
    int ms = 0, cancelado;
    if (sscanf(linha, "begin %u", &dedos) == 1) {
        struct wlr_pointer_swipe_begin_event e = { pointer, agora, dedos };
        wl_signal_emit_mutable(&pointer->events.swipe_begin, &e);
    } else if (sscanf(linha, "update %lf %lf %d", &dx, &dy, &ms) == 3) {
        agora += ms;
        struct wlr_pointer_swipe_update_event e = { pointer, agora, dedos, dx, dy };
        wl_signal_emit_mutable(&pointer->events.swipe_update, &e);
    } else if (sscanf(linha, "end %d %d", &cancelado, &ms) == 2) {
        agora += ms;
        struct wlr_pointer_swipe_end_event e = { pointer, agora, cancelado };
        wl_signal_emit_mutable(&pointer->events.swipe_end, &e);
    } else {
        fprintf(stderr, "gestos: comando inválido: %s\n", linha);
        abort();
    }
}

static int
le(int fd, uint32_t mask, void *data)
{
    (void)mask;
    (void)data;
    static char buf[4096];
    static size_t n;
    ssize_t lido = read(fd, buf + n, sizeof(buf) - 1 - n);
    if (lido <= 0)
        return 0;
    n += (size_t)lido;
    buf[n] = 0;
    char *ini = buf, *fim;
    for (; (fim = strchr(ini, '\n')); ini = fim + 1) {
        *fim = 0;
        comando(ini);
    }
    n = (size_t)(buf + n - ini);
    memmove(buf, ini, n);
    return 0;
}

struct wl_display *
wl_display_create(void)
{
    struct wl_display *(*real)(void) = dlsym(RTLD_NEXT, "wl_display_create");
    return display = real();
}

void
wlr_cursor_attach_input_device(struct wlr_cursor *cur, struct wlr_input_device *dev)
{
    void (*real)(struct wlr_cursor *, struct wlr_input_device *) =
        dlsym(RTLD_NEXT, "wlr_cursor_attach_input_device");
    real(cur, dev);
    const char *caminho = getenv("GESTOS");
    if (pointer || !caminho || dev->type != WLR_INPUT_DEVICE_POINTER)
        return;
    pointer = wlr_pointer_from_input_device(dev);
    int fd = open(caminho, O_RDWR | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0)
        abort();
    if (!wl_event_loop_add_fd(wl_display_get_event_loop(display), fd, WL_EVENT_READABLE, le, NULL))
        abort();
}
