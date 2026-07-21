#!/usr/bin/env python3
"""Smoke non-régression de la TUI (rendu curses) via un pty émulé : lance `alblator ui`,
laisse dessiner, envoie 'q', et vérifie qu'il n'y a pas de crash de layout.

    python3 scripts/smoke_tui.py
"""
import fcntl
import os
import pty
import select
import signal
import struct
import sys
import termios
import time


def main():
    if not hasattr(os, "fork"):
        print("pty indisponible — skip"); return
    pid, fd = pty.fork()
    if pid == 0:
        os.environ["TERM"] = "xterm"
        os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        os.execvp("python3", ["python3", "-m", "ablator.cli", "ui"])
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 130, 0, 0))
    out = b""

    def drain(seconds):
        # Draine le pty en CONTINU pendant `seconds` : ne rate pas le rendu de
        # l'écran principal (splash + footer) qui, sinon, peut être écrasé/vidé
        # par le endwin() du 'q' avant qu'on ait lu — source de flakiness.
        nonlocal out
        end = time.time() + seconds
        while time.time() < end:
            r, _, _ = select.select([fd], [], [], 0.2)
            if not r:
                continue
            try:
                d = os.read(fd, 65536)
            except OSError:
                break
            if not d:
                break
            out += d

    drain(2.0)
    os.write(fd, b"\r")      # passer l'écran de lancement (splash) -> écran principal
    drain(1.5)
    os.write(fd, b"q")       # quitter
    drain(1.0)
    try:
        os.kill(pid, signal.SIGTERM)
    except Exception:
        pass
    os.waitpid(pid, 0)
    txt = out.decode("utf-8", "ignore")
    assert "ALBLATOR" in txt, "en-tête non rendu"
    assert "quit" in txt, "footer non rendu"          # footer TUI (anglais) : « [Q] quit »
    assert "Traceback" not in txt, "crash de rendu"
    print("✅ SMOKE TUI OK — rendu + footer sans crash")


if __name__ == "__main__":
    main()
