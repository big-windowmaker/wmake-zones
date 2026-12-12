#!/usr/bin/python3 -I
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Rolagem contínua no wlmaker: colunas, visualização, recorte, foco, grupos,
# abas, áreas de trabalho e monitores. Um wlmaker aninhado num Xvfb próprio
# (renderizador pixman), comandado pelo socket e lido pelo "status --json".
# Saída TAP.
#
#   WLMAKER=/caminho/wlmaker tests/wayland-strip.py [CASO...]
#
# Precisa de Xvfb, xdotool, grim, wlr-randr e python3-gobject; sem eles, "skip".
import glob
import io
import json
import os
import re
import select
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib

AQUI = os.path.dirname(os.path.abspath(__file__))
WLMAKER = os.environ.get("WLMAKER") or shutil.which("wlmaker")
# O cliente só existe com o X11: o meson passa o do build, ou vazio sem ele.
CLIENTE = os.environ.get("WMAKE_ZONES", shutil.which("wmake-zones"))
CONF = """[General]
Zones=true
Scroll=true
Gap=0
OuterGap=0
[Scroll]
Width=50
Gap=0
OuterGap=0
"""
JUNTOS = CONF.replace("[Scroll]\n", "[Scroll]\nMonitors=joined\n")
FIXAS = CONF + "[DynamicWorkspaces]\nEnabled=false\n"

# Como o Big WindowMaker: quatro áreas sem nome além do número.
ESTADO = """{
  Clip = { Output = { Name = "*"; }; Edge = BOTTOM; Anchor = RIGHT; };
  Workspaces = ( { Name = "1"; }, { Name = "2"; }, { Name = "3"; }, { Name = "4"; } );
}"""

# O Config.plist do sistema, sem o Autostart: um terminal aberto por ele
# entraria na faixa e mudaria a ordem das janelas.
SISTEMA = "/etc/xdg/wlmaker/Config.plist"


def sem_autostart():
    with open(SISTEMA, encoding="utf-8") as f:
        texto = f.read()
    novo, n = re.subn(r"\bAutostart\s*=\s*\(.*?\);", "Autostart = ();", texto, flags=re.DOTALL)
    if n != 1:
        raise Falha(f"Autostart não encontrado em {SISTEMA}")
    return novo


# Todas as janelas com a moldura do wlmaker, como no Big WindowMaker.
MOLDURA = """{
  Keyboard = {
    XkbRMLVO = { Rules = "evdev"; Model = "pc105"; Layout = "us"; Variant = ""; Options = ""; };
    Repeat = { Delay = 300; Rate = 25; };
  };
  Outputs = ({ Name = "*"; Transformation = Normal; Scale = 1.0; });
  ScreenLock = { IdleSeconds = 0; Command = ""; };
  Decoration = { Mode = SuggestServer; };
  HotCorner = { TriggerDelay = 500; };
  KeyBindings = {};
  WindowAttributes = { "*" = { ServerDecoration = Yes; }; };
}"""


class Falha(Exception):
    pass


class Lab:
    """Xvfb, wlmaker e um processo de janelas, num HOME temporário."""

    def __init__(self, conf=CONF, saidas=1, modo="scroll", gestos=False, moldura=False):
        self.tmp = tempfile.mkdtemp(prefix="wzs.", dir="/tmp")
        self.procs = []
        self.gestos = None
        self.log = open(self.tmp + "/wlmaker.log", "w+")
        try:
            self.sobe(conf, saidas, modo, gestos, moldura)
        except BaseException as e:
            texto = self.encerra()
            if isinstance(e, Falha):
                raise Falha(f"{e}\n{texto[-1500:]}") from None
            raise

    def sobe(self, conf, saidas, modo, gestos, moldura):
        self.saidas = saidas
        self.conf = self.tmp + "/home/.config/wmake-zones/wmake-zones.conf"
        os.makedirs(os.path.dirname(self.conf))
        os.makedirs(self.tmp + "/run", mode=0o700)
        self.escreve_conf(conf)
        r, w = os.pipe()
        try:
            self.xvfb = self.roda(["Xvfb", "-displayfd", str(w), "-screen", "0", "2200x900x24", "-nolisten", "tcp"],
                                  env=os.environ, pass_fds=(w,))
            os.close(w)
            w = None
            pronto, _, _ = select.select([r], [], [], 10)
            numero = os.read(r, 16).decode().strip() if pronto else ""
        finally:
            os.close(r)
            if w is not None:
                os.close(w)
        if not numero.isdigit():
            raise Falha("o Xvfb não deu o número do display em 10 s")
        self.display = ":" + numero
        self.env = {k: v for k, v in os.environ.items() if k not in ("WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS")}
        self.env.update(HOME=self.tmp + "/home", XDG_CONFIG_HOME=self.tmp + "/home/.config",
                        XDG_RUNTIME_DIR=self.tmp + "/run", XDG_SESSION_TYPE="wayland", DISPLAY=self.display,
                        NO_AT_BRIDGE="1", GSETTINGS_BACKEND="memory", GIO_USE_VFS="local", GDK_BACKEND="wayland",
                        ASAN_OPTIONS="detect_leaks=0:verify_asan_link_order=0")
        with open(self.tmp + "/State.plist", "w") as f:
            f.write(ESTADO)
        extra = self.liga_gestos() if gestos else {}
        args = [WLMAKER, "--log_to_stderr", "--state_file", self.tmp + "/State.plist"]
        if moldura:
            with open(self.tmp + "/Config.plist", "w") as f:
                f.write(MOLDURA)
            args += ["--config_file", self.tmp + "/Config.plist"]
        else:
            os.makedirs(self.tmp + "/home/.config/wlmaker")
            with open(self.tmp + "/home/.config/wlmaker/Config.plist", "w") as f:
                f.write(sem_autostart())
        self.wlmaker = self.roda(args,
                                 env=dict(self.env, WLR_BACKENDS="x11", WLR_RENDERER="pixman",
                                          WLR_X11_OUTPUTS=str(saidas), **extra), log=self.log)
        self.sock = self.espera(lambda: next(iter(glob.glob(self.tmp + "/run/wmake-zones/*.sock")), None), "socket")
        self.env["WAYLAND_DISPLAY"] = next(
            n for n in os.listdir(self.tmp + "/run") if n.startswith("wayland-") and n[8:].isdigit())
        self.espera(lambda: self.cmd("ping") == "pong", "ping")
        self.espera(lambda: len(self.estado()["outputs"]) == saidas, "saídas")
        self.app = self.roda(["/usr/bin/python3", "-I", AQUI + "/tools/janelas.py"], env=self.env,
                             log=self.log, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.aponta(500, 740)
        self.cmd("mode " + modo)
        self.espera(lambda: self.estado()["mode"] == modo, "modo")

    def roda(self, args, log=subprocess.DEVNULL, **kw):
        kw.setdefault("stdout", log)
        p = subprocess.Popen(args, stderr=log, **kw)
        self.procs.append(p)
        return p

    def liga_gestos(self):
        """O emissor de gestos (tools/gestos.c): o aninhado não tem touchpad."""
        so, fifo = self.tmp + "/gestos.so", self.tmp + "/gestos"
        opcoes = subprocess.run(["pkg-config", "--cflags", "--libs", "wlroots-0.20", "wayland-server"],
                                stdout=subprocess.PIPE, text=True, check=True).stdout.split()
        subprocess.run(["cc", "-shared", "-fPIC", "-o", so, AQUI + "/tools/gestos.c", *opcoes], check=True)
        os.mkfifo(fifo)
        self.gestos = os.open(fifo, os.O_RDWR)
        return {"LD_PRELOAD": so, "GESTOS": fifo}

    def gesto(self, *linhas):
        os.write(self.gestos, "".join(n + "\n" for n in linhas).encode())

    def desliza(self, dx, dy, dedos=3, ms=20, repouso=200, solta=True):
        """Os dedos andam (dx, dy) em 10 passos de ms cada, depois dos 16 px que escolhem a direção."""
        inicio = (16 if dx > 0 else -16, 0) if abs(dx) > abs(dy) else (0, 16 if dy > 0 else -16)
        self.gesto(f"begin {dedos}", "update %d %d 10" % inicio, *[f"update {dx / 10} {dy / 10} {ms}"] * 10)
        if solta:
            self.gesto(f"end 0 {repouso}")
            time.sleep(0.1)
            self.parado()

    def escreve_conf(self, texto):
        with open(self.conf, "w") as f:
            f.write(texto)

    def cmd(self, linha):
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(5)
            s.connect(self.sock)
            s.sendall(linha.encode() + b"\n")
            partes = []
            while parte := s.recv(65536):
                partes.append(parte)
        return b"".join(partes).decode(errors="replace").strip()

    def janela(self, linha):
        self.app.stdin.write(linha + "\n")
        self.app.stdin.flush()
        # Uma linha por comando: nada fica no buffer do stdout entre eles.
        pronto, _, _ = select.select([self.app.stdout], [], [], 10)
        resposta = self.app.stdout.readline() if pronto else "sem resposta em 10 s"
        if not resposta.startswith("ok"):
            self.log.seek(0)
            raise Falha("janelas.py: " + linha + ": " + resposta.strip() + "\n" + self.log.read()[-1500:])
        return resposta[2:].strip()

    def estado(self):
        return json.loads(self.cmd("status --json"))

    def espera(self, cond, que, limite=8):
        fim = time.monotonic() + limite
        while time.monotonic() < fim:
            try:
                if v := cond():
                    return v
            except (OSError, KeyError, ValueError, StopIteration):
                pass
            time.sleep(0.03)
        raise Falha("esperei por: " + que)

    def abre(self, *nomes, args=""):
        for n in nomes:
            self.janela(f"open {n} {args}")
            self.espera(lambda: self.acha(n), "janela " + n)
        self.parado()

    # --- leitura do estado ---

    def areas(self, saida=0):
        return self.estado()["outputs"][saida]["workspaces"]

    def area(self, saida=0):
        return next(a for a in self.areas(saida) if a["shown"])

    def acha(self, nome):
        for o in self.estado()["outputs"]:
            for a in o["workspaces"]:
                for j in [j for c in a.get("columns", []) for j in c["windows"]] + a["windows"]:
                    if j["title"] == nome:
                        return dict(j, output=o["name"], workspace=a["number"])
        return None

    def ordem(self, saida=0):
        """As colunas da área mostrada: "a b c", com "[a b]" para um grupo e "<a b>" para abas."""
        fim = []
        for c in self.area(saida).get("columns", []):
            n = " ".join(j["title"] for j in c["windows"])
            fim.append(f"<{n}>" if c["tabbed"] else f"[{n}]" if len(c["windows"]) > 1 else n)
        return " ".join(fim)

    def larguras(self, saida=0):
        return [c["width"] for c in self.area(saida).get("columns", [])]

    def foco(self):
        for o in self.estado()["outputs"]:
            for a in o["workspaces"]:
                for j in [j for c in a.get("columns", []) for j in c["windows"]] + a["windows"]:
                    if j["focused"]:
                        return j["title"]
        return None

    def parado(self):
        """Espera o estado parar de mudar (tamanhos adotados, animação no fim)."""
        antes = None
        fim = time.monotonic() + 5
        while time.monotonic() < fim:
            agora = self.cmd("status --json")
            if agora == antes:
                time.sleep(0.2)
                return
            antes = agora
            time.sleep(0.06)
        raise Falha("o estado não parou de mudar em 5 s")

    def tela(self, saida=None):
        """A tela, ou a de uma saída, em PPM."""
        args = ["grim", "-t", "ppm"] + (["-o", saida] if saida else []) + ["-"]
        return subprocess.run(args, env=self.env, stdout=subprocess.PIPE, check=True).stdout

    def imagem(self, saida=None):
        """A tela, como uma função (x, y) -> (r, g, b)."""
        ppm = io.BytesIO(self.tela(saida))
        ppm.readline()
        larg, _ = (int(v) for v in ppm.readline().split())
        ppm.readline()
        dados = ppm.read()
        return lambda x, y: tuple(dados[(y * larg + x) * 3:(y * larg + x) * 3 + 3])

    def xdotool(self, *args):
        subprocess.run(["xdotool", *(str(a) for a in args)], env=self.env, check=True)

    def aponta(self, x, y, *depois):
        """Leva o ponteiro a um ponto do layout: a janela do Xvfb vale por todas as saídas."""
        self.xdotool("mousemove", x // self.saidas, y, *depois)

    def arrasta(self, de, para):
        meio = (de[0] + para[0]) // 2, (de[1] + para[1]) // 2
        self.xdotool("mousemove", *de, "mousedown", 1, "mousemove", *meio, "sleep", "0.1", "mousemove", *para,
                     "sleep", "0.1", "mouseup", 1)
        self.parado()

    def alterna(self, nome):
        """Alt+Tab até NOME ter o foco (traz de volta a minimizada)."""
        for n in range(1, 10):
            self.xdotool("keydown", "alt", *["key", "Tab"] * n, "keyup", "alt")
            self.parado()
            if self.foco() == nome:
                return
        raise Falha("Alt+Tab não chegou a " + nome)

    def vivo(self):
        return self.wlmaker.poll() is None

    def encerra(self):
        """Encerra os processos e apaga o HOME temporário; devolve o log do wlmaker."""
        # Um de cada vez, o Xvfb por último: o wlmaker não perde o X no meio da saída.
        for p in reversed(self.procs):
            if p.poll() is None:
                p.send_signal(signal.SIGTERM)
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
        if self.gestos is not None:
            os.close(self.gestos)
        self.log.seek(0)
        texto = self.log.read()
        self.log.close()
        shutil.rmtree(self.tmp, ignore_errors=True)
        return texto

    def fim(self):
        saiu = self.vivo()
        texto = self.encerra()
        if not saiu:
            raise Falha("o wlmaker caiu:\n" + texto[-3000:])
        # encerra() manda SIGTERM; o SIGKILL dele quer dizer que o wlmaker travou ao sair.
        if self.wlmaker.returncode not in (0, -signal.SIGTERM):
            raise Falha(f"o wlmaker saiu com {self.wlmaker.returncode} ao encerrar:\n" + texto[-3000:])
        if "ERROR: AddressSanitizer" in texto or "runtime error:" in texto:
            raise Falha("sanitizador:\n" + texto[-6000:])


class Barra:
    """Cliente mínimo do ext-workspace-v1, como uma barra externa."""

    def __init__(self, l):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(l.tmp + "/run/" + l.env["WAYLAND_DISPLAY"])
        self.resto = b""
        self.areas = {}
        self.prontos = 0
        self.grupo = self.gerente = None
        self.pede(1, 1, struct.pack("=I", 2))  # wl_display.get_registry

    def pede(self, objeto, pedido, dados=b""):
        self.s.sendall(struct.pack("=II", objeto, (8 + len(dados)) << 16 | pedido) + dados)

    def le(self, tempo=0.3):
        """As áreas, na ordem: "1 2* 3", com um asterisco nas ativas."""
        self.s.settimeout(tempo)
        try:
            while parte := self.s.recv(65536):
                self.resto += parte
                while len(self.resto) >= 8:
                    objeto, t = struct.unpack_from("=II", self.resto)
                    if t >> 16 < 8:
                        raise Falha(f"mensagem de {t >> 16} bytes do objeto {objeto}")
                    if len(self.resto) < t >> 16:
                        break
                    self.evento(objeto, t & 0xffff, self.resto[8:t >> 16])
                    self.resto = self.resto[t >> 16:]
            raise Falha("o wlmaker fechou a conexão da barra")
        except TimeoutError:
            pass
        return " ".join(a["nome"] + "*" * a["ativa"] for a in sorted(self.areas.values(), key=lambda a: a["ordem"]))

    def evento(self, objeto, op, dados):
        def texto(de=0):
            return dados[de + 4:de + 3 + struct.unpack_from("=I", dados, de)[0]]
        u32 = struct.unpack_from("=I", dados)[0] if len(dados) >= 4 else None
        if objeto == 1 and op == 0:
            raise Falha("erro do protocolo: " + repr(dados))
        if objeto == 2 and op == 0 and texto(4) == b"ext_workspace_manager_v1":
            self.gerente = 3
            self.pede(2, 0, dados + struct.pack("=I", 3))
        elif objeto == 3 and self.gerente:
            if op == 0:
                self.grupo = u32
            elif op == 1:
                self.areas[u32] = {"nome": "", "ordem": 0, "ativa": 0, "grupo": False}
            elif op == 2:
                self.prontos += 1
        elif objeto == self.grupo and op == 3:
            self.areas[u32]["grupo"] = True
        elif objeto in self.areas:
            if op == 1:
                self.areas[objeto]["nome"] = texto().decode()
            elif op == 2:
                self.areas[objeto]["ordem"] = struct.unpack_from("=I", dados, 4)[0]
            elif op == 3:
                self.areas[objeto]["ativa"] = u32 & 1
            elif op == 5:
                del self.areas[objeto]

    def ativa(self, nome):
        self.pede(next(i for i, a in self.areas.items() if a["nome"] == nome), 1)
        self.pede(self.gerente, 0)


def cor(nome):
    c = zlib.crc32(nome.encode())
    return tuple(64 + (c >> s & 0x7f) for s in (0, 8, 16))


def igual(que, veio, quer):
    if veio != quer:
        raise Falha(f"{que}: veio {veio!r}, esperado {quer!r}")


def verdade(que, v):
    if not v:
        raise Falha(que)


# --- Casos -----------------------------------------------------------------

CASOS = []


def caso(titulo, **lab):
    def registra(f):
        CASOS.append((f.__name__, titulo, lab, f))
        return f
    return registra


@caso("três janelas de 50%: as larguras não mudam")
def tres_janelas(l):
    l.abre("a", "b", "c")
    igual("ordem", l.ordem(), "a b c")
    igual("larguras", l.larguras(), [512, 512, 512])
    igual("caixa de c", l.acha("c")["box"], [512, 0, 512, 704])
    igual("foco", l.foco(), "c")


@caso("dez janelas: a faixa cresce para o lado")
def dez_janelas(l):
    l.abre(*"abcdefghij")
    igual("larguras", l.larguras(), [512] * 10)
    igual("a, à esquerda", l.acha("a")["box"][0], -4096)
    verdade("a fora da vista", not l.acha("a")["visible"])
    verdade("j à vista", l.acha("j")["visible"])


@caso("coluna parcial: aparece e é recortada na área útil")
def coluna_parcial(l):
    l.abre("a", "b", "c")
    l.cmd("column width 67%")
    l.parado()
    b, c = l.acha("b")["box"], l.acha("c")["box"]
    igual("c inteira, à direita", c[0] + c[2], 1024)
    verdade(f"b aparece em parte ({b})", b[0] < c[0] and b[0] + b[2] == c[0] and b[0] < 0 < b[0] + b[2])
    px = l.imagem()
    igual("cor na parte visível de b", px(20, 300), cor("b"))
    igual("cor de c", px(c[0] + 40, 300), cor("c"))


@caso("fechar sem foco: a visualização fica, e o foco também")
def fecha_sem_foco(l):
    l.abre(*"abcde")
    l.cmd("scroll left")
    l.parado()
    antes = l.acha("d")["box"]
    l.janela("close b")
    l.espera(lambda: l.ordem() == "a c d e", "b sair")
    l.parado()
    igual("foco", l.foco(), "d")
    igual("d não saiu do lugar", l.acha("d")["box"], antes)


@caso("fechar a ativa: o foco vai para a coluna vizinha")
def fecha_ativa(l):
    l.abre(*"abcd")
    l.cmd("scroll first")
    l.cmd("scroll right")
    l.parado()
    igual("foco em b", l.foco(), "b")
    l.janela("close b")
    l.espera(lambda: l.ordem() == "a c d", "b sair")
    l.parado()
    igual("foco em c", l.foco(), "c")


@caso("fechar a recém-aberta: volta à anterior, com a visualização de antes")
def fecha_recente(l):
    l.abre(*"abcd")
    l.cmd("scroll first")
    l.parado()
    antes = l.acha("a")["box"]
    l.abre("x")
    igual("ordem", l.ordem(), "a x b c d")
    l.janela("close x")
    l.espera(lambda: l.ordem() == "a b c d", "x sair")
    l.parado()
    igual("foco em a", l.foco(), "a")
    igual("a no lugar de antes", l.acha("a")["box"], antes)


@caso("agrupar, reordenar, alturas e separar")
def grupo(l):
    l.abre(*"abc")
    l.cmd("column merge left")
    l.parado()
    igual("juntas", l.ordem(), "a [b c]")
    igual("alturas iguais", [l.acha(n)["box"][3] for n in "bc"], [352, 352])
    l.cmd("move up")
    l.parado()
    igual("c acima", l.ordem(), "a [c b]")
    igual("foco em c", l.foco(), "c")
    l.cmd("column height 25%")
    l.parado()
    igual("alturas", [l.acha(n)["box"][3] for n in "cb"], [176, 528])
    l.cmd("column height equal")
    l.parado()
    igual("alturas iguais outra vez", [l.acha(n)["box"][3] for n in "cb"], [352, 352])
    l.cmd("column split")
    l.parado()
    igual("separadas", l.ordem(), "a b c")
    igual("foco segue em c", l.foco(), "c")


@caso("abas: uma à vista, barra com os títulos; clique, roda, arraste e teclado trocam")
def abas(l):
    l.abre(*"abcx")
    l.cmd("scroll left")
    l.cmd("column merge left")
    l.cmd("scroll left")
    l.cmd("scroll left")
    l.cmd("scroll right")
    l.parado()
    igual("grupo", l.ordem(), "a [b c] x")
    igual("sem abas, duas alturas", [l.acha(n)["box"][3] for n in "bc"], [352, 352])
    largura = l.larguras()[1]
    l.cmd("scroll down")
    l.cmd("column tabbed on")
    l.parado()
    igual("em abas, com o foco e a largura de antes", (l.ordem(), l.foco(), l.larguras()[1]), ("a <b c> x", "c", largura))
    c = l.acha("c")["box"]
    igual("a aba ocupa a coluna toda", c[3], 704)
    verdade("b atrás", not l.acha("b")["visible"])
    meio = c[0] + 256
    igual("cor de c", l.imagem()(meio, 300), cor("c"))
    l.aponta(c[0] + 100, 10, "click", 1)
    l.espera(lambda: l.foco() == "b", "clique na aba b")
    l.parado()
    igual("cor de b, do mesmo tamanho", (l.imagem()(meio, 300), l.acha("b")["box"]), (cor("b"), c))
    l.aponta(c[0] + 100, 10, "click", 5)
    l.espera(lambda: l.foco() == "c", "roda na barra")
    l.cmd("scroll up")
    l.espera(lambda: l.foco() == "b", "para cima")
    l.parado()
    l.arrasta((c[0] + 100, 10), (c[0] + 400, 10))
    igual("aba arrastada", (l.ordem(), l.foco()), ("a <c b> x", "b"))
    l.janela("title c Planilha de novembro")
    l.parado()
    igual("o título acompanha", l.ordem(), "a <Planilha de novembro b> x")
    l.janela("title c c")
    l.cmd("column split")
    l.parado()
    igual("separar a aba", (l.ordem(), l.foco()), ("a <c> b x", "b"))
    igual("sem barra, altura cheia", l.acha("b")["box"][3], 704)
    l.cmd("column merge left")
    l.parado()
    igual("a coluna continua em abas", l.ordem(), "a <c b> x")
    l.abre("y")
    igual("janela nova: coluna ao lado", l.ordem(), "a <c b> y x")
    l.cmd("scroll left")
    l.cmd("column tabbed off")
    l.parado()
    igual("de volta a empilhadas", (l.ordem(), l.foco()), ("a [c b] y x", "b"))
    igual("duas alturas", [l.acha(n)["box"][3] for n in "bc"], [352, 352])


@caso("abas: tela cheia, fechar a ativa, outro modo e volta")
def abas_estados(l):
    l.abre(*"abc")
    l.cmd("column merge left")
    l.cmd("column tabbed on")
    l.parado()
    caixa = l.acha("c")["box"]
    l.janela("fullscreen c")
    l.espera(lambda: l.acha("c")["fullscreen"], "tela cheia")
    l.parado()
    igual("sem barra na tela cheia", l.imagem()(caixa[0] + 10, 5), cor("c"))
    l.janela("unfullscreen c")
    l.espera(lambda: not l.acha("c")["fullscreen"], "sair")
    l.parado()
    igual("a caixa de antes", l.acha("c")["box"], caixa)
    l.cmd("mode zones")
    l.espera(lambda: "columns" not in l.area(), "zonas")
    l.parado()
    l.cmd("mode scroll")
    l.espera(lambda: "columns" in l.area(), "faixa")
    l.parado()
    igual("as abas voltam", (l.ordem(), l.foco(), l.acha("c")["box"]), ("a <b c>", "c", caixa))
    l.janela("close c")
    l.espera(lambda: not l.acha("c"), "fechar")
    l.parado()
    igual("fica a outra, sem barra", (l.foco(), l.acha("b")["box"]), ("b", caixa))


@caso("larguras: predefinidas, fixa, relativa, cheia e expandida")
def larguras(l):
    l.abre(*"ab")
    for arg, quer in (("25%", 256), ("33%", 337), ("50%", 512), ("67%", 686), ("75%", 768), ("100%", 1024),
                      ("300", 300), ("+100", 400), ("-50", 350)):
        l.cmd("column width " + arg)
        igual("largura " + arg, l.larguras()[1], quer)
    l.cmd("column full")
    igual("cheia", l.larguras()[1], 1024)
    l.cmd("column full")
    igual("de volta", l.larguras()[1], 350)
    l.cmd("column expand")
    igual("expandida no que sobra", l.larguras(), [512, 512])
    verdade("argumento inválido é recusado", "error=" in l.cmd("column width banana"))
    igual("e nada muda", l.larguras(), [512, 512])


@caso("maximizar: a coluna ocupa a área; de novo, volta")
def maximiza(l):
    l.abre(*"ab")
    l.janela("maximize b")
    l.espera(lambda: l.larguras()[1] == 1024, "coluna cheia")
    l.parado()
    igual("b na área toda", l.acha("b")["box"], [0, 0, 1024, 704])
    l.janela("maximize b")
    l.espera(lambda: l.larguras()[1] == 512, "largura de antes")


@caso("tela cheia e de volta: a coluna e as larguras ficam")
def tela_cheia(l):
    l.abre(*"abc")
    l.cmd("scroll left")
    l.parado()
    l.janela("fullscreen b")
    l.espera(lambda: l.acha("b")["fullscreen"], "tela cheia")
    l.parado()
    igual("cor de b na tela toda", (l.imagem()(5, 5), l.imagem()(1018, 760)), (cor("b"), cor("b")))
    l.cmd("scroll right")
    l.parado()
    igual("foco em c", l.foco(), "c")
    igual("c à vista, b escondida", l.imagem()(1000, 300), cor("c"))
    l.cmd("scroll left")
    l.parado()
    igual("b outra vez na tela toda", l.imagem()(1018, 760), cor("b"))
    l.janela("unfullscreen b")
    l.espera(lambda: not l.acha("b")["fullscreen"], "sair da tela cheia")
    l.parado()
    igual("ordem", l.ordem(), "a b c")
    igual("larguras", l.larguras(), [512] * 3)
    igual("altura de b", l.acha("b")["box"][3], 704)


@caso("minimizar e restaurar: volta à coluna, à linha e à largura")
def minimiza(l):
    l.abre(*"abcd")
    l.cmd("scroll first")
    l.cmd("scroll right")
    l.cmd("column width 33%")
    l.parado()
    l.janela("minimize b")
    l.espera(lambda: l.ordem() == "a c d", "b sair")
    l.parado()
    igual("foco na vizinha", l.foco(), "c")
    l.alterna("b")
    igual("ordem", l.ordem(), "a b c d")
    igual("larguras", l.larguras(), [512, 337, 512, 512])


@caso("diálogo modal: flutua acima da faixa, e o foco volta ao pai")
def dialogo(l):
    l.abre(*"ab")
    l.janela("dialog d b")
    l.espera(lambda: l.acha("d"), "diálogo")
    l.parado()
    d = l.acha("d")
    verdade("fora da faixa", not d["column"])
    igual("foco", l.foco(), "d")
    igual("ordem", l.ordem(), "a b")
    x, y, w, h = d["box"]
    igual("acima das colunas", l.imagem()(x + w // 2, y + h // 2), cor("d"))
    l.janela("close d")
    l.espera(lambda: not l.acha("d"), "diálogo fechar")
    l.parado()
    igual("foco no pai", l.foco(), "b")


@caso("janela de tamanho fixo: não entra na faixa")
def fixa(l):
    l.abre("a")
    l.janela("fixed f 240x120")
    l.espera(lambda: l.acha("f"), "f")
    l.parado()
    igual("ordem", l.ordem(), "a")


@caso("tamanho mínimo: a coluna aparece com ele, e guarda a largura pedida")
def minimo(l):
    l.abre("a")
    l.abre("g", args="300x200 700x300")
    igual("g com o mínimo", l.acha("g")["box"][2] >= 700, True)
    igual("larguras guardadas", l.larguras(), [512, 512])


@caso("R -> Z -> R e R -> desligado -> R: ordem, larguras, grupos, foco e visualização")
def memoria(l):
    l.abre(*"abcdef")
    l.cmd("column merge left")
    l.cmd("scroll first")
    l.cmd("scroll right")
    l.cmd("column width 33%")
    l.cmd("scroll right")
    l.parado()
    def quadro():
        return l.ordem(), l.larguras(), l.foco(), l.area()["view"], [l.acha(n)["box"] for n in "abcdef"]
    antes = quadro()
    igual("ordem", antes[0], "a b c d [e f]")
    for modo in ("zones", "off", "tiling"):
        l.cmd("mode " + modo)
        l.espera(lambda: "columns" not in l.area(), "sair da faixa")
        l.parado()
        l.cmd("mode scroll")
        l.espera(lambda: "columns" in l.area(), "voltar à faixa")
        l.parado()
        igual("de volta de " + modo, quadro(), antes)


@caso("abrir e fechar depressa: o estado fica certo")
def depressa(l):
    for _ in range(5):
        for n in "abcdefgh":
            l.janela("open " + n)
        for n in "aceg":
            l.janela("close " + n)
        # O GTK mapeia as janelas na ordem que quiser.
        l.espera(lambda: sorted(l.ordem().split()) == list("bdfh"), "quatro janelas")
        for n in "bdfh":
            l.janela("close " + n)
        l.espera(lambda: l.ordem() == "", "nenhuma")
    verdade("wlmaker de pé", l.vivo())


@caso("comandos no meio da animação: valem na hora")
def interrompe(l):
    l.abre(*"abcdef")
    for _ in range(6):
        for op in ("scroll left", "scroll left", "scroll right", "scroll first", "scroll last"):
            l.cmd(op)
    igual("foco", l.foco(), "f")
    l.parado()
    igual("f no lugar", l.acha("f")["box"], [512, 0, 512, 704])


@caso("cliente lento: o tamanho pedido chega, sem vaivém de configures")
def lenta(l):
    l.abre(*"abc")
    l.janela("slow b 300")
    l.cmd("scroll left")
    l.parado()
    igual("foco em b", l.foco(), "b")
    time.sleep(1)
    antes = int(l.janela("configures b"))
    for arg in ("67%", "33%", "75%"):
        l.cmd("column width " + arg)
    l.espera(lambda: l.acha("b")["box"][2] == 768, "b com 75%")
    time.sleep(1.5)
    depois = int(l.janela("configures b"))
    time.sleep(1.5)
    igual("configures param", int(l.janela("configures b")), depois)
    # No máximo um por largura pedida.
    verdade(f"configures: {depois - antes}", depois - antes <= 3)
    b, c = l.acha("b")["box"], l.acha("c")["box"]
    igual("c logo depois de b", c[0], b[0] + b[2])


@caso("fechar durante a animação: a faixa termina certa", conf=CONF + "[ScrollAnimations]\nProfile=fluid\n")
def fecha_animando(l):
    l.abre(*"abcde")
    l.cmd("scroll first")
    l.janela("close a")
    l.cmd("column width 75%")
    l.janela("close c")
    l.cmd("scroll last")
    l.janela("close e")
    l.espera(lambda: l.ordem() == "b d", "a, c e e saírem")
    l.parado()
    verdade("wlmaker de pé", l.vivo())
    igual("foco", l.foco(), "d")
    d = l.acha("d")["box"]
    verdade(f"d inteira na tela ({d})", d[0] >= 0 and d[0] + d[2] <= 1024)


@caso("configuração: aplicada na hora; a inválida é recusada com o motivo")
def configuracao(l):
    l.abre(*"ab")
    l.escreve_conf(CONF.replace("Gap=0\nOuterGap=0\n", "Gap=10\nOuterGap=20\n"))
    l.cmd("reload")
    l.parado()
    igual("folgas", (l.acha("a")["box"][0], l.acha("a")["box"][1]), (20, 20))
    certo = l.acha("a")["box"]
    l.escreve_conf(CONF + "CenterFocused=talvez\n")
    l.cmd("reload")
    l.parado()
    verdade("motivo: " + str(l.estado()["config_error"]), "CenterFocused" in (l.estado()["config_error"] or ""))
    igual("a anterior continua", l.acha("a")["box"], certo)
    l.escreve_conf(CONF)
    l.cmd("reload")
    l.parado()
    igual("consertada", (l.estado()["config_error"], l.acha("a")["box"][0]), (None, 0))


@caso("reiniciar as configurações: o padrão volta, as janelas à vista", cliente=True)
def reinicia(l):
    l.abre(*"abcd")
    # Como o botão das Preferências: o cliente desliga tudo e o arquivo sai.
    subprocess.run([CLIENTE, "--reset"], env=l.env, stdout=subprocess.DEVNULL, check=True, timeout=10)
    with open(l.conf) as f:
        gravado = f.read().split()
    verdade(f"o cliente desligou as zonas: {gravado}", "Zones=false" in gravado and "Autotile=false" in gravado)
    os.rename(l.conf, l.conf + ".bak")
    l.cmd("reload")
    l.parado()
    verdade("wlmaker de pé", l.vivo())
    igual("modo padrão", l.estado()["mode"], "zones")
    for n in "abcd":
        j = l.acha(n)
        verdade(f"{n} na tela ({j['box']})", 0 <= j["box"][0] and j["box"][0] + j["box"][2] <= 1024)
    l.cmd("mode scroll")
    l.parado()
    igual("a faixa volta", sorted(l.ordem().split()), list("abcd"))


@caso("clique só na parte visível da coluna; fora dela, nada")
def cliques(l):
    l.abre(*"abc")
    l.cmd("column width 67%")
    l.parado()
    igual("foco", l.foco(), "c")
    l.xdotool("mousemove", 20, 300, "click", 1)
    l.espera(lambda: l.foco() == "b", "foco em b")
    l.parado()
    b = l.acha("b")["box"]
    verdade(f"b inteira na tela ({b})", b[0] >= 0 and b[0] + b[2] <= 1024)


@caso("arrastar: solta entre duas colunas, e dentro de uma")
def arrasta(l):
    l.abre(*"abc")
    l.cmd("scroll first")
    l.parado()
    l.arrasta((200, 12), (1000, 300))
    igual("a à direita de b", l.ordem(), "b a c")
    igual("foco segue em a", l.foco(), "a")
    igual("larguras", l.larguras(), [512] * 3)
    l.cmd("scroll first")
    l.parado()
    l.arrasta((l.acha("a")["box"][0] + 200, 12), (l.acha("b")["box"][0] + 256, 600))
    igual("a embaixo de b", l.ordem(), "[b a] c")


@caso("arrastar até a borda: a faixa rola sozinha")
def borda(l):
    l.abre(*"abcdef")
    l.cmd("scroll first")
    l.parado()
    l.xdotool("mousemove", 200, 12, "mousedown", 1, "mousemove", 600, 300, "mousemove", 1021, 300)
    l.espera(lambda: l.area()["view"] > 1000, "a faixa rolar")
    l.xdotool("mousemove", 600, 300)
    parada = l.espera(lambda: l.area()["view"], "view")
    time.sleep(0.3)
    igual("para ao sair da borda", l.area()["view"], parada)
    l.xdotool("mouseup", 1)
    l.parado()
    verdade("a mais à direita: " + l.ordem(), l.ordem().split().index("a") >= 2)


@caso("redimensionar com o mouse: só a coluna muda")
def redimensiona(l):
    l.abre(*"abc")
    l.cmd("scroll first")
    l.parado()
    l.arrasta((508, 699), (612, 699))
    w = l.larguras()
    verdade(f"a mais larga ({w})", 590 <= w[0] <= 630)
    igual("as outras iguais", w[1:], [512, 512])
    igual("altura cheia", l.acha("a")["box"][3], 704)


@caso("dois monitores: uma faixa em cada, sem invadir o vizinho", saidas=2, conf=FIXAS)
def dois_monitores(l):
    l.abre(*"abc")
    l.aponta(1500, 740)
    l.cmd("column width 67%")
    l.abre("x")
    s = l.acha("x")["output"]
    igual("a b c no primeiro", l.ordem(0), "a b c")
    igual("x no segundo", (s, l.ordem(1)), ("X11-2", "x"))
    l.cmd("focus left")
    l.parado()
    igual("foco no vizinho", l.foco(), "c")
    l.cmd("scroll first")
    l.parado()
    b = l.acha("b")["box"]
    verdade(f"b passa da borda ({b})", b[0] < 1024 and l.acha("c")["box"][0] + 512 > 1024)
    px = l.imagem("X11-2")
    igual("x inteira no segundo", (px(20, 300), px(500, 300)), (cor("x"), cor("x")))


@caso("dois monitores: nada de uma janela, nem a moldura, aparece no vizinho", saidas=2, moldura=True)
def sem_vazar(l):
    l.abre("a")
    antes = l.tela("X11-2")
    l.abre(*"bcd")
    for largura in ("70%", "66%", "40%"):
        l.cmd("scroll first")
        l.cmd("column width " + largura)
        for coluna in "1234":
            l.cmd("scroll " + coluna)
            l.parado()
            onde = f"{largura}, coluna {coluna}, {[l.acha(n)['box'] for n in 'abcd']}"
            igual("o segundo monitor: " + onde, l.tela("X11-2") == antes, True)


def em_cada(l):
    """As colunas de cada monitor, da esquerda para a direita: "a b | c | "."""
    return " | ".join(l.ordem(n) for n in range(l.saidas))


def inteiras(l):
    """Entre dois monitores, nenhuma coluna partida: só nas pontas."""
    saidas = l.estado()["outputs"]
    for n, o in enumerate(saidas):
        x, _, larg, _ = o["area"]
        for c in next(a for a in o["workspaces"] if a["shown"]).get("columns", []):
            for j in c["windows"]:
                jx, _, jl, _ = j["box"]
                verdade(f"{j['title']} em {o['name']} ({j['box']}, área {o['area']})",
                        (n == 0 or jx >= x) and (n == len(saidas) - 1 or jx + jl <= x + larg))


@caso("monitores juntos: as colunas seguem de um para o outro, e voltam", saidas=3, conf=JUNTOS, moldura=True)
def juntos(l):
    quer = ("a |  | ", "a b |  | ", "a b | c | ", "a b | c d | ", "a b | c d | e", "a b | c d | e f")
    for n, q in zip("abcdef", quer):
        l.abre(n)
        igual("aberta " + n, (em_cada(l), l.foco()), (q, n))
        inteiras(l)
    l.abre("g")
    igual("tudo cheio: a primeira sai à esquerda", (em_cada(l), l.foco()), ("a b c | d e | f g", "g"))
    inteiras(l)
    for n in "fedcba":
        l.cmd("focus left")
        l.parado()
        igual("foco à esquerda", l.foco(), n)
        verdade(n + " à vista", l.acha(n)["visible"])
        inteiras(l)
    igual("a última sai à direita", em_cada(l), "a b | c d | e f g")
    l.cmd("focus left")
    igual("fim da faixa", l.foco(), "a")
    for n in "bcdefg":
        l.cmd("focus right")
        l.parado()
        igual("foco à direita", l.foco(), n)
    l.cmd("scroll first")
    l.parado()
    igual("primeira", l.foco(), "a")
    l.cmd("scroll last")
    l.parado()
    igual("última", l.foco(), "g")
    l.cmd("scroll 4")
    l.parado()
    igual("a quarta, contando todos os monitores", l.foco(), "d")
    l.janela("close b")
    l.parado()
    igual("fechar dá lugar à que estava fora", em_cada(l), "a c | d e | f g")
    verdade("todas à vista", all(l.acha(n)["visible"] for n in "acdefg"))


@caso("monitores juntos: mover troca de monitor na emenda; a largura e a tela cheia empurram", saidas=3, conf=JUNTOS)
def juntos_move(l):
    l.abre(*"abcdef")
    l.cmd("scroll 2")
    l.parado()
    for q in ("a c | b d | e f", "a c | d b | e f", "a c | d e | b f"):
        l.cmd("column move right")
        l.parado()
        igual("b à direita", (em_cada(l), l.foco()), (q, "b"))
        inteiras(l)
    for q in ("a c | d b | e f", "a c | b d | e f", "a b | c d | e f"):
        l.cmd("column move left")
        l.parado()
        igual("b à esquerda", (em_cada(l), l.foco()), (q, "b"))
    l.cmd("column move last")
    l.parado()
    igual("para o fim", (em_cada(l), l.foco()), ("a c | d e | f b", "b"))
    l.cmd("column move first")
    l.parado()
    igual("para o começo", (em_cada(l), l.foco()), ("b a | c d | e f", "b"))
    l.cmd("scroll 3")
    l.cmd("column width 100%")
    l.parado()
    igual("coluna cheia no meio", (em_cada(l), l.foco()), ("b a | c | d e f", "c"))
    inteiras(l)
    l.cmd("column width 50%")
    l.parado()
    igual("de volta", em_cada(l), "b a | c d | e f")
    l.janela("fullscreen d")
    l.parado()
    l.janela("unfullscreen d")
    l.parado()
    igual("tela cheia e de volta", em_cada(l), "b a | c d | e f")


@caso("monitores juntos: as áreas trocam em todos de uma vez, e uma vazia fica no fim", saidas=3, conf=JUNTOS)
def juntos_areas(l):
    l.abre(*"abc")
    igual("uma lista só", [[a["number"] for a in l.areas(n)] for n in range(3)], [[1, 2]] * 3)
    l.cmd("workspace next")
    l.parado()
    igual("a segunda, em todos", [l.area(n)["number"] for n in range(3)], [2, 2, 2])
    verdade("nada da primeira à vista", em_cada(l) == " |  | ")
    l.abre("x")
    igual("nasce outra", [a["number"] for a in l.areas()], [1, 2, 3])
    l.cmd("workspace previous")
    l.parado()
    igual("a primeira como estava", em_cada(l), "a b | c | ")
    l.cmd("workspace move-window 2")
    l.parado()
    igual("uma janela para a outra área", sorted(em_cada(l).replace("|", "").split()), ["c", "x"])
    l.escreve_conf(CONF)
    l.cmd("reload")
    l.parado()
    antes = [l.area(n)["number"] for n in range(3)]
    l.cmd("workspace next")
    l.parado()
    depois = [l.area(n)["number"] for n in range(3)]
    igual(f"separados: só um monitor troca de área ({antes} -> {depois})",
          sum(a != d for a, d in zip(antes, depois)), 1)
    l.cmd("workspace previous")
    l.parado()
    verdade("todas na faixa", all(l.acha(n)["column"] for n in "abcx"))
    l.escreve_conf(JUNTOS)
    l.cmd("reload")
    l.parado()
    verdade("juntos outra vez", all(l.acha(n)["column"] for n in "abcx"))
    inteiras(l)


@caso("monitores juntos: arrastar uma coluna para o outro monitor", saidas=3, conf=JUNTOS)
def juntos_arrasta(l):
    l.abre(*"abcd")
    l.cmd("scroll first")
    l.parado()
    a, d = l.acha("a")["box"], l.acha("d")["box"]
    meio = (a[0] + 200 + d[0]) // 2
    l.aponta(a[0] + 200, 12, "mousedown", 1)
    l.aponta(meio, 300, "sleep", "0.1")
    l.aponta(d[0], 300, "sleep", "0.1", "mouseup", 1)
    l.parado()
    igual("a entre c e d", (em_cada(l).replace("|", " ").split(), l.foco()), (list("bcad"), "a"))
    igual("a no segundo", l.acha("a")["output"], l.estado()["outputs"][1]["name"])
    inteiras(l)


@caso("monitores juntos: um sai e volta, e as colunas cabem no que há", saidas=3, conf=JUNTOS)
def juntos_sai(l):
    l.abre(*"abcdef")
    for _ in range(2):
        subprocess.run(["wlr-randr", "--output", "X11-2", "--off"], env=l.env, check=True)
        l.espera(lambda: len(l.estado()["outputs"]) == 2, "sair")
        l.parado()
        verdade("nenhuma se perde", sorted(l.ordem(0).split() + l.ordem(1).split()) == list("abcdef"))
        subprocess.run(["wlr-randr", "--output", "X11-2", "--on"], env=l.env, check=True)
        l.espera(lambda: len(l.estado()["outputs"]) == 3, "voltar")
        l.parado()
        verdade("todas à vista", all(l.acha(n)["visible"] for n in "abcdef"))
        inteiras(l)


@caso("monitores juntos: três dedos levam o foco de monitor em monitor", saidas=3, conf=JUNTOS, gestos=True)
def juntos_gesto(l):
    l.abre(*"abcd")
    l.cmd("scroll first")
    l.parado()
    l.desliza(-600, 0)
    igual("dois passos", l.foco(), "c")
    l.desliza(600, 0)
    igual("de volta", l.foco(), "a")


@caso("monitor sai e volta: as colunas mudam de monitor e voltam", saidas=2, conf=FIXAS)
def monitor_sai(l):
    l.abre(*"ab")
    l.aponta(1500, 740)
    l.abre(*"xyz")
    l.cmd("column width 67%")
    l.parado()
    antes = l.ordem(1), l.larguras(1)
    igual("no segundo", antes, ("x y z", [512, 512, 686]))
    for _ in range(3):
        subprocess.run(["wlr-randr", "--output", "X11-2", "--off"], env=l.env, check=True)
        l.espera(lambda: len(l.estado()["outputs"]) == 1, "sair")
        l.parado()
        igual("todas no que ficou", sorted(l.ordem(0).split()), list("abxyz"))
        subprocess.run(["wlr-randr", "--output", "X11-2", "--on"], env=l.env, check=True)
        l.espera(lambda: len(l.estado()["outputs"]) == 2, "voltar")
        l.parado()
        igual("de volta", (l.ordem(1), l.larguras(1)), antes)
        igual("o primeiro", l.ordem(0), "a b")


@caso("escala fracionária: colunas sem sobra nem fresta")
def escala(l):
    l.abre(*"abc")
    for e in ("1.5", "1.25", "0.75", "1"):
        subprocess.run(["wlr-randr", "--output", "X11-1", "--scale", e], env=l.env, check=True)
        l.parado()
        area = l.estado()["outputs"][0]["area"]
        b, c = l.acha("b")["box"], l.acha("c")["box"]
        igual("b encosta em c, escala " + e, b[0] + b[2], c[0])
        igual("c vai até a borda, escala " + e, c[0] + c[2], area[2])
        igual("altura, escala " + e, c[3], area[3])


@caso("flutuar e voltar: sai da faixa e fica por cima; volta à coluna ao lado")
def flutua(l):
    l.abre(*"abc")
    l.cmd("float")
    l.parado()
    igual("fora da faixa", l.ordem(), "a b")
    igual("com o foco", l.foco(), "c")
    l.cmd("float")
    l.parado()
    igual("na faixa", l.ordem(), "a b c")


@caso("menu de uma janela: passa por cima da coluna vizinha")
def menu(l):
    l.abre(*"ab")
    antes = l.imagem()(600, 330)
    l.aponta(480, 300, "click", 3)
    l.espera(lambda: l.imagem()(600, 330) != antes, "menu por cima de b")


# Áreas de trabalho dinâmicas: "1:2 2:0*" são as áreas de um monitor, com as
# janelas de cada uma e um asterisco na mostrada.


def areas(l, saida=0):
    fim = []
    for a in l.areas(saida):
        n = len(a["windows"]) + sum(len(c["windows"]) for c in a.get("columns", []))
        fim.append(f"{a['number']}:{n}" + ("*" if a["shown"] else ""))
    return " ".join(fim)


def quer_areas(l, quer, saida=0):
    try:
        l.espera(lambda: areas(l, saida) == quer, quer, 3)
    except Falha:
        raise Falha(f"áreas: veio {areas(l, saida)!r}, esperado {quer!r}") from None


@caso("áreas dinâmicas: uma vazia no fim; usada a última, nasce outra; esvaziada, some")
def dinamicas(l):
    quer_areas(l, "1:0*")
    l.abre(*"ab")
    quer_areas(l, "1:2* 2:0")
    l.cmd("workspace next")
    quer_areas(l, "1:2 2:0*")
    l.abre("c")
    quer_areas(l, "1:2 2:1* 3:0")
    l.cmd("workspace next")
    l.abre("d")
    quer_areas(l, "1:2 2:1 3:1* 4:0")
    l.cmd("workspace 1")
    verdade("antes da primeira não há nada", "error=" in l.cmd("workspace previous"))
    quer_areas(l, "1:2* 2:1 3:1 4:0")
    l.cmd("workspace 2")
    igual("foco lembrado", l.espera(l.foco, "foco"), "c")
    l.janela("close c")
    # A ativa fica, mesmo vazia; ao sair dela, some.
    quer_areas(l, "1:2 2:0* 3:1 4:0")
    l.cmd("workspace previous")
    quer_areas(l, "1:2* 2:1 3:0")
    igual("foco na 1", l.espera(l.foco, "foco"), "b")


@caso("área de trabalho: a visualização e o foco voltam como estavam")
def area_memoria(l):
    l.abre(*"abcd")
    l.cmd("scroll first")
    l.cmd("scroll right")
    l.parado()
    antes = l.foco(), l.area()["view"], l.acha("b")["box"]
    for volta in ("workspace previous", "workspace 1"):
        l.cmd("workspace next")
        l.espera(lambda: l.area()["number"] == 2, "área 2")
        l.cmd(volta)
        l.espera(lambda: l.area()["number"] == 1, "área 1")
        l.parado()
        igual("igual", (l.foco(), l.area()["view"], l.acha("b")["box"]), antes)


@caso("janela e coluna para outra área: vão com o foco, a largura e o grupo")
def entre_areas(l):
    l.abre(*"abcd")
    l.cmd("column merge left")
    l.cmd("column width 33%")
    l.parado()
    igual("grupo", l.ordem(), "a b [c d]")
    l.cmd("workspace move-column next")
    quer_areas(l, "1:2 2:2* 3:0")
    l.parado()
    igual("coluna inteira", (l.ordem(), l.larguras(), l.foco()), ("[c d]", [337], "d"))
    l.cmd("workspace move-window previous")
    quer_areas(l, "1:3* 2:1 3:0")
    l.parado()
    igual("só a janela, à direita da ativa", (l.ordem(), l.foco()), ("a b d", "d"))
    l.cmd("workspace move-window new")
    quer_areas(l, "1:2 2:1* 3:1 4:0")
    igual("área nova no meio", l.ordem(), "d")
    l.cmd("workspace move-window 9")
    quer_areas(l, "1:2 2:1 3:1* 4:0")
    l.parado()
    igual("além da última: a vazia do fim", (l.ordem(), l.foco()), ("d", "d"))


@caso("minimizar a última janela: a área não some")
def area_minimizada(l):
    l.abre("a")
    l.cmd("workspace next")
    l.abre("b")
    l.janela("minimize b")
    l.espera(lambda: l.acha("b")["minimized"], "minimizar")
    l.cmd("workspace next")
    quer_areas(l, "1:1 2:1 3:0*")
    l.cmd("workspace 1")
    quer_areas(l, "1:1* 2:1 3:0")


@caso("área com nome: fica vazia sem sumir; sem o nome, some")
def area_nome(l):
    l.abre("a")
    l.cmd("workspace next")
    l.cmd("workspace name Correio e agenda")
    quer_areas(l, "1:1 2:0* 3:0")
    l.cmd("workspace 1")
    l.parado()
    quer_areas(l, "1:1* 2:0 3:0")
    l.cmd("workspace Correio e agenda")
    igual("pelo nome", l.espera(lambda: l.area(), "área")["name"], "Correio e agenda")
    l.cmd("mode zones")
    l.parado()
    l.cmd("mode scroll")
    l.parado()
    verdade("o nome fica na volta ao modo", any(a["name"] == "Correio e agenda" and a["named"] for a in l.areas()))
    l.cmd("workspace Correio e agenda")
    l.cmd("workspace name")
    l.cmd("workspace 1")
    quer_areas(l, "1:1* 2:0")


@caso("criar acima e abaixo, reordenar")
def area_ordem(l):
    l.abre("a")
    l.cmd("workspace add above")
    quer_areas(l, "1:0* 2:1 3:0")
    l.abre("x")
    quer_areas(l, "1:1* 2:1 3:0")
    l.cmd("workspace move down")
    quer_areas(l, "1:1 2:1* 3:0")
    igual("x vai junto", l.ordem(), "x")
    l.cmd("workspace 1")
    l.espera(lambda: l.foco() == "a", "a na primeira")
    l.cmd("workspace add below")
    quer_areas(l, "1:1 2:0* 3:1 4:0")


@caso("R -> Z -> R com áreas dinâmicas: cada janela na sua, e as fixas como antes")
def area_modos(l):
    l.cmd("mode zones")
    l.espera(lambda: l.estado()["mode"] == "zones", "zonas")
    fixas = [a["name"] for a in l.areas()]
    l.cmd("mode scroll")
    quer_areas(l, "1:0*")
    l.abre(*"ab")
    l.cmd("workspace next")
    l.abre(*"cd")
    l.cmd("column merge left")
    l.parado()
    antes = l.ordem(), l.larguras(), l.foco(), [l.acha(n)["workspace"] for n in "abcd"]
    for modo in ("zones", "off", "tiling"):
        l.cmd("mode " + modo)
        l.espera(lambda: "columns" not in l.area(), "sair da faixa")
        l.parado()
        igual("áreas fixas outra vez", [a["name"] for a in l.areas()][:len(fixas)], fixas)
        igual("cada janela na sua área", [l.acha(n)["workspace"] for n in "abcd"], antes[3])
        l.cmd("mode scroll")
        l.espera(lambda: "columns" in l.area(), "voltar")
        l.parado()
        igual("de volta de " + modo,
              (l.ordem(), l.larguras(), l.foco(), [l.acha(n)["workspace"] for n in "abcd"]), antes)
        quer_areas(l, "1:2 2:2* 3:0")


@caso("desligar e ligar as áreas dinâmicas na configuração: a faixa fica", conf=FIXAS)
def area_liga(l):
    l.abre(*"abc")
    l.cmd("column merge left")
    l.parado()
    antes = l.ordem(), l.larguras(), l.foco()
    fixas = areas(l)
    l.escreve_conf(CONF)
    l.cmd("reload")
    quer_areas(l, "1:3* 2:0")
    l.parado()
    igual("ligadas", (l.ordem(), l.larguras(), l.foco()), antes)
    l.escreve_conf(FIXAS)
    l.cmd("reload")
    quer_areas(l, fixas)
    l.parado()
    igual("desligadas", (l.ordem(), l.larguras(), l.foco()), antes)


@caso("barra externa (ext-workspace-v1): vê as áreas mudarem, e troca de área")
def area_protocolo(l):
    l.abre("a")
    barra = Barra(l)
    igual("no começo", barra.le(), "1* 2")
    verdade("todas no grupo", all(a["grupo"] for a in barra.areas.values()))
    barra.ativa("2")
    igual("trocou", barra.le(), "1 2*")
    igual("no wlmaker", l.area()["number"], 2)
    l.abre("b")
    igual("uma a mais", barra.le(), "1 2* 3")
    l.cmd("workspace name Correio")
    igual("com nome", barra.le(), "1 Correio* 3")
    antes = barra.prontos
    l.cmd("workspace 1")
    igual("de volta", barra.le(), "1* Correio 3")
    verdade(f"um aviso por troca, não {barra.prontos - antes}", 0 < barra.prontos - antes <= 2)
    antes = barra.prontos
    barra.le(0.5)
    igual("parado, nenhum aviso", barra.prontos, antes)


@caso("dois monitores: áreas independentes, foco e janelas entre eles", saidas=2)
def area_monitores(l):
    l.abre(*"ab")
    quer_areas(l, "1:2* 2:0", 0)
    quer_areas(l, "1:0*", 1)
    l.cmd("monitor focus right")
    l.abre(*"xy")
    quer_areas(l, "1:2* 2:0", 1)
    l.cmd("workspace next")
    l.abre("z")
    quer_areas(l, "1:2 2:1* 3:0", 1)
    quer_areas(l, "1:2* 2:0", 0)
    l.cmd("focus left")
    igual("foco no outro monitor", l.espera(l.foco, "foco"), "b")
    l.cmd("monitor move-window right")
    quer_areas(l, "1:1* 2:0", 0)
    quer_areas(l, "1:2 2:2* 3:0", 1)
    l.parado()
    igual("b com o foco, à direita de z", (l.ordem(1), l.foco()), ("z b", "b"))
    igual("dentro do segundo monitor", l.acha("b")["box"][0] >= 1024, True)
    l.cmd("workspace to-monitor left")
    quer_areas(l, "1:1 2:2* 3:0", 0)
    quer_areas(l, "1:2* 2:0", 1)
    l.parado()
    igual("a área inteira mudou", (l.ordem(0), l.foco()), ("z b", "b"))
    l.aponta(1500, 300, "click", 1)
    l.espera(lambda: l.foco() in ("x", "y"), "clique dá o foco ao outro monitor")


@caso("áreas dinâmicas e monitor que sai e volta: as áreas voltam", saidas=2)
def area_hotplug(l):
    l.abre(*"ab")
    l.cmd("monitor focus right")
    l.abre(*"xy")
    l.cmd("workspace next")
    l.abre("z")
    l.cmd("workspace previous")
    l.cmd("monitor focus left")
    l.parado()
    antes = [l.ordem(0), l.ordem(1), areas(l, 0), areas(l, 1), l.foco()]
    igual("antes", antes, ["a b", "x y", "1:2* 2:0", "1:2* 2:1 3:0", "b"])
    for _ in range(3):
        subprocess.run(["wlr-randr", "--output", "X11-2", "--off"], env=l.env, check=True)
        l.espera(lambda: len(l.estado()["outputs"]) == 1, "sair")
        quer_areas(l, "1:2* 2:2 3:1 4:0")
        subprocess.run(["wlr-randr", "--output", "X11-2", "--on"], env=l.env, check=True)
        l.espera(lambda: len(l.estado()["outputs"]) == 2, "voltar")
        l.parado()
        igual("de volta", [l.ordem(0), l.ordem(1), areas(l, 0), areas(l, 1), l.foco()], antes)


# Gestos: o conteúdo segue os dedos; para a esquerda vem a coluna seguinte.


@caso("três dedos para o lado: a faixa segue os dedos, e para numa coluna", gestos=True)
def gesto_faixa(l):
    l.abre(*"abcdef")
    l.cmd("scroll first")
    l.parado()
    l.desliza(-300, 0, solta=False)
    l.espera(lambda: l.area()["view"] == 300, "a faixa seguir os dedos")
    tela = l.imagem()
    igual("b a 212 px da borda", (tela(205, 400), tela(219, 400)), (cor("a"), cor("b")))
    igual("o foco espera", l.foco(), "a")
    l.gesto("end 0 200")
    l.espera(lambda: l.area()["view"] == 512, "parar em b")
    l.parado()
    igual("foco", l.foco(), "b")
    l.desliza(100, 0)
    igual("perto demais: volta", (l.area()["view"], l.foco()), (512, "b"))
    l.desliza(9000, 0)
    igual("não passa do começo", (l.area()["view"], l.foco()), (0, "b"))
    l.desliza(-9000, 0)
    igual("nem do fim", (l.area()["view"], l.foco()), (2048, "e"))


@caso("três dedos, com inércia: um empurrão leva mais longe", gestos=True)
def gesto_inercia(l):
    l.abre(*"abcdefgh")
    l.cmd("scroll first")
    l.parado()
    l.desliza(-400, 0, ms=8, repouso=8)
    longe = l.area()["view"]
    verdade(f"foi além dos dedos ({longe})", longe >= 1024)
    l.escreve_conf(CONF + "[ScrollGestures]\nInertia=false\n")
    l.cmd("reload")
    l.cmd("scroll first")
    l.parado()
    l.desliza(-400, 0, ms=8, repouso=8)
    igual("sem inércia", l.area()["view"], 512)


@caso("gesto no meio da animação: parte de onde a faixa está", gestos=True,
      conf=CONF + "[ScrollAnimations]\nProfile=fluid\n")
def gesto_interrompe(l):
    l.abre(*"abcdef")
    l.parado()
    l.cmd("scroll first")
    time.sleep(0.05)
    l.gesto("begin 3", "update 16 0 10", "update 1 0 10")
    l.espera(lambda: 0 < l.area()["view"] < 2048, "a faixa no meio do caminho", 2)
    meio = l.area()["view"]
    time.sleep(0.3)
    igual("parada sob os dedos", l.area()["view"], meio)
    l.gesto("end 1 200")
    l.parado()
    igual("numa coluna", l.area()["view"] % 512, 0)
    l.desliza(-100, 0, solta=False)
    l.desliza(-100, 0)
    igual("um gesto sem fim não prende a faixa", l.area()["view"] % 512, 0)


@caso("três dedos para cima e para baixo: troca de área", gestos=True)
def gesto_areas(l):
    l.abre(*"ab")
    l.cmd("workspace next")
    l.abre("c")
    l.cmd("workspace next")
    quer_areas(l, "1:2 2:1 3:0*")
    l.parado()
    l.desliza(0, 240)
    quer_areas(l, "1:2 2:1* 3:0")
    igual("foco", l.espera(l.foco, "foco"), "c")
    l.desliza(0, 100)
    quer_areas(l, "1:2 2:1* 3:0")
    l.desliza(0, 60, ms=5, repouso=5)
    quer_areas(l, "1:2* 2:1 3:0")
    l.desliza(0, -600)
    quer_areas(l, "1:2 2:1 3:0*")
    l.desliza(0, 150, solta=False)
    time.sleep(0.2)
    tela = l.imagem()
    igual("a área de cima entra pela metade", tela(200, 300), cor("c"))
    l.gesto("end 0 200")
    l.parado()


@caso("três dedos com áreas fixas: troca de área ao soltar", gestos=True, conf=FIXAS)
def gesto_fixas(l):
    l.parado()
    l.desliza(0, -240)
    igual("área 2", l.area()["number"], 2)
    l.desliza(0, 240)
    igual("área 1", l.area()["number"], 1)


@caso("gestos: sentido, sensibilidade, dedos, desligados e outro modo", gestos=True,
      conf=CONF + "[ScrollGestures]\nNatural=false\nSensitivity=2\nFingers=4\nOverviewFingers=5\n")
def gesto_config(l):
    l.abre(*"abcdef")
    l.cmd("scroll first")
    l.parado()
    l.desliza(512, 0)
    igual("três dedos são do programa", l.area()["view"], 0)
    l.desliza(256, 0, dedos=4)
    igual("quatro, ao contrário e em dobro", l.area()["view"], 512)
    l.escreve_conf(CONF + "[ScrollGestures]\nEnabled=false\n")
    l.cmd("reload")
    l.desliza(-512, 0)
    igual("desligados", l.area()["view"], 512)
    l.escreve_conf(CONF)
    l.cmd("mode zones")
    l.parado()
    antes = l.cmd("status --json")
    l.desliza(-512, 0)
    igual("fora da Rolagem", l.cmd("status --json"), antes)


@caso("gestos que não são da Rolagem chegam ao programa", gestos=True)
def gesto_programa(l):
    l.abre("a")
    l.aponta(200, 300)
    for dedos, titulo in ((5, "a:5"), (3, "a")):
        l.desliza(-100, 0, dedos=dedos, solta=False)
        time.sleep(0.3)
        igual(f"{dedos} dedos", l.area()["columns"][0]["windows"][0]["title"], titulo)
        l.gesto("end 0 200")
        l.espera(lambda: l.acha("a"), "o fim do gesto")


@caso("Ctrl+Alt e botão do meio: arrasta a faixa e as áreas")
def arrasta_faixa(l):
    l.abre(*"abcdef")
    l.cmd("scroll first")
    l.parado()
    l.xdotool("mousemove", 900, 300, "keydown", "ctrl", "keydown", "alt", "mousedown", 2,
              "mousemove", 884, 300, "sleep", "0.05", "mousemove", 584, 300)
    l.espera(lambda: l.area()["view"] == 300, "a faixa seguir o ponteiro")
    l.xdotool("sleep", "0.3", "mouseup", 2, "keyup", "alt", "keyup", "ctrl")
    l.parado()
    igual("parou em b", (l.area()["view"], l.foco()), (512, "b"))
    l.xdotool("mousemove", 500, 600, "keydown", "ctrl", "keydown", "alt", "mousedown", 2,
              "mousemove", 500, 584, "sleep", "0.05", "mousemove", 500, 84, "sleep", "0.3", "mouseup", 2,
              "keyup", "alt", "keyup", "ctrl")
    quer_areas(l, "1:6 2:0*")


# Visão geral: na área útil de 1024x704, pela metade, a área atual fica em
# (256, 176) com 512x352; as vizinhas, 24 px acima e abaixo.


def na_visao(caixa, linha=0):
    """Um ponto de uma janela da área atual (ou da linha acima, -1, ou abaixo, 1), na visão geral.

    Perto da base da janela, para que a linha de cima, cortada pela tela, também o mostre."""
    x, y, w, h = caixa
    return 256 + (x + w // 2) // 2, 176 + 376 * linha + (y + h * 7 // 8) // 2


def abre_visao(l):
    l.parado()
    igual("resposta", l.cmd("overview on"), "ok")
    l.espera(lambda: l.estado()["overview"], "abrir")
    l.parado()


@caso("visão geral: as áreas uma sobre a outra, as janelas pela metade, o conteúdo ao vivo")
def visao_geral(l):
    l.abre("x")
    l.cmd("workspace next")
    l.abre(*"abc")
    quer_areas(l, "1:1 2:3* 3:0")
    abre_visao(l)
    tela = l.imagem()
    igual("a, b e c", (tela(128, 350), tela(384, 350), tela(640, 350)), (cor("a"), cor("b"), cor("c")))
    igual("x na área de cima", tela(*na_visao(l.acha("x")["box"], -1)), cor("x"))
    fundo = tela(900, 350)
    verdade(f"fundo ao redor ({fundo})", fundo not in (cor("a"), cor("b"), cor("c")))
    igual("o mesmo fundo embaixo", tela(100, 600), fundo)
    verdade("a área vazia embaixo", tela(512, 600) != fundo)
    verdade("a borda da área atual", tela(600, 174) != fundo)
    l.janela("paint b z")
    l.espera(lambda: l.imagem()(384, 350) == cor("z"), "b repintada")
    l.xdotool("key", "Escape")
    l.espera(lambda: not l.estado()["overview"], "fechar")
    l.parado()
    tela = l.imagem()
    igual("de volta", (tela(200, 300), tela(700, 300)), (cor("z"), cor("c")))
    igual("o comando com a Rolagem desligada", (l.cmd("mode zones"), "error" in l.cmd("overview on")),
          ("mode=zones", True))


@caso("visão geral: clique numa janela leva a ela; teclas andam pelas colunas e áreas")
def visao_escolhe(l):
    l.abre("x")
    l.cmd("workspace next")
    l.abre(*"abc")
    abre_visao(l)
    l.xdotool("mousemove", *na_visao(l.acha("x")["box"], -1), "click", 1)
    l.espera(lambda: not l.estado()["overview"], "fechar")
    quer_areas(l, "1:1* 2:3 3:0")
    igual("foco", l.foco(), "x")
    abre_visao(l)
    l.xdotool("key", "Down", "key", "Left", "key", "Left")
    l.espera(lambda: l.foco() == "a", "foco em a")
    quer_areas(l, "1:1 2:3* 3:0")
    igual("ainda aberta", l.estado()["overview"], True)
    l.xdotool("key", "Return")
    l.espera(lambda: not l.estado()["overview"], "fechar")
    l.parado()
    igual("a à vista", l.acha("a")["visible"], True)


@caso("visão geral: arrastar janelas e colunas entre áreas, e para uma área nova")
def visao_arrasta(l):
    l.abre("x")
    l.cmd("workspace next")
    l.abre(*"abc")
    abre_visao(l)
    l.arrasta(na_visao(l.acha("c")["box"]), (700, 100))
    igual("c na área 1", l.acha("c")["workspace"], 1)
    quer_areas(l, "1:2 2:2* 3:0")
    igual("a visão segue aberta", l.estado()["overview"], True)
    l.parado()
    l.arrasta(na_visao(l.acha("b")["box"]), (512, 540))
    quer_areas(l, "1:2 2:1* 3:1 4:0")
    igual("b na área nova", l.acha("b")["workspace"], 3)
    l.cmd("workspace 1")
    l.cmd("column merge")
    l.cmd("workspace 2")
    abre_visao(l)
    de = na_visao(l.acha("x")["box"], -1)
    l.xdotool("mousemove", *de, "keydown", "shift", "mousedown", 1, "mousemove", de[0] + 20, de[1] + 20,
              "sleep", "0.1", "keyup", "shift", "mousemove", 900, 350, "sleep", "0.1", "mouseup", 1)
    l.parado()
    quer_areas(l, "1:3* 2:1 3:0")
    igual("a coluna inteira veio", {l.acha(n)["workspace"] for n in "acx"}, {1})


@caso("quatro dedos: a visão geral segue os dedos, abre e fecha", gestos=True)
def visao_gesto(l):
    l.abre(*"abc")
    l.parado()
    l.desliza(0, -100, dedos=4, solta=False)
    l.espera(lambda: l.estado()["overview"], "abrir")
    time.sleep(0.3)
    tela = l.imagem()
    verdade("pela metade do caminho", tela(1000, 350) != cor("c") and tela(700, 350) == cor("c"))
    l.gesto("end 0 200")
    l.espera(lambda: not l.estado()["overview"], "voltar, perto demais")
    l.desliza(0, -250, dedos=4)
    igual("aberta", l.estado()["overview"], True)
    igual("c pela metade", l.imagem()(640, 350), cor("c"))
    l.desliza(0, 250, dedos=4)
    l.espera(lambda: not l.estado()["overview"], "fechar")
    l.desliza(-512, 0, dedos=4)
    igual("de lado, nada", l.estado()["overview"], False)


@caso("visão geral: o canto superior esquerdo abre e fecha; parada não gasta",
      conf=CONF + "[ScrollOverview]\nHotCorner=true\n")
def visao_canto(l):
    l.abre(*"ab")
    l.parado()
    l.xdotool("mousemove", 0, 0)
    l.espera(lambda: l.estado()["overview"], "abrir")
    l.parado()
    with open(f"/proc/{l.wlmaker.pid}/stat") as f:
        antes = sum(int(v) for v in f.read().split()[13:15])
    time.sleep(3)
    with open(f"/proc/{l.wlmaker.pid}/stat") as f:
        depois = sum(int(v) for v in f.read().split()[13:15])
    verdade(f"parada: {depois - antes} tiques de CPU em 3 s", depois - antes <= 1)
    l.xdotool("mousemove", 300, 300, "mousemove", 0, 0)
    l.espera(lambda: not l.estado()["overview"], "fechar")


@caso("visão geral fecha com um monitor que sai e com outro modo", saidas=2)
def visao_fecha(l):
    l.abre(*"ab")
    abre_visao(l)
    subprocess.run(["wlr-randr", "--output", "X11-2", "--off"], env=l.env, check=True)
    l.espera(lambda: len(l.estado()["outputs"]) == 1, "sair")
    igual("fechou", l.estado()["overview"], False)
    abre_visao(l)
    l.cmd("mode zones")
    l.espera(lambda: not l.estado()["overview"], "fechar ao sair da Rolagem")
    l.parado()
    tela = l.imagem("X11-1")
    igual("b de volta, flutuante", tela(512, 350), cor("b"))


class Eventos:
    """Uma assinatura de `events`: as linhas que chegam, como conjuntos."""

    def __init__(self, l):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(l.sock)
        self.s.sendall(b"events\n")
        self.resto = b""

    def ouve(self, tempo=0.6):
        """Os eventos que chegam até o socket ficar quieto por TEMPO, na ordem."""
        vistos = []
        self.s.settimeout(tempo)
        while True:
            try:
                parte = self.s.recv(4096)
            except TimeoutError:
                return vistos
            if not parte:
                vistos.append("fechou")
                return vistos
            self.resto += parte
            *linhas, self.resto = self.resto.split(b"\n")
            vistos += [json.loads(x)["event"] if x.startswith(b"{") else x.decode() for x in linhas]


@caso("atalhos do niri: ligados e desligados pela configuração, sem tomar os do wlmaker")
def atalhos(l):
    # O teclado do Xvfb é us; o wlmaker leria o da máquina (/etc/default/keyboard).
    with open(l.tmp + "/home/.config/wlmaker/Config.plist", "w") as f:
        f.write("""{ KeyBindings = { "Logo+Right" = (Zones, "focus left"); };
  Keyboard = { XkbRMLVO = { Rules = evdev; Model = pc105; Layout = us; Variant = ""; Options = ""; };
    Repeat = { Delay = 300; Rate = 25; }; }; }""")
    l.wlmaker.send_signal(signal.SIGHUP)
    l.abre(*"abc")
    quer_areas(l, "1:3* 2:0")

    def tecla(combo):
        l.xdotool("key", combo)
        l.parado()

    def roda(botao, *mods):
        l.xdotool(*[p for m in mods for p in ("keydown", m)], "click", botao, *[p for m in mods for p in ("keyup", m)])
        l.parado()

    tecla("super+Left")
    igual("desligados", l.foco(), "c")
    l.escreve_conf(CONF + "[ScrollKeys]\nProfile=niri\n")
    l.cmd("reload")
    tecla("super+Left")
    igual("coluna ao lado", l.foco(), "b")
    tecla("super+End")
    tecla("super+bracketleft")
    igual("agrupa à esquerda", l.ordem(), "a [b c]")
    tecla("super+bracketleft")
    igual("e sai para a esquerda", l.ordem(), "a c b")
    tecla("super+minus")
    igual("largura", l.larguras()[1], 410)
    roda(4, "super", "shift")
    igual("roda", l.foco(), "a")
    roda(5, "super")
    quer_areas(l, "1:3 2:0*")
    tecla("super+i")
    quer_areas(l, "1:3* 2:0")
    tecla("alt+s")
    quer_areas(l, "1:3* 2:0")
    l.escreve_conf(CONF + "[ScrollKeys]\nProfile=niri-ws\n")
    l.cmd("reload")
    tecla("alt+s")
    quer_areas(l, "1:3 2:0*")
    tecla("alt+w")
    quer_areas(l, "1:3* 2:0")
    l.wlmaker.send_signal(signal.SIGHUP)
    l.parado()
    tecla("super+End")
    igual("seguem depois do SIGHUP", l.foco(), "b")
    tecla("super+Right")
    igual("a tecla do Config.plist vale mais", l.foco(), "c")
    l.escreve_conf(CONF)
    l.cmd("reload")
    tecla("super+Left")
    igual("desligados de novo", l.foco(), "c")


@caso("eventos: cada mudança uma vez, só o que mudou; parado, nada")
def eventos(l):
    quer_areas(l, "1:0*")
    e = Eventos(l)
    igual("sem nada", e.ouve(), [])
    l.abre("a")
    verdade("janela nova", {"layout", "focus"} <= set(e.ouve()))
    l.abre("b")
    igual("outra coluna e o foco", set(e.ouve()) - {"workspace"}, {"layout", "focus"})
    l.cmd("column width 33%")
    igual("largura", e.ouve(), ["layout"])
    l.cmd("workspace next")
    verdade("outra área", "workspace" in e.ouve())
    l.cmd("workspace previous")
    e.ouve()
    l.cmd("mode zones")
    verdade("modo", "mode" in e.ouve())
    l.parado()
    e.ouve()
    igual("parado", e.ouve(1.5), [])
    outras = [Eventos(l) for _ in range(3)]
    quinta = Eventos(l)
    l.cmd("mode scroll")
    igual("todas ouvem", ["mode" in x.ouve() for x in outras + [e]], [True] * 4)
    igual("a quinta, recusada", quinta.ouve(), ["error=assinantes demais", "fechou"])
    igual("comandos seguem", l.cmd("ping"), "pong")
    for x in outras + [e]:
        x.s.close()
    l.cmd("ping")
    igual("quem sai libera a vaga", Eventos(l).ouve(0.3), [])


def rss_kib(pid):
    """Rss do processo, em KiB."""
    with open(f"/proc/{pid}/status") as f:
        return next(int(linha.split()[1]) for linha in f if linha.startswith("VmRSS:"))


class Conhecida(Exception):
    """Falha de uma biblioteca de fora, já entendida: TODO no TAP."""


def versao_cairo(pid):
    """Versão do libcairo que o processo PID carregou."""
    import ctypes
    with open(f"/proc/{pid}/maps") as f:
        caminho = next(c for linha in f for c in linha.split()[5:6] if "/libcairo.so" in c)
    versao = ctypes.CDLL(caminho).cairo_version_string
    versao.restype = ctypes.c_char_p
    return versao().decode()


@caso("sessão longa: abrir, agrupar, rolar, trocar de área e fechar não fazem a memória crescer", memoria=True)
def sessao_longa(l):
    def rodada():
        for n in "abcdef":
            l.janela("open " + n)
        l.espera(lambda: sum(len(c["windows"]) for c in l.area().get("columns", [])) == 6, "seis janelas")
        for op in ("scroll first", "column merge", "column tabbed toggle", "scroll last", "column width 75%",
                   "workspace next", "workspace previous", "overview on", "overview off"):
            if (resposta := l.cmd(op)).startswith("error="):
                raise Falha(f"{op}: {resposta}")
        for n in "abcdef":
            l.janela("close " + n)
        l.espera(lambda: not l.area().get("columns"), "nenhuma janela")

    # O aquecimento enche os caches e as arenas do malloc.
    for _ in range(5):
        rodada()
    l.parado()
    antes = rss_kib(l.wlmaker.pid)
    for _ in range(20):
        rodada()
    l.parado()
    cresceu = rss_kib(l.wlmaker.pid) - antes
    # 120 janelas: mais que isso seriam mais de 4 KiB perdidos por janela.
    if 512 <= cresceu <= 4096 and versao_cairo(l.wlmaker.pid) == "1.18.6":
        # O cairo 1.18.6 erra a busca das fontes toy no cache (commit
        # 46d1e26c) e recria uma fonte por texto desenhado até encher as 256:
        # uns 3,5 MiB. Acima de 4 MiB é outro vazamento.
        raise Conhecida(f"Rss cresceu {cresceu} KiB: o cairo 1.18.6 recria as fontes toy")
    verdade(f"Rss cresceu {cresceu} KiB", cresceu < 512)


def falta():
    if not WLMAKER:
        return "sem wlmaker"
    with open(WLMAKER, "rb") as f:
        binario = f.read()
    if b"wmake-zones/wmake-zones.conf" not in binario:
        return "wlmaker sem as zonas"
    if b',"outputs":[' not in binario:
        return "wlmaker sem a faixa contínua"
    if not os.path.exists(SISTEMA):
        return "sem " + SISTEMA
    for p in ("Xvfb", "xdotool", "grim", "wlr-randr"):
        if not shutil.which(p):
            return "sem " + p
    try:
        import gi
        gi.require_version("Gtk", "3.0")
    except (ImportError, ValueError):
        return "sem python3-gobject e GTK 3"
    return None


def main():
    if desconhecidos := set(sys.argv[1:]) - {c[0] for c in CASOS}:
        print("wayland-strip.py: caso desconhecido: " + " ".join(sorted(desconhecidos)), file=sys.stderr)
        return 2
    if f := falta():
        print("1..0 # SKIP " + f)
        return 0
    sem_gestos = subprocess.run(["sh", "-c", "command -v cc && pkg-config --exists wlroots-0.20 wayland-server"],
                                check=False, stdout=subprocess.DEVNULL).returncode
    with open(WLMAKER, "rb") as f:
        asan = b"__asan_init" in f.read()
    casos = [c for c in CASOS if not sys.argv[1:] or c[0] in sys.argv[1:]]
    print("TAP version 13\n1..%d" % len(casos), flush=True)
    falhas = 0
    for n, (nome, titulo, args, f) in enumerate(casos, 1):
        if args.get("gestos") and sem_gestos:
            print(f"ok {n} - {nome} # SKIP sem cc ou os cabeçalhos do wlroots", flush=True)
            continue
        if args.pop("cliente", False) and not CLIENTE:
            print(f"ok {n} - {nome} # SKIP sem o cliente wmake-zones", flush=True)
            continue
        if args.pop("memoria", False) and asan:
            print(f"ok {n} - {nome} # SKIP wlmaker com ASan: a quarentena dele infla o Rss", flush=True)
            continue
        todo = None
        erro = None
        lab = None
        try:
            lab = Lab(**args)
            f(lab)
        except Conhecida as e:
            todo = erro = str(e)
        except (Falha, OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as e:
            erro = f"{type(e).__name__}: {e}"
        finally:
            if lab:
                try:
                    lab.fim()
                except Falha as e:
                    erro = f"{erro or ''}\n{e}"
                    todo = None
        falhas += erro is not None and not todo
        print(f"{'not ok' if erro else 'ok'} {n} - {nome}: {titulo}" + (f" # TODO {todo}" if todo else ""), flush=True)
        for linha in (erro or "").splitlines():
            print("#   " + linha, flush=True)
    return int(falhas > 0)


if __name__ == "__main__":
    sys.exit(main())
