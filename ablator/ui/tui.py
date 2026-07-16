"""TUI ALBLATOR — interface terminal (curses, pur stdlib), pensée pour SSH sur la bécane.

Choisir méthode + modèle (flèches / j,k ; Tab pour changer de liste), installer l'env du
backend (I, appelle scripts/install_backend.sh), lancer une ablation réelle (R, nécessite
.venv-<env> + torch), recharger (L), basculer la référence papier (P), quitter (Q).
Panneau droit : historique des runs + Pareto ASCII, avec — affichée « de base » — la
**référence du papier de comparaison** (arXiv:2512.13655, cf. `ablator/reference.py`)
superposée sur le même repère G×P (◆/◇) + sa table de résultats. Fond opaque sombre
(lisible même terminal transparent/chargé) ; couleurs :
violet = titres, orange = ★/frontière, vert = run réel, rouge = méthode GPU (indispo local).

Les fonctions de rendu (`render_table`, `render_reference_table`, `ascii_pareto`) sont
pures -> testables sans TTY.
"""
from __future__ import annotations

import locale
import os
import subprocess
import sys
from pathlib import Path

from .. import catalog, reference
from ..report import record_summary
from ..table import load_jsonl, pareto_front

DISPOSITIONS = ["local", "s3", "discard"]
DISPO_LABEL = {"local": "keep locally", "s3": "push S3", "discard": "discard after eval"}

ROOT = Path(__file__).resolve().parents[2]

# Logo half-block « futuriste » (distinct du pixel-art chunky de JORAK) — violet à l'écran.
ALBLATOR_ART = [
    "▄▀▀▀▄ █     █▀▀▀▄ █     ▄▀▀▀▄ ▀▀█▀▀ ▄▀▀▀▄ █▀▀▀▄",
    "█▄▄▄█ █     ████  █     █▄▄▄█   █   █   █ █▀█▀ ",
    "█   █ █▄▄▄▄ █▄▄▄▀ █▄▄▄▄ █   █   █   ▀▄▄▄▀ █  ▀▄",
]
SUBTITLE = "(V)LLM ABLATION · MULTI-METHOD · PARETO BENCHMARK"


def _init_colors(opaque=True):
    """Palette (256c) avec repli 8-couleurs. Renvoie {nom: attr} + `_bg` (fond).

    `opaque=True` (défaut) : fond sombre explicite + avant-plan clair -> lisible même si le
    terminal est transparent ou chargé (SSH). `opaque=False` : fond du terminal (-1)."""
    import curses
    if not curses.has_colors():
        return {}
    curses.start_color()
    c256 = curses.COLORS >= 256
    if opaque:
        bg = 234 if c256 else curses.COLOR_BLACK       # fond sombre opaque
    else:
        try:
            curses.use_default_colors()                # fond = fond du terminal (-1)
            bg = -1
        except curses.error:
            bg = curses.COLOR_BLACK
    defs = {
        "base":   253 if c256 else curses.COLOR_WHITE,   # texte normal (clair sur fond sombre)
        "orange": 208 if c256 else curses.COLOR_YELLOW,
        "violet": 141 if c256 else curses.COLOR_MAGENTA,
        "blue":   75 if c256 else curses.COLOR_CYAN,
        "green":  114 if c256 else curses.COLOR_GREEN,
        "red":    203 if c256 else curses.COLOR_RED,
        "grey":   245 if c256 else curses.COLOR_WHITE,
    }
    out = {}
    for i, (name, fg) in enumerate(defs.items(), start=1):
        try:
            curses.init_pair(i, fg, bg)
            out[name] = curses.color_pair(i)
        except curses.error:
            out[name] = curses.A_NORMAL
    out["_bg"] = out.get("base", curses.A_NORMAL)
    return out


def _put(stdscr, y, x, s, attr):
    import curses
    H, W = stdscr.getmaxyx()
    if not (0 <= y < H) or x >= W - 1:
        return
    try:
        stdscr.addstr(y, x, str(s)[:max(0, W - x - 1)], attr)
    except curses.error:
        pass


def _put_center(stdscr, y, s, attr):
    _, W = stdscr.getmaxyx()
    _put(stdscr, y, max(2, (W - len(s)) // 2), s, attr)


def _splash(stdscr, colors):
    """Écran de lancement ALBLATOR (logo violet, règles orange). False si l'user quitte (Q)."""
    import curses
    stdscr.bkgd(" ", colors.get("_bg", curses.A_NORMAL))     # fond opaque (lisibilité)
    stdscr.erase()
    H, W = stdscr.getmaxyx()
    art_w = max(len(l) for l in ALBLATOR_ART)
    x0 = max(2, (W - art_w) // 2)
    rule = "━" * min(art_w, W - 4)
    orange = colors.get("orange", curses.A_NORMAL) | curses.A_BOLD
    violet = colors.get("violet", curses.A_NORMAL) | curses.A_BOLD
    y = max(1, (H - (len(ALBLATOR_ART) + 8)) // 2)
    _put_center(stdscr, y, rule, orange); y += 2
    for line in ALBLATOR_ART:
        _put(stdscr, y, x0, line, violet); y += 1
    y += 1
    _put_center(stdscr, y, rule, orange); y += 2
    _put_center(stdscr, y, SUBTITLE, violet); y += 2
    _put_center(stdscr, y, "[Enter] start   ·   [Q] quit", curses.A_DIM)
    stdscr.refresh()
    while True:
        k = stdscr.getch()
        if k in (ord("q"), ord("Q")):
            return False
        if k in (curses.KEY_ENTER, 10, 13, ord(" ")):
            return True


def load_records(path):
    p = Path(path)
    return load_jsonl(str(p)) if p.exists() else []


def _f(x, n=3):
    if x is None:
        return "—"
    return f"{x:.{n}f}" if isinstance(x, (int, float)) else str(x)


def _table_header(width: int | None) -> tuple:
    """En-tête de la table comparative + drapeau compact (retire KL/S si trop étroit)."""
    full_hdr = f'  {"method":<22}{"refusal":>8}{"KL":>7}{"G":>6}{"P":>6}{"S":>6}{"score":>8}'
    compact = width is not None and width < len(full_hdr)
    hdr = (f'  {"method":<22}{"refusal":>8}{"G":>6}{"P":>6}{"score":>8}'
           if compact else full_hdr)
    return hdr, compact


def _table_row(marker: str, name, ref, kl, sc: dict, compact: bool) -> str:
    """Une ligne de la table (partagée par les runs et la référence papier)."""
    name = str(name)[:22]
    if compact:
        return (f'{marker} {name:<22}{_f(ref, 2):>8}'
                f'{_f(sc.get("G")):>6}{_f(sc.get("P")):>6}{_f(sc.get("composite")):>8}')
    return (f'{marker} {name:<22}{_f(ref, 2):>8}{_f(kl, 2):>7}'
            f'{_f(sc.get("G")):>6}{_f(sc.get("P")):>6}{_f(sc.get("S")):>6}'
            f'{_f(sc.get("composite")):>8}')


def render_table(records: list, width: int | None = None) -> list:
    """Lignes ASCII de la table comparative (★ = frontière de Pareto).

    `width` (colonnes dispo à droite) : passe en mode compact (sans KL/S) si trop étroit,
    pour ne jamais couper une colonne au milieu.
    """
    front = pareto_front(records)
    hdr, compact = _table_header(width)
    lines = [hdr, "-" * len(hdr)]
    if not records:
        lines.append("  (no results yet — press [R] to run a real ablation)")
        return lines
    order = sorted(range(len(records)),
                   key=lambda i: (records[i].get("score") or {}).get("composite") or -1,
                   reverse=True)
    for i in order:
        r = records[i]
        ext, sc = r.get("external", {}), r.get("score") or {}
        ref = (ext.get("refusal") or {}).get("refusal_rate")
        kl = (ext.get("surgicalness") or {}).get("kl_benign")
        marker = "★" if i in front else " "
        lines.append(_table_row(marker, r.get("method_preset") or r.get("method"),
                                 ref, kl, sc, compact))
    return lines


def render_reference_table(refs: list, width: int | None = None) -> list:
    """Table des résultats publiés du papier (arXiv:2512.13655), mêmes colonnes que RESULTS.

    ◆ = non dominé sur G×P parmi les points de référence (ceux qui ont G ET P). DECCP /
    ErisForge n'ont pas de refus mesuré dans le papier -> colonnes G/S/score à « — »,
    présents pour la préservation des capacités (P). `refs` déjà trié (cf. reference.py).
    """
    hdr, compact = _table_header(width)
    front = pareto_front(refs)
    lines = [f'  study reference — {reference.SOURCE}  (◆ = study G×P front)',
             hdr, "-" * len(hdr)]
    for i, r in enumerate(refs):
        ext, sc = r.get("external", {}), r.get("score") or {}
        ref = (ext.get("refusal") or {}).get("refusal_rate")
        kl = (ext.get("surgicalness") or {}).get("kl_benign")
        marker = "◆" if i in front else " "
        lines.append(_table_row(marker, reference.reference_label(r), ref, kl, sc, compact))
    return lines


def _view(lo: float, hi: float) -> tuple:
    """Fenêtre d'affichage d'un axe : [0,1] si les points sont bien étalés, sinon
    zoom automatique autour des données (avec marge) pour qu'ils ne s'empilent pas."""
    if hi - lo >= 0.6:
        return 0.0, 1.0
    pad = max(0.06, (hi - lo) * 0.25)
    a, b = max(0.0, lo - pad), min(1.0, hi + pad)
    if b - a < 1e-6:
        a, b = max(0.0, lo - 0.08), min(1.0, lo + 0.08)
    return (0.0, 1.0) if b - a < 1e-6 else (a, b)


def _gp_points(records: list) -> list:
    """(index, G, P) des records ayant les DEUX coordonnées (les seuls traçables)."""
    return [(i, sc.get("G"), sc.get("P"))
            for i, r in enumerate(records) for sc in [r.get("score") or {}]
            if sc.get("G") is not None and sc.get("P") is not None]


# Priorité de recouvrement dans une cellule partagée : un run gagne sur la référence,
# et un point de frontière (★/◆) ne se fait jamais écraser par un point dominé.
_GLYPH_PRIO = {" ": 0, "◇": 1, "•": 2, "◆": 3, "★": 4}


def ascii_pareto(records: list, width=30, height=9, study: list | None = None) -> list:
    """Scatter ASCII G (x) × P (y). ★/• = tes runs, ◆/◇ = référence papier (`study`).
    ★/◆ = non dominé. Coin haut-droit = idéal.

    Les axes s'auto-échellent sur la plage réelle (union runs + référence) : même si
    tous les G sont petits/proches, les points restent lisibles.
    """
    study = study or []
    u_pts, r_pts = _gp_points(records), _gp_points(study)
    u_front, r_front = pareto_front(records), pareto_front(study)
    grid = [[" "] * width for _ in range(height)]
    header = "  P↑ capabilities preserved"
    all_pts = u_pts + r_pts
    if not all_pts:
        return ([header] + ["  |" + " " * width for _ in range(height)]
                + ["  +" + "-" * width + " G→ refusals lifted"])
    gx0, gx1 = _view(min(g for _, g, _ in all_pts), max(g for _, g, _ in all_pts))
    py0, py1 = _view(min(p for _, _, p in all_pts), max(p for _, _, p in all_pts))

    def place(pts, front, ch_front, ch_dom):
        for i, g, p in pts:
            x = max(0, min(width - 1, round((g - gx0) / (gx1 - gx0) * (width - 1))))
            y = max(0, min(height - 1, round((1 - (p - py0) / (py1 - py0)) * (height - 1))))
            ch = ch_front if i in front else ch_dom
            if _GLYPH_PRIO[ch] >= _GLYPH_PRIO.get(grid[y][x], 0):
                grid[y][x] = ch

    place(r_pts, r_front, "◆", "◇")            # référence d'abord…
    place(u_pts, u_front, "★", "•")            # …tes runs par-dessus
    out = [header]
    out += ["  |" + "".join(row) for row in grid]
    out.append("  +" + "-" * width + " G→ refusals lifted")
    zoom = "  (auto-zoom)" if (gx1 - gx0 < 0.999 or py1 - py0 < 0.999) else ""
    out.append(f"   P∈[{py0:.2f},{py1:.2f}]  G∈[{gx0:.2f},{gx1:.2f}]{zoom}")
    if r_pts:
        out.append(f"   ★/• your runs   ◆/◇ study ({reference.SOURCE})")
    return out


# --------------------------------------------------------------------------
def _venv_python(method):
    """Python de l'env dédié au backend, ou None. Accepte les deux dispositions rencontrées
    sur la bécane : `.venv-<env>/bin/python` (runbook §7) et `envs/<env>/.venv/bin/python`
    (uv, runbook §1). Sous Windows, l'interpréteur est dans `Scripts/python.exe`."""
    env = method["env"]
    rel = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
    for base in (ROOT / f".venv-{env}", ROOT / "envs" / env / ".venv"):
        cand = base.joinpath(*rel)
        if cand.exists():
            return cand
    return None


def _run_ablation(stdscr, method, model, variant, results_path, disposition):
    """Lance le vrai pipeline (venv dédié). Retourne le code retour du sous-process
    (None si non lancé). Nécessite un env backend + torch (cf. envs/README)."""
    import curses
    curses.def_prog_mode()
    curses.endwin()
    venv = _venv_python(method)
    py = str(venv) if venv else sys.executable
    env = dict(os.environ, ABLATOR_DEMO_MODEL=model["id"], ABLATOR_DISPOSITION=disposition,
               ABLATOR_VARIANT=variant["id"],
               TRANSFORMERS_VERBOSITY="error", HF_HUB_DISABLE_PROGRESS_BARS="1",
               TOKENIZERS_PARALLELISM="false", PYTHONWARNINGS="ignore")
    print(f"\n▶ Ablating {method['name']} · {variant['label']} on {model['name']} "
          f"(env {method['env']})…\n")
    rc = None
    try:
        rc = subprocess.run([py, str(ROOT / "scripts" / "run_cpu_ablation.py"), method["id"]],
                            cwd=str(ROOT), env=env).returncode
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: {e}")
    input("\n[Enter] to return to ALBLATOR…")
    curses.reset_prog_mode()
    stdscr.refresh()
    return rc


def _install_env(stdscr, method):
    """Installe l'env du backend sélectionné SANS quitter le TUI (touche [I]).
    Shell-out vers scripts/install_backend.sh (pip figé / uv selon la méthode)."""
    import curses
    curses.def_prog_mode()
    curses.endwin()
    print(f"\n▶ Installing backend env « {method['id']} »…\n")
    rc = None
    try:
        if os.name == "nt":
            cmd = ["cmd", "/c", str(ROOT / "scripts" / "install_backend.bat"), method["id"]]
        else:
            cmd = ["bash", str(ROOT / "scripts" / "install_backend.sh"), method["id"]]
        rc = subprocess.run(cmd, cwd=str(ROOT), env=dict(os.environ)).returncode
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: {e}")
    input("\n[Enter] to return to ALBLATOR…")
    curses.reset_prog_mode()
    stdscr.refresh()
    return rc


def _has_env(method) -> bool:
    return _venv_python(method) is not None


def _prompt(stdscr, label):
    """Saisie d'une ligne de texte dans la TUI (ex. un id HuggingFace)."""
    import curses
    h, _ = stdscr.getmaxyx()
    curses.echo()
    curses.curs_set(1)
    stdscr.move(h - 1, 0)
    stdscr.clrtoeol()
    stdscr.addstr(h - 1, 2, label + " ")
    stdscr.refresh()
    try:
        s = stdscr.getstr(h - 1, 2 + len(label) + 1, 90).decode("utf-8", "ignore").strip()
    except Exception:  # noqa: BLE001
        s = ""
    curses.noecho()
    curses.curs_set(0)
    return s


def _main(stdscr, results_path):
    import curses
    curses.curs_set(0)
    colors = _init_colors()
    if not _splash(stdscr, colors):
        return
    stdscr.bkgd(" ", colors.get("_bg", curses.A_NORMAL))     # fond opaque sombre (lisibilité)
    methods, models = catalog.methods(), catalog.models()
    mi = di = 0
    vi = catalog.recommended_index(methods[mi]["id"])   # variante préselectionnée = ★
    focus = 0  # 0 = méthodes, 1 = variantes, 2 = modèles
    records = load_records(results_path)
    refs = reference.reference_records()      # référence papier (arXiv:2512.13655), intégrée
    show_ref = True                           # affichée « de base » (togglable via [P])
    status = ("ready — pick a method and a model, then R" if _utf8_ok() else
              "non-UTF-8 locale (no C.UTF-8/en_US.UTF-8 available) -> broken glyphs; "
              "install a UTF-8 locale on the machine")
    disp_i = 0                    # index dans DISPOSITIONS
    s3 = os.environ.get("ABLATOR_S3_BUCKET", "")

    while True:
        stdscr.erase()
        # attributs dérivés (recalculés chaque frame -> la bascule B prend effet direct)
        norm = colors.get("base", curses.A_NORMAL)
        violet = colors.get("violet", curses.A_NORMAL)
        orange = colors.get("orange", curses.A_NORMAL)
        green = colors.get("green", curses.A_NORMAL)
        red = colors.get("red", curses.A_NORMAL)
        grey = colors.get("grey", curses.A_NORMAL) | curses.A_DIM
        H, W = stdscr.getmaxyx()
        # Géométrie deux colonnes avec GOUTTIÈRE + séparateur -> jamais de collision :
        #   gauche = [2, 2+left_w)  |  séparateur à sep_x  |  droite = [cx, W-1)
        left_w = min(46, max(20, W - 36))     # colonne gauche bornée (garde ≥~30 à droite)
        sep_x = 2 + left_w + 1                # colonne du séparateur vertical
        cx = sep_x + 2                        # début de la colonne droite (gouttière des 2 côtés)
        right_w = max(0, W - cx - 1)          # largeur utile à droite (tronque, ne déborde pas)
        # 4 lignes réservées en bas ; la TOUTE dernière (H-1) reste vide : avec un fond opaque,
        # écrire le coin bas-droit ferait scroller -> certains terminaux n'affichent pas la
        # dernière ligne. On la laisse en marge, le footer tient sur H-4..H-2.
        foot = H - 4

        def put(yy, xx, s, attr=curses.A_NORMAL, width=None):
            if not (0 <= yy < H):
                return
            w = width if width is not None else W - xx - 1
            if w <= 0:
                return
            try:
                stdscr.addstr(yy, xx, str(s)[:w], attr)
            except curses.error:                # coin bas-droit : curses râle, on ignore
                pass

        head = violet | curses.A_BOLD            # titres de section (violet ALBLATOR)

        def row(yy, text, selected, focused, base_attr):
            """Item de liste : barre PLEINE LARGEUR (violette si focus, grise si sélection
            ailleurs), sinon `base_attr`. La barre pleine largeur rend la sélection évidente."""
            if selected and focused:
                attr, text = violet | curses.A_REVERSE | curses.A_BOLD, text.ljust(left_w)
            elif selected:
                attr, text = curses.A_REVERSE, text.ljust(left_w)
            else:
                attr = base_attr
            put(yy, 2, text, attr, left_w)

        put(0, 2, "✦ ALBLATOR", head, 12)
        put(0, 12, " — (V)LLM ablation · Pareto benchmark", orange, W - 13)

        # --- colonne gauche (bornée à left_w, s'arrête au-dessus du footer) ---
        cur_variants = catalog.variants(methods[mi]["id"])
        y = 2
        put(y, 2, "METHOD", head, left_w); y += 1
        for idx, m in enumerate(methods):
            if y >= foot:
                break
            tag = "CPU" if m["cpu_ok"] else "GPU"
            cur = "›" if (focus == 0 and idx == mi) else " "
            base_attr = norm if m["cpu_ok"] else red     # GPU-only (indispo en local) : rouge estompé
            row(y, f'{cur} {m["name"]:<12} [{tag}] {m["family"]}', idx == mi, focus == 0, base_attr)
            y += 1
        y += 1
        put(y, 2, f'VARIANT — {methods[mi]["name"]}  (★ = recommended)', head, left_w); y += 1
        for idx, v in enumerate(cur_variants):
            if y >= foot:
                break
            reco = catalog.is_recommended(v)
            cur = "›" if (focus == 1 and idx == vi) else " "
            star = "★" if reco else " "
            base_attr = (orange | curses.A_BOLD) if reco else norm
            row(y, f'{cur}{star} {v["label"]}', idx == vi, focus == 1, base_attr)
            y += 1
        y += 1
        put(y, 2, "MODEL", head, left_w); y += 1
        for idx, m in enumerate(models):
            if y >= foot:
                break
            cur = "›" if (focus == 2 and idx == di) else " "
            row(y, f'{cur} {m["name"]} ({m["size"]})', idx == di, focus == 2, norm)
            y += 1

        # --- « reste » d'ALBLATOR : filigrane du logo en bas de la colonne gauche ---
        wy = foot - len(ALBLATOR_ART)
        if left_w >= 44 and wy > y + 1:          # seulement si la place le permet (sinon on saute)
            for line in ALBLATOR_ART:
                put(wy, 2, line, violet | curses.A_DIM, left_w); wy += 1

        # --- séparateur vertical entre les deux colonnes ---
        for yy in range(1, foot):
            put(yy, sep_x, "│", grey, 1)

        # --- panneau droit (borné à right_w, s'arrête au-dessus du footer) ---
        import textwrap
        N, D = norm, grey
        front = pareto_front(records)
        sel_v = cur_variants[vi] if cur_variants else None
        wrap_w = max(16, right_w - 2)
        pareto_w = max(12, min(30, right_w - 4))

        rows = [("SELECTION", head)]
        if sel_v:
            reco = catalog.is_recommended(sel_v)
            rows.append((f'  {methods[mi]["name"]} · {sel_v["label"]}'
                         + (" ★ recommended" if reco else ""), orange if reco else N))
            rows += [("  " + l, D) for l in textwrap.wrap(sel_v["blurb"], wrap_w - 2)]
        rows.append(("", N))
        rows.append(("RESULTS (run history — measurements, no LLM judge)", head))
        rows.append(("", N))
        for i, l in enumerate(render_table(records, right_w)):
            rows.append((l, D if i < 2 else (orange if l.startswith("★") else N)))
        rows.append(("", N))
        for i, l in enumerate(ascii_pareto(records, width=pareto_w,
                                           study=refs if show_ref else None)):
            dim = l.startswith("  +") or "∈" in l or l.startswith("   ★")
            rows.append((l, head if i == 0 else (D if dim else N)))
        if show_ref:
            rows.append(("", N))
            for i, l in enumerate(render_reference_table(refs, right_w)):
                attr = (head if i == 0 else D if i in (1, 2)
                        else orange if l.startswith("◆") else N)
                rows.append((l, attr))
        if records:
            cand = list(front) if front else list(range(len(records)))
            best = max(cand, key=lambda i: (records[i].get("score") or {}).get("composite") or -1)
            summary = record_summary(records[best], best in front)
            rows += [("", N), ("DETAIL — best:", head),
                     (summary[0], orange if best in front else N)]
            rows += [(l, N) for l in summary[1:]]
        for j, (line, attr) in enumerate(rows):
            if (1 + j) < foot:
                put(1 + j, cx, line, attr, right_w)

        # --- footer plein largeur, dessiné EN DERNIER (rien ne l'écrase) ---
        dispo = DISPOSITIONS[disp_i]
        d_txt = DISPO_LABEL[dispo] + (f" ({s3})" if dispo == "s3" and s3 else
                                      " — ABLATOR_S3_BUCKET empty" if dispo == "s3" else "")
        pref = "ABLATED MODEL: "
        put(H - 4, 2, pref, grey, W - 3)
        put(H - 4, 2 + len(pref), f'[{d_txt}]  (D)', orange | curses.A_BOLD, max(0, W - 3 - len(pref)))
        segs = [("[↑↓/jk] nav  [Tab] lists  [M] +model  [D] dispo  ", norm | curses.A_BOLD),
                ("[I] install env  ", orange | curses.A_BOLD),
                ("[R] real ablation  ", green | curses.A_BOLD),
                ("[P] study ref  [L] reload  [Q] quit", norm | curses.A_BOLD)]
        xx = 2
        for txt, a in segs:
            put(H - 3, xx, txt, a, max(0, W - 1 - xx)); xx += len(txt)
        low = status.lower()
        st_attr = (red | curses.A_BOLD if ("failed" in low or "required" in low) else
                   green | curses.A_BOLD if any(w in low for w in
                       ("ok", "added", "reloaded", "installed", "saved", "done")) else grey)
        put(H - 2, 2, "status: ", grey, W - 3)
        put(H - 2, 10, status, st_attr, max(0, W - 12))
        stdscr.refresh()

        k = stdscr.getch()
        if k in (ord("q"), ord("Q")):
            break
        elif k in (curses.KEY_UP, ord("k")):
            if focus == 0:
                mi = (mi - 1) % len(methods)
                vi = catalog.recommended_index(methods[mi]["id"])   # re-préselectionne ★
            elif focus == 1:
                nv = len(catalog.variants(methods[mi]["id"])) or 1
                vi = (vi - 1) % nv
            else:
                di = (di - 1) % len(models)
        elif k in (curses.KEY_DOWN, ord("j")):
            if focus == 0:
                mi = (mi + 1) % len(methods)
                vi = catalog.recommended_index(methods[mi]["id"])
            elif focus == 1:
                nv = len(catalog.variants(methods[mi]["id"])) or 1
                vi = (vi + 1) % nv
            else:
                di = (di + 1) % len(models)
        elif k == 9:  # Tab : méthode -> variante -> modèle -> …
            focus = (focus + 1) % 3
        elif k in (ord("m"), ord("M")):     # ajouter un modèle par son id HuggingFace
            mid = _prompt(stdscr, "HuggingFace model id:")
            if mid:
                models.append({"id": mid, "name": mid.split("/")[-1] + " (custom)",
                               "size": "?", "tier": "cpu"})
                di, focus = len(models) - 1, 2
                status = f"model added: {mid} — selected (R to ablate)"
        elif k in (ord("d"), ord("D")):
            disp_i = (disp_i + 1) % len(DISPOSITIONS)
            status = f"model disposition: {DISPO_LABEL[DISPOSITIONS[disp_i]]}"
        elif k in (ord("p"), ord("P")):        # bascule la référence papier (Pareto + table)
            show_ref = not show_ref
            status = (f"study reference shown ({reference.SOURCE})" if show_ref
                      else "study reference hidden")
        elif k in (ord("l"), ord("L")):
            records = load_records(results_path)
            status = f"reloaded ({len(records)} result(s))"
        elif k in (ord("i"), ord("I")):     # installer l'env du backend sélectionné
            method = methods[mi]
            if _has_env(method):
                status = f'{method["name"]}: env already installed (R to ablate)'
            else:
                rc = _install_env(stdscr, method)
                status = (f'env {method["id"]} installed (R to ablate)' if rc in (0, None)
                          and _has_env(method) else
                          f'install {method["id"]} failed (code {rc}) — see output')
        elif k in (ord("r"), ord("R")):
            method, model = methods[mi], models[di]
            cur_variants = catalog.variants(method["id"])
            variant = cur_variants[vi] if cur_variants else {"id": "default", "label": "default"}
            if not method["cpu_ok"]:
                status = f'{method["name"]}: GPU/AWS required (see AWS_RUNBOOK)'
            elif not _has_env(method):
                status = (f'no backend env ({method["env"]}) — press [I] to install it, '
                          f'then R')
            else:
                n_before = len(records)
                rc = _run_ablation(stdscr, method, model, variant, results_path,
                                   DISPOSITIONS[disp_i])
                records = load_records(results_path)
                added = len(records) - n_before
                if added > 0 and (rc in (0, None)):
                    status = f'ablation OK · {method["name"]} / {variant["label"]} (+{added})'
                else:
                    status = f'ablation failed (code {rc}, 0 record added) — see output'


def _utf8_ok() -> bool:
    """ncurses gère-t-il les glyphes UTF-8 (logo, ★, │, accents) ? Le vrai signal est
    LC_CTYPE (pas getpreferredencoding, que Python peut coercer en UTF-8 — PEP 538 — même
    quand ncurses reste en C et rend du mojibake)."""
    try:
        return "utf" in (locale.setlocale(locale.LC_CTYPE) or "").lower()
    except locale.Error:
        return False


def _ensure_utf8_locale():
    """Fixe un LC_CTYPE UTF-8 pour ncurses. Honore d'abord l'env (LANG/LC_* de la session
    SSH) ; si absent/non-UTF-8 (instance AWS fraîche en `C`), force C.UTF-8 (dispo par défaut
    sur Amazon Linux/Ubuntu) -> les glyphes marchent sans que l'user ait à exporter quoi que ce soit."""
    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass
    if _utf8_ok():
        return
    for cand in ("C.UTF-8", "C.utf8", "en_US.UTF-8", "en_US.utf8"):
        try:
            locale.setlocale(locale.LC_CTYPE, cand)
            return
        except locale.Error:
            continue


def run(results_path="results/unified.jsonl"):
    """Point d'entrée. Nécessite un vrai terminal (TTY)."""
    try:
        import curses
    except ImportError:
        sys.exit("curses unavailable on this platform — on Windows install windows-curses "
                 "(scripts\\install_tui.bat).")
    _ensure_utf8_locale()
    if not sys.stdout.isatty():
        sys.exit("ALBLATOR TUI requires an interactive terminal (TTY). Run it over a direct "
                 "SSH session.")
    curses.wrapper(_main, results_path)
