/* SPDX-License-Identifier: GPL-2.0-or-later
 *
 * wmake-zones: daemon X11 e laço de eventos.
 *
 * Em repouso o processo dorme em poll() sem timeout: só acorda com eventos
 * do servidor X (cliques, janelas que aparecem ou somem, troca de área de
 * trabalho) ou com um comando no socket. Timers existem só durante um
 * arrasto (atraso do overlay), numa prévia e para agrupar o mosaico.
 */
#define _GNU_SOURCE
#include "wz-alloc.h"
#include "wzx.h"
#include "wz-i18n.h"
#include "wz-ipc.h"

#include <X11/Xatom.h>
#include <X11/extensions/XInput2.h>
#include <X11/extensions/Xrandr.h>
#include <X11/extensions/shape.h>
#include <errno.h>
#include <fcntl.h>
#include <locale.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/signalfd.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

long
wzx_now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000L + ts.tv_nsec / 1000000L;
}

long
wzx_now_us(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000000L + ts.tv_nsec / 1000L;
}

void
wzx_log(const char *fmt, ...)
{
    char buf[512];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    fprintf(stderr, "wmake-zones: %s\n", buf);
    wz_log_line(buf);
}

void
wzx_save_cfg(wzx *z, const char *section, const char *key, const char *value)
{
    if (wz_ini_set(z->cfg_path, section, key, value) != 0)
        wzx_log("não consegui gravar %s/%s em %s", section, key, z->cfg_path);
}

struct cfg_get {
    const char *section, *key;
    char *value;
};

static void
cfg_get_cb(const char *section, const char *key, const char *value, void *ud)
{
    struct cfg_get *g = ud;
    if (!strcmp(section, g->section) && !strcmp(key, g->key)) {
        free(g->value);
        g->value = wz_xstrdup(value);
    }
}

char *
wzx_cfg_get(wzx *z, const char *section, const char *key)
{
    struct cfg_get g = { section, key, NULL };
    wz_ini_parse_file(z->cfg_path, cfg_get_cb, &g);
    return g.value;
}

static int
x_error(Display *d, XErrorEvent *e)
{
    /* Janelas somem a qualquer momento (BadWindow numa corrida com o
     * destroy); isso não pode derrubar o daemon. */
    char msg[128];
    XGetErrorText(d, e->error_code, msg, sizeof msg);
    if (e->error_code != BadWindow && e->error_code != BadDrawable && e->error_code != BadMatch)
        wz_log_line(msg);
    return 0;
}

static wzx *io_z; /* para o tratador de E/S apagar o socket */

static int
x_io_error(Display *d)
{
    (void)d;
    /* Servidor X fechou (fim da sessão): sai limpo, sem deixar o socket
     * de controle para trás (o próximo login acharia um socket morto). */
    if (io_z && io_z->sock_path)
        wz_ipc_unlink(io_z->sock_path, &io_z->sock_stat);
    _exit(0);
}

/* Lê de novo a configuração e ajusta o que depende dela. */
void
wzx_apply_config(wzx *z)
{
    wz_config c;
    wz_config_defaults(&c);
    wz_config_load(&c, z->cfg_path);
    int had_tile = z->cfg.autotile;
    wz_config_free(&z->cfg);
    z->cfg = c;
    wzx_wm_snapping(z, z->cfg.zones);
    wzx_xi_select(z);
    wzx_keys_grab(z);
    wzx_moddrag_grab(z);
    z->work_dirty = 1;
    int any_tile = z->cfg.autotile;
    for (int i = 0; i < z->nmon && !any_tile; i++)
        any_tile = wzx_tile_active_for(z, i);
    if (had_tile && !any_tile)
        wzx_tile_disable_all(z);
    if (!z->cfg.scroll && wzx_scroll_any(z))
        wzx_scroll_leave(z, any_tile);
    any_tile |= z->cfg.scroll;
    wzx_tile_mark(z);
    if (z->ov.shown && z->ov.mode != 3)
        wzx_overlay_hide(z);
    wzx_dockapp_redraw(z);
    if (!z->cfg.zones && !any_tile && !z->dockapp && !z->cfg.keep_running) {
        wzx_log("Zones e Auto Tiling desligados: o serviço sai");
        z->quit = 1;
    }
}

static void
handle_property(wzx *z, XPropertyEvent *e)
{
    if (e->window == z->root) {
        if (e->atom == z->atom[A_NET_CLIENT_LIST]) {
            wzx_sync_clients(z);
        } else if (e->atom == z->atom[A_NET_CURRENT_DESKTOP]) {
            long old = z->current_desktop;
            Atom rt;
            int fmt;
            unsigned long n, after;
            unsigned char *d = NULL;
            if (XGetWindowProperty(z->dpy, z->root, e->atom, 0, 1, False, AnyPropertyType, &rt, &fmt, &n, &after, &d) ==
                    Success && d && n == 1)
                z->current_desktop = *(long *)d;
            if (d)
                XFree(d);
            if (old != z->current_desktop) {
                wzx_tile_mark(z);
                wzx_dockapp_redraw(z);
            }
        } else if (e->atom == z->atom[A_NET_SUPPORTED]) {
            wzx_moddrag_grab(z);
        } else if (e->atom == z->atom[A_NET_ACTIVE_WINDOW]) {
            Atom rt;
            int fmt;
            unsigned long n, after;
            unsigned char *d = NULL;
            if (XGetWindowProperty(z->dpy, z->root, e->atom, 0, 1, False, AnyPropertyType, &rt, &fmt, &n, &after, &d) ==
                    Success && d && n == 1)
                z->active = (Window)*(long *)d;
            if (d)
                XFree(d);
            wzx_scroll_focus_changed(z, z->active);
        }
        return;
    }
    wzx_win *w = wzx_find(z, e->window);
    if (!w)
        return;
    if (e->atom == z->atom[A_NET_WM_STRUT] || e->atom == z->atom[A_NET_WM_STRUT_PARTIAL]) {
        z->work_dirty = 1;
        wzx_tile_mark(z);
    } else if (e->atom == z->atom[A_NET_WM_STATE] || e->atom == z->atom[A_NET_WM_DESKTOP] ||
               e->atom == XA_WM_NORMAL_HINTS || e->atom == z->atom[A_NET_FRAME_EXTENTS] ||
               e->atom == z->atom[A_NET_WM_WINDOW_TYPE]) {
        unsigned old_state = w->state;
        long old_desk = w->desktop;
        wzx_refresh_win(z, w);
        if (old_state != w->state || old_desk != w->desktop || e->atom == XA_WM_NORMAL_HINTS)
            wzx_tile_mark(z);
    }
}

static void
handle_event(wzx *z, XEvent *e)
{
    if (e->type == GenericEvent && e->xcookie.extension == z->xi_opcode) {
        if (XGetEventData(z->dpy, &e->xcookie)) {
            wzx_drag_raw(z, &e->xcookie);
            XFreeEventData(z->dpy, &e->xcookie);
        }
        return;
    }
    if (z->has_randr && (e->type == z->randr_event + RRScreenChangeNotify || e->type == z->randr_event + RRNotify)) {
        /* Monitor conectado, desligado, movido ou outro principal: uma
         * mudança gera vários eventos; o ajuste vem depois do lote. */
        if (e->type == z->randr_event + RRScreenChangeNotify)
            XRRUpdateConfiguration(e);
        z->monitors_dirty = 1;
        return;
    }
    if (wzx_dockapp_event(z, e))
        return;
    switch (e->type) {
    case ConfigureNotify:
        if (e->xconfigure.event == z->root) {
            XConfigureEvent *c = &e->xconfigure;
            /* Os quadros do Window Maker também são override-redirect. */
            if (c->window == z->drag_frame)
                wzx_drag_configure(z, c);
            else if (c->override_redirect && !wzx_find_frame(z, c->window))
                wzx_or_event(z, c->window, c->x, c->y, c->width + 2 * c->border_width,
                             c->height + 2 * c->border_width, 1, 0);
            else
                wzx_frame_moved(z, c->window);
        }
        break;
    case MapNotify:
        if (e->xmap.event == z->root && e->xmap.override_redirect && !wzx_find_frame(z, e->xmap.window)) {
            XWindowAttributes wa;
            if (XGetWindowAttributes(z->dpy, e->xmap.window, &wa))
                wzx_or_event(z, e->xmap.window, wa.x, wa.y, wa.width + 2 * wa.border_width,
                             wa.height + 2 * wa.border_width, 1, 0);
        } else {
            wzx_win *w = wzx_find(z, e->xmap.window);
            if (w && !w->mapped) {
                w->mapped = 1;
                wzx_refresh_win(z, w);
                wzx_tile_mark(z);
            }
        }
        break;
    case UnmapNotify:
        if (e->xunmap.event == z->root) {
            wzx_or_event(z, e->xunmap.window, 0, 0, 0, 0, 0, 0);
        } else {
            wzx_win *w = wzx_find(z, e->xunmap.window);
            if (w && w->mapped) {
                w->mapped = 0;
                wzx_tile_mark(z);
            }
        }
        break;
    case DestroyNotify:
        if (e->xdestroywindow.event == z->root)
            wzx_or_event(z, e->xdestroywindow.window, 0, 0, 0, 0, 0, 1);
        break;
    case PropertyNotify:
        handle_property(z, &e->xproperty);
        break;
    case KeyPress:
        if (!wzx_picker_key(z, &e->xkey))
            wzx_keys_event(z, &e->xkey);
        break;
    case ButtonPress:
    case ButtonRelease:
        if (wzx_moddrag_event(z, e))
            break;
        if (e->type == ButtonPress)
            wzx_picker_button(z, &e->xbutton);
        break;
    case MappingNotify:
        /* setxkbmap, troca de layout de teclado: os keycodes dos atalhos e
         * do Esc mudam. */
        XRefreshKeyboardMapping(&e->xmapping);
        if (e->xmapping.request != MappingPointer) {
            wzx_keys_grab(z);
            wzx_drag_init(z);
        }
        break;
    case Expose:
        if (e->xexpose.window == z->ov.win && e->xexpose.count == 0)
            wzx_overlay_expose(z);
        break;
    default:
        break;
    }
}

static void
usage(void)
{
    printf(_("Usage: wmake-zones [OPTION | COMMAND [ARGUMENT]]\n"
             "\n"
             "Window zones and tiling for Window Maker and wlmaker.\n"
             "\n"
             "Options:\n"
             "  (none)            start the service (X11)\n"
             "  -d, --dockapp     start with the tile in the Window Maker Dock/Clip\n"
             "      --session     used at login: stays only if Zones or Auto Tiling is on\n"
             "      --reset       turn everything off and give Window Maker its\n"
             "                    WindowSnapping back\n"
             "  -h, --help        show this help\n"
             "      --version     show the version\n"
             "\n"
             "Commands (sent to the running service, X11 or wlmaker):\n"
             "  status                     state, monitors, work areas and layouts\n"
             "  mode zones|tiling|scroll|off\n"
             "                             organization mode; toggle goes Zones, Tiling,\n"
             "                             Scrolling; enable turns off or back on\n"
             "  zones on|off|toggle        snap zones while dragging\n"
             "  autotile on|off|toggle     automatic tiling\n"
             "  layout ID|next|prev        zone layout of the monitor under the pointer\n"
             "  layouts                    available layouts\n"
             "  algorithm NAME             master, columns, rows, grid, bsp, monocle,\n"
             "                             spiral, dwindle\n"
             "  snap N                     put the active window in zone N\n"
             "  move|swap|focus left|right|up|down\n"
             "  restore | restore-all      back to the size and place before snapping\n"
             "  float | promote | grow | shrink | arrange\n"
             "  undo | redo                undo or redo the last change\n"
             "  scroll left|right|up|down|first|last|center|view-left|view-right\n"
             "                             Scrolling: focus a column or window, scroll\n"
             "  column next|previous|move-left|move-right|merge|split|width N%%|+|-\n"
             "                             Scrolling: the active column; on wlmaker also\n"
             "                             move left|right|first|last|N, join left|right,\n"
             "                             center, full, expand, height N%%|+|-|auto|equal,\n"
             "                             tabbed on|off|toggle\n"
             "  workspace next|previous|first|last|N|NAME|list\n"
             "                             wlmaker: go to a workspace; also\n"
             "                             move-window|move-column with the same targets\n"
             "                             or new|new-above, add above|below, move up|down,\n"
             "                             to-monitor left|right|up|down, name NAME\n"
             "  monitor focus|move-window|move-column left|right|up|down\n"
             "                             wlmaker: focus the monitor on that side, or send\n"
             "                             the active window or its column there\n"
             "  overview [on|off|toggle]   wlmaker, Scrolling: all workspaces at a glance\n"
             "  events                     wlmaker: one JSON line per change (mode, output,\n"
             "                             workspace, layout, focus) until it quits\n"
             "  picker                     choose a zone with the keyboard\n"
             "  preview TREE               show a layout for a moment, e.g. \"H(2,1)\"\n"
             "  windows [-l|-d]            open windows (-l: monitor, zone and geometry;\n"
             "                             -d: why each one is or is not tiled)\n"
             "  editor | prefs [PAGE]      open the zone editor or the preferences\n"
             "  overlay                    state of the zones overlay (diagnostics)\n"
             "  reload | log | ping | quit\n"
             "\n"
             "Configuration: ~/.config/wmake-zones/wmake-zones.conf\n"));
}

/* Sobe o serviço em segundo plano (para comandos com o daemon parado). */
static int
start_daemon(char **argv)
{
    (void)argv;
    pid_t p = fork();
    if (p < 0)
        return -1;
    if (p == 0) {
        setsid();
        if (fork() != 0)
            _exit(0);
        /* Solto do terminal/ssh que pediu: o registro fica em
         * "wmake-zones log" (e no journal, quando iniciado pelo autostart). */
        int fd = open("/dev/null", O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            dup2(fd, 0);
            dup2(fd, 1);
            dup2(fd, 2);
        }
        /* O mesmo binário que recebeu o comando (não o primeiro do PATH,
         * que pode ser outra versão). */
        char self[4096];
        ssize_t l = readlink("/proc/self/exe", self, sizeof self - 1);
        if (l > 0) {
            self[l] = 0;
            execl(self, "wmake-zones", (char *)NULL);
        }
        execlp("wmake-zones", "wmake-zones", (char *)NULL);
        _exit(127);
    }
    waitpid(p, NULL, 0);
    char *path = wz_ipc_path("x11");
    char out[64];
    for (int i = 0; i < 40; i++) {
        if (wz_ipc_request(path, "ping", out, sizeof out) == 0) {
            free(path);
            return 0;
        }
        struct timespec ts = { 0, 50 * 1000000L };
        nanosleep(&ts, NULL);
    }
    free(path);
    return -1;
}

/* Copia os eventos do wlmaker para a saída até ele fechar a conexão. Uma
 * recusa ("error=..." como primeira linha) vai para a saída de erro. */
static int
events(void)
{
    char *path = wz_ipc_path("wayland");
    int fd = wz_ipc_subscribe(path);
    free(path);
    if (fd < 0) {
        fprintf(stderr, "wmake-zones: %s\n", _("the service is not running"));
        return 1;
    }
    char buf[4096];
    size_t matched = 0;
    int refused = -1, rc = 0;
    FILE *out = stdout;
    for (;;) {
        struct pollfd p = { fd, POLLIN, 0 };
        if (poll(&p, 1, -1) < 0 && errno != EINTR) {
            rc = 1;
            break;
        }
        ssize_t n = read(fd, buf, sizeof buf);
        if (n < 0 && (errno == EAGAIN || errno == EINTR))
            continue;
        if (n < 0)
            rc = 1;
        if (n <= 0)
            break;
        const char *from = buf;
        size_t len = (size_t)n;
        if (refused < 0) {
            /* Os bytes do "error=" que chegaram antes ainda não saíram. */
            size_t held = matched;
            refused = wz_ipc_refused(&matched, buf, len);
            if (refused < 0)
                continue;
            if (refused) {
                out = stderr;
                fputs("wmake-zones: ", stderr);
                from += matched - held;
                len -= matched - held;
            } else if (fwrite("error=", 1, held, stdout) != held) {
                rc = 1;
                break;
            }
        }
        if (fwrite(from, 1, len, out) != len || fflush(out) != 0) {
            rc = 1;
            break;
        }
    }
    close(fd);
    return refused == 1 ? 1 : rc;
}

/* Cliente: manda o comando ao serviço da sessão. */
static int
client(int argc, char **argv)
{
    if (argc >= 2 && !strcmp(argv[1], "help")) {
        usage();
        return 0;
    }
    if (argc == 2 && !strcmp(argv[1], "events"))
        return events();
    char cmd[WZ_IPC_MAX] = "";
    for (int i = 1; i < argc; i++) {
        if (i > 1)
            strncat(cmd, " ", sizeof cmd - strlen(cmd) - 1);
        strncat(cmd, argv[i], sizeof cmd - strlen(cmd) - 1);
    }
    char *path = wz_ipc_session_path();
    static char out[65536];
    if (wz_ipc_request_session(cmd, out, sizeof out) != 0) {
        /* Ligar algo com o serviço parado: grava e sobe o serviço (X11). */
        int is_on = argc >= 3 && (!strcmp(argv[1], "zones") || !strcmp(argv[1], "autotile")) &&
                    (!strcmp(argv[2], "on") || !strcmp(argv[2], "toggle"));
        int is_layout = argc >= 3 && !strcmp(argv[1], "layout") && strcmp(argv[2], "next") && strcmp(argv[2], "prev");
        char *cfgp = wz_config_path();
        /* Um modo que liga algo (zones, tiling, scroll, toggle, enable)
         * também grava e sobe o serviço. */
        if (argc >= 3 && !strcmp(argv[1], "mode") && getenv("DISPLAY") &&
            (!getenv("XDG_SESSION_TYPE") || strcmp(getenv("XDG_SESSION_TYPE"), "wayland"))) {
            wz_config c;
            wz_config_defaults(&c);
            wz_config_load(&c, cfgp);
            /* Resolve uma vez (toggle e enable dependem do estado) e grava o
             * modo resolvido. */
            wz_config tmp = c;
            int m = wz_config_set_mode(&tmp, NULL, argv[2]);
            if (m > WZ_MODE_OFF) {
                wz_config_set_mode(&c, cfgp, wz_mode_name((wz_mode)m));
                wz_config_free(&c);
                free(cfgp);
                free(path);
                if (start_daemon(argv) == 0) {
                    printf("mode=%s\n", wz_mode_name((wz_mode)m));
                    return 0;
                }
                fprintf(stderr, "wmake-zones: %s\n", _("could not start the service"));
                return 1;
            }
            wz_config_free(&c);
        }
        if (is_layout) {
            wz_ini_set(cfgp, "General", "Layout", argv[2]);
            free(cfgp);
            free(path);
            return 0;
        }
        if (is_on && getenv("DISPLAY") && (!getenv("XDG_SESSION_TYPE") || strcmp(getenv("XDG_SESSION_TYPE"), "wayland"))) {
            wz_ini_set(cfgp, "General", !strcmp(argv[1], "zones") ? "Zones" : "Autotile", "true");
            free(cfgp);
            free(path);
            if (start_daemon(argv) == 0) {
                puts(!strcmp(argv[1], "zones") ? "zones=on" : "autotile=on");
                return 0;
            }
            fprintf(stderr, "wmake-zones: %s\n", _("could not start the service"));
            return 1;
        }
        free(cfgp);
        if (!strcmp(argv[1], "status")) {
            puts("running=no");
            free(path);
            return 0;
        }
        char page[48];
        if (wzx_prefs_option(argv[1], argc >= 3 ? argv[2] : NULL, page, sizeof page)) {
            free(path);
            execlp("wmake-zones-prefs", "wmake-zones-prefs", page, (char *)NULL);
            fprintf(stderr, "wmake-zones: wmake-zones-prefs: %s\n", strerror(errno));
            return 1;
        }
        fprintf(stderr, "wmake-zones: %s (%s)\n", _("the service is not running"), path ? path : _("no display"));
        free(path);
        return 1;
    }
    free(path);
    fputs(out, stdout);
    return strncmp(out, "error=", 6) == 0 ? 1 : 0;
}

static int
reset(void)
{
    char *cfgp = wz_config_path();
    char out[256];
    wz_ipc_request_session("zones off", out, sizeof out);
    wz_ipc_request_session("autotile off", out, sizeof out);
    int written = wz_ini_set(cfgp, "General", "Zones", "false") == 0 &&
                  wz_ini_set(cfgp, "General", "Autotile", "false") == 0;
    /* O WindowSnapping fica nos padrões do Window Maker: volta mesmo sem
     * conseguir gravar o arquivo do wmake-zones. */
    if (wzx_snapping_marked(cfgp)) {
        if (system("wdwrite WindowMaker WindowSnapping YES >/dev/null 2>&1") == 0)
            wz_ini_set(cfgp, "State", "RestoreWindowSnapping", NULL);
    }
    if (!written) {
        fprintf(stderr, "wmake-zones: %s: %s\n", cfgp, _("Could not write the configuration file."));
        free(cfgp);
        return 1;
    }
    free(cfgp);
    printf("wmake-zones: %s\n", _("Zones and Auto Tiling are off; Window Maker is back to normal."));
    return 0;
}

void
wzx_child_reset(void)
{
    /* O serviço bloqueia SIGTERM/SIGINT/SIGHUP (signalfd) e ignora SIGPIPE;
     * os programas que ele abre não podem herdar isso. */
    sigset_t none;
    sigemptyset(&none);
    sigprocmask(SIG_SETMASK, &none, NULL);
    signal(SIGPIPE, SIG_DFL);
}

int
main(int argc, char **argv)
{
    setlocale(LC_ALL, "");
#ifdef WZ_ENABLE_NLS
    bindtextdomain("wmake-zones", WZ_LOCALEDIR);
    textdomain("wmake-zones");
#endif
    int dockapp = 0, session = 0;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--dockapp") || !strcmp(argv[i], "-d"))
            dockapp = 1;
        else if (!strcmp(argv[i], "--session"))
            session = 1;
        else if (!strcmp(argv[i], "--reset"))
            return reset();
        else if (!strcmp(argv[i], "--help") || !strcmp(argv[i], "-h")) {
            usage();
            return 0;
        } else if (!strcmp(argv[i], "--version")) {
            puts("wmake-zones " WZ_VERSION);
            return 0;
        } else if (argv[i][0] != '-')
            return client(argc - i + 1, argv + i - 1);
    }

    const char *st = getenv("XDG_SESSION_TYPE");
    if (st && !strcmp(st, "wayland") && getenv("WAYLAND_DISPLAY")) {
#ifdef WZ_HAVE_WAYLAND_DOCKAPP
        if (dockapp)
            execlp("wmake-zones-wl", "wmake-zones-wl", (char *)NULL);
#endif
        if (session)
            return 0; /* no Wayland quem faz o trabalho é o wlmaker */
        fprintf(stderr, "wmake-zones: %s\n", _("in a Wayland session the zones belong to wlmaker; use the commands."));
        return 1;
    }

    wzx *z = wz_xcalloc(1, sizeof *z);
    z->listen_fd = -1;
    z->cfg_path = wz_config_path();
    wz_config_defaults(&z->cfg);
    wz_config_load(&z->cfg, z->cfg_path);
    if (session && !z->cfg.zones && !z->cfg.autotile && !z->cfg.keep_running) {
        /* Desligado: nenhum processo na sessão. Restaura o WindowSnapping se
         * uma sessão anterior caiu com as zonas ligadas. */
        if (wzx_snapping_marked(z->cfg_path) && system("wdwrite WindowMaker WindowSnapping YES >/dev/null 2>&1") == 0)
            wz_ini_set(z->cfg_path, "State", "RestoreWindowSnapping", NULL);
        return 0;
    }

    z->dpy = XOpenDisplay(NULL);
    if (!z->dpy) {
        fprintf(stderr, "wmake-zones: %s\n", _("no X server (DISPLAY)"));
        return 1;
    }
    XSetErrorHandler(x_error);
    io_z = z;
    XSetIOErrorHandler(x_io_error);
    z->screen = DefaultScreen(z->dpy);
    z->root = RootWindow(z->dpy, z->screen);
    z->fd = ConnectionNumber(z->dpy);

    /* Uma instância por display. "--dockapp" assume o lugar de uma instância
     * sem ladrilho (o Dock precisa ser dono da janela). */
    int lr = wzx_ipc_listen(z);
    if (lr == -1) {
        fprintf(stderr, "wmake-zones: %s\n", _("could not create the control socket in $XDG_RUNTIME_DIR/wmake-zones (path too long or no permission)"));
        return 1;
    }
    if (lr != 0) {
        char *path = wz_ipc_path("x11");
        char out[64];
        if (dockapp && wz_ipc_request(path, "quit", out, sizeof out) == 0) {
            for (int i = 0; i < 40 && wzx_ipc_listen(z) != 0; i++) {
                struct timespec ts = { 0, 50 * 1000000L };
                nanosleep(&ts, NULL);
            }
        }
        free(path);
        if (z->listen_fd < 0) {
            fprintf(stderr, "wmake-zones: %s\n", _("already running on this display"));
            return 0;
        }
    }

    int ev, err, maj = 2, min = 1;
    z->has_xi = XQueryExtension(z->dpy, "XInputExtension", &z->xi_opcode, &ev, &err) &&
                XIQueryVersion(z->dpy, &maj, &min) == Success && (maj > 2 || (maj == 2 && min >= 1));
    if (!z->has_xi)
        wzx_log("XInput 2.1 ausente: o arrasto não será detectado (só atalhos e comandos)");
    z->has_randr = XRRQueryExtension(z->dpy, &z->randr_event, &err);
    /* WZX_NO_SHAPE: como num servidor sem a extensão (testes: o X.Org de
     * hoje não deixa desligar o X Shape). */
    z->has_shape = XShapeQueryExtension(z->dpy, &ev, &err) && !getenv("WZX_NO_SHAPE");

    wzx_wm_init(z);
    wzx_update_monitors(z);
    wzx_drag_init(z);
    XSelectInput(z->dpy, z->root, SubstructureNotifyMask | PropertyChangeMask);
    if (z->has_randr)
        XRRSelectInput(z->dpy, z->root, RRScreenChangeNotifyMask | RRCrtcChangeNotifyMask | RROutputChangeNotifyMask);
    wzx_sync_clients(z);
    if (dockapp)
        wzx_dockapp_create(z);
    wzx_apply_config(z);
    z->quit = 0; /* apply_config pode pedir saída; no início vale ficar */
    if (!z->cfg.zones && !z->cfg.autotile && !z->cfg.scroll && !z->dockapp && !z->cfg.keep_running && session)
        z->quit = 1;
    wzx_log("iniciado (%d monitor(es), XInput2 %s, compositor %s)", z->nmon, z->has_xi ? "sim" : "não",
            wzx_compositing(z) ? "sim" : "não");

    /* stderr pode ser um pipe que fechou (terminal, ssh): escrever nele
     * não pode derrubar o serviço. */
    signal(SIGPIPE, SIG_IGN);

    sigset_t mask;
    sigemptyset(&mask);
    sigaddset(&mask, SIGTERM);
    sigaddset(&mask, SIGINT);
    sigaddset(&mask, SIGHUP);
    sigprocmask(SIG_BLOCK, &mask, NULL);
    int sfd = signalfd(-1, &mask, SFD_CLOEXEC | SFD_NONBLOCK);

    const char *idle = getenv("WZX_GRAB_IDLE_MS");
    z->grab_idle_ms = idle && atol(idle) > 0 ? atol(idle) : WZX_GRAB_IDLE_MS;

    while (!z->quit) {
        while (XPending(z->dpy)) {
            XEvent e;
            XNextEvent(z->dpy, &e);
            handle_event(z, &e);
            /* Mexer no seletor ou no menu adia o fechamento por inatividade. */
            if ((z->picker || z->popup) &&
                (e.type == KeyPress || e.type == ButtonPress || e.type == MotionNotify))
                z->grab_idle_at = 0;
        }
        if (z->monitors_dirty) {
            z->monitors_dirty = 0;
            wzx_monitors_changed(z);
        }
        wzx_drag_flush(z);
        long now = wzx_now_ms();
        if (z->tile_dirty && now >= z->tile_at)
            wzx_tile_run(z);
        if (z->ov_hide_at && now >= z->ov_hide_at && z->ov.mode == 3)
            wzx_overlay_hide(z);
        wzx_dockapp_timer(z, now);
        if (z->resnap_at && now >= z->resnap_at)
            wzx_resnap_run(z);
        if (!z->picker && !z->popup)
            z->grab_idle_at = 0;
        else if (!z->grab_idle_at)
            z->grab_idle_at = now + z->grab_idle_ms;
        else if (now >= z->grab_idle_at) {
            wzx_log("seletor/menu parado por %ld ms: fechado (solta teclado e ponteiro)", z->grab_idle_ms);
            wzx_picker_close(z);
            wzx_dockapp_popup_close(z);
            z->grab_idle_at = 0;
        }
        XFlush(z->dpy);
        if (XPending(z->dpy))
            continue;

        long due = wzx_drag_due(z);
        if (z->tile_dirty && (due < 0 || z->tile_at < due))
            due = z->tile_at;
        if (z->ov_hide_at && (due < 0 || z->ov_hide_at < due))
            due = z->ov_hide_at;
        if (z->resnap_at && (due < 0 || z->resnap_at < due))
            due = z->resnap_at;
        if (z->grab_idle_at && (due < 0 || z->grab_idle_at < due))
            due = z->grab_idle_at;
        long dd = wzx_dockapp_due(z);
        if (dd >= 0 && (due < 0 || dd < due))
            due = dd;
        int timeout = due < 0 ? -1 : (int)(due > now ? due - now : 0);

        struct pollfd p[3] = { { z->fd, POLLIN, 0 }, { z->listen_fd, POLLIN, 0 }, { sfd, POLLIN, 0 } };
        int r = poll(p, 3, timeout);
        if (r < 0 && errno != EINTR)
            break;
        if (p[1].revents & POLLIN)
            wzx_ipc_accept(z);
        if (p[2].revents & POLLIN) {
            struct signalfd_siginfo si;
            if (read(sfd, &si, sizeof si) == sizeof si) {
                if (si.ssi_signo == SIGHUP)
                    wzx_apply_config(z);
                else
                    z->quit = 1;
            }
        }
        if (r == 0)
            wzx_drag_timer(z);
    }

    /* Saída limpa: nada de overlay preso, grabs soltos, wmaker como antes;
     * nenhuma janela fica estacionada fora da tela. */
    if (wzx_scroll_any(z))
        wzx_scroll_leave(z, 0);
    wzx_picker_close(z);
    wzx_overlay_hide(z);
    wzx_keys_ungrab(z);
    wzx_moddrag_ungrab(z);
    if (!z->cfg.zones)
        wzx_wm_snapping(z, 0);
    wzx_ipc_close(z);
    if (z->font) {
        XftFontClose(z->dpy, z->font);
        XftFontClose(z->dpy, z->font_bold);
        XftFontClose(z->dpy, z->font_big);
    }
    XCloseDisplay(z->dpy);
    FcFini();
    for (int i = 0; i < z->nwin; i++) {
        free(z->win[i]->wm_class);
        free(z->win[i]->instance);
        free(z->win[i]);
    }
    for (int i = 0; i < 64; i++)
        wz_bsp_clear(&z->tset[i].bsp);
    wzx_scroll_free_all(z);
    for (int i = 0; i < WZX_MAX_ZONES; i++)
        free(z->ov.names[i]);
    wz_config_free(&z->cfg);
    wz_history_free(&z->history);
    free(z->drag_layout);
    free(z->drag_tree);
    free(z->cfg_path);
    wzx_log("encerrado");
    return 0;
}
