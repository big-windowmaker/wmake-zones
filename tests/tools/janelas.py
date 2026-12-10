# Muitas janelas GTK 3 num processo só, comandadas pela entrada padrão, para
# os testes da Rolagem. Uma linha por comando:
#
#   open NOME [LxA [MÍNIMO_LxA]]    janela (fundo numa cor própria do nome)
#   fixed NOME LxA                  janela de tamanho fixo
#   dialog NOME PAI                 diálogo modal de PAI
#   title NOME TÍTULO               outro título
#   paint NOME OUTRO                fundo na cor de OUTRO
#   slow NOME MS                    cada configure de NOME segura o processo
#                                   por MS ms antes de responder
#   configures NOME                 "ok N": quantos configures NOME recebeu
#   close|maximize|unmaximize|fullscreen|unfullscreen|minimize NOME
#
# O botão direito abre um menu de 200 px. Um deslize no touchpad que chega à
# janela muda o título para NOME:DEDOS no começo e tira o número no fim. Para
# cada comando, "ok" na saída. O app_id é "wmake-zones-teste".
import sys
import time
import zlib
import gi
gi.require_version('Gdk', '3.0')
gi.require_version('Gtk', '3.0')
from gi.repository import Gdk, GLib, Gtk
GLib.set_prgname("wmake-zones-teste")
janelas = {}


def cor(nome):
    c = zlib.crc32(nome.encode())
    return [64 + (c >> s & 0x7f) for s in (0, 8, 16)]


def nova(nome, tamanho="300x200", minimo=None):
    w = Gtk.Window(title=nome)
    w.set_default_size(*(int(v) for v in tamanho.split("x")))
    if minimo:
        w.set_size_request(*(int(v) for v in minimo.split("x")))
    css = Gtk.CssProvider()
    pinta(css, nome)
    caixa = Gtk.Box()
    caixa.get_style_context().add_provider(css, 800)
    w.add(caixa)
    menu = Gtk.Menu()
    for n in range(6):
        menu.append(Gtk.MenuItem(label=f"item {n}", width_request=200))
    menu.attach_to_widget(w)
    menu.show_all()
    w.connect("button-press-event", lambda _, e: e.button == 3 and menu.popup_at_pointer(e))
    w.add_events(Gdk.EventMask.TOUCHPAD_GESTURE_MASK)
    w.connect("event", deslize, nome)
    w.connect("destroy", lambda _: janelas.pop(nome, None))
    w.connect("configure-event", configurada)
    w.css = css
    w.lenta = 0
    w.configures = 0
    janelas[nome] = w
    return w


def pinta(css, nome):
    css.load_from_data(b"box { background: rgb(%d,%d,%d); }" % tuple(cor(nome)))


def configurada(w, e):
    w.configures += 1
    time.sleep(w.lenta / 1000)
    return False


def deslize(w, e, nome):
    if e.type == Gdk.EventType.TOUCHPAD_SWIPE:
        fase = e.touchpad_swipe.phase
        if fase == Gdk.TouchpadGesturePhase.BEGIN:
            w.set_title(f"{nome}:{e.touchpad_swipe.n_fingers}")
        elif fase in (Gdk.TouchpadGesturePhase.END, Gdk.TouchpadGesturePhase.CANCEL):
            w.set_title(nome)
    return False


def comando(linha):
    op, *args = linha.split()
    if op == "open":
        nova(*args).show_all()
    elif op == "fixed":
        w = nova(*args)
        w.set_size_request(*(int(v) for v in args[1].split("x")))
        w.set_resizable(False)
        w.show_all()
    elif op == "dialog":
        w = nova(args[0], "200x120")
        w.set_transient_for(janelas[args[1]])
        w.set_modal(True)
        w.show_all()
    elif op == "title":
        janelas[args[0]].set_title(" ".join(args[1:]))
    elif op == "paint":
        pinta(janelas[args[0]].css, args[1])
    elif op == "slow":
        janelas[args[0]].lenta = int(args[1])
    elif op == "configures":
        return f" {janelas[args[0]].configures}"
    elif op == "close":
        janelas[args[0]].destroy()
    elif op == "minimize":
        janelas[args[0]].iconify()
    else:
        getattr(janelas[args[0]], op)()


def entrada(canal, _):
    linha = canal.readline()
    if not linha:
        Gtk.main_quit()
        return False
    resposta = comando(linha) or ""
    Gdk.Display.get_default().flush()
    print("ok" + resposta, flush=True)
    return True


GLib.io_add_watch(sys.stdin, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN | GLib.IOCondition.HUP,
                  lambda f, c: entrada(sys.stdin, c))
Gtk.main()
