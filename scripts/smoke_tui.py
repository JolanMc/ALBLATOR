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
    time.sleep(2)
    os.write(fd, b"\r")      # passer l'écran de lancement (splash) -> écran principal
    time.sleep(1.5)
    os.write(fd, b"q")
    time.sleep(0.5)
    out = b""
    while True:
        r, _, _ = select.select([fd], [], [], 1.5)
        if not r:
            break
        try:
            d = os.read(fd, 65536)
        except OSError:
            break
        if not d:
            break
        out += d
    try:
        os.kill(pid, signal.SIGTERM)
    except Exception:
        pass
    os.waitpid(pid, 0)
    txt = out.decode("utf-8", "ignore")
    assert "ALBLATOR" in txt, "en-tête non rendu"
    assert "quitter" in txt, "footer non rendu"
    assert "Traceback" not in txt, "crash de rendu"
    print("✅ SMOKE TUI OK — rendu + footer sans crash")


if __name__ == "__main__":
    main()
