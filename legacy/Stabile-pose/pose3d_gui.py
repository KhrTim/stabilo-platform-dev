"""
Pose3D GUI – graphical control panel for the pose3d toolkit.

Usage:
    python pose3d_gui.py
    pythonw pose3d_gui.py   (no console window on Windows)
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, ttk

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = pathlib.Path(__file__).parent.resolve()
CALIB_DIR = ROOT / "calibration_data"

# ---------------------------------------------------------------------------
# Color palette – dark Catppuccin-style
# ---------------------------------------------------------------------------
C = {
    "base":     "#1e1e2e",
    "mantle":   "#181825",
    "crust":    "#11111b",
    "surface0": "#313244",
    "surface1": "#45475a",
    "surface2": "#585b70",
    "overlay0": "#6c7086",
    "overlay1": "#7f849c",
    "text":     "#cdd6f4",
    "subtext0": "#a6adc8",
    "blue":     "#89b4fa",
    "lavender": "#b4befe",
    "green":    "#a6e3a1",
    "red":      "#f38ba8",
    "yellow":   "#f9e2af",
    "peach":    "#fab387",
    "mauve":    "#cba6f7",
}

FONT_LABEL  = ("Segoe UI", 10)
FONT_BOLD   = ("Segoe UI", 10, "bold")
FONT_HEADER = ("Segoe UI", 12, "bold")
FONT_MONO   = ("Consolas", 9)

# ---------------------------------------------------------------------------
# Entry-point resolution
# ---------------------------------------------------------------------------
def _python_for_subprocess() -> str:
    """
    Prefer the project venv interpreter so subprocesses get the same deps as `pip install -e .`,
    even when the GUI was started with a bare system Python (e.g. 3.9 without cv2).
    """
    win = ROOT / ".venv" / "Scripts" / "python.exe"
    if win.exists():
        return str(win)
    nix = ROOT / ".venv" / "bin" / "python"
    if nix.exists():
        return str(nix)
    return sys.executable


def _entry(name: str) -> list[str]:
    """Return a command list that invokes `name` (pip entry-point or fallback)."""
    venv = ROOT / ".venv"
    for candidate in [
        venv / "Scripts" / f"{name}.exe",
        venv / "bin" / name,
    ]:
        if candidate.exists():
            return [str(candidate)]

    py = _python_for_subprocess()

    # Fallback: try direct script paths
    script_map = {
        "generate-charuco":    ROOT / "tools" / "generate_charuco.py",
        "detect-cameras":      ROOT / "tools" / "detect_cameras.py",
        "calibrate-intrinsic": ROOT / "tools" / "calibrate_intrinsic.py",
        "calibrate-extrinsic": ROOT / "tools" / "calibrate_extrinsic.py",
        "live-yolo-pose-3d":   ROOT / "bin"   / "live_yolo_pose_3d.py",
        "aruco-pose-3d":       ROOT / "bin"   / "live_aruco_pose_3d.py",
        "live-mediapipe-pose":    ROOT / "bin" / "live_mediapipe_pose.py",
        "live-mediapipe-pose-3d": ROOT / "bin" / "live_mediapipe_pose_3d.py",
    }
    if name in script_map and script_map[name].exists():
        return [py, str(script_map[name])]

    # Last resort: python -m
    module = name.replace("-", "_")
    return [py, "-m", module]


def _cpp_exe() -> pathlib.Path | None:
    candidates = [
        ROOT / "app" / "build" / "Release" / "pose3d.exe",
        ROOT / "app" / "build" / "pose3d.exe",
        ROOT / "app" / "build" / "pose3d",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _aruco_cpp_exe() -> pathlib.Path | None:
    local_appdata = pathlib.Path(os.environ.get("LOCALAPPDATA", ""))
    candidates = [
        local_appdata / "Pose3D" / "build" / "Release" / "aruco_pose.exe",
        ROOT / "app" / "build" / "Release" / "aruco_pose.exe",
        ROOT / "app" / "build" / "aruco_pose.exe",
        ROOT / "app" / "build" / "aruco_pose",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


# ---------------------------------------------------------------------------
# Calibration status helpers
# ---------------------------------------------------------------------------
def has_intrinsic(cam_id: str) -> bool:
    return (CALIB_DIR / f"camera_{cam_id}_intrinsic_latest.pkl").exists()


def has_extrinsic(cam_ids: list[str]) -> bool:
    key = "_".join(str(c) for c in sorted(cam_ids, key=int))
    return (CALIB_DIR / f"multicam_{key}_extrinsic_latest.pkl").exists()


# ---------------------------------------------------------------------------
# Reusable widgets
# ---------------------------------------------------------------------------

class LabeledEntry(tk.Frame):
    """A label + entry in one row."""

    def __init__(self, parent, label: str, default: str = "", width: int = 8, **kwargs):
        super().__init__(parent, bg=C["base"], **kwargs)
        tk.Label(self, text=label, font=FONT_LABEL, bg=C["base"], fg=C["text"],
                 anchor="w", width=18).pack(side="left")
        self.var = tk.StringVar(value=default)
        tk.Entry(self, textvariable=self.var, width=width,
                 bg=C["surface0"], fg=C["text"], insertbackground=C["text"],
                 relief="flat", font=FONT_LABEL).pack(side="left", padx=(4, 0))

    @property
    def value(self) -> str:
        return self.var.get().strip()


class LogWidget(tk.Frame):
    """Scrollable read-only text widget for subprocess output."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=C["base"], **kwargs)
        self.text = tk.Text(self, state="disabled", wrap="word",
                            bg=C["crust"], fg=C["subtext0"],
                            font=FONT_MONO, relief="flat",
                            selectbackground=C["surface1"],
                            selectforeground=C["text"])
        sb = ttk.Scrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)

        # Allow mouse selection and keyboard copy while keeping the widget read-only
        self.text.bind("<1>", lambda e: self.text.focus_set())
        self.text.bind("<Control-a>", self._select_all)
        self.text.bind("<Control-A>", self._select_all)
        self.text.bind("<Control-c>", self._copy)
        self.text.bind("<Control-C>", self._copy)
        # Block any accidental editing keystrokes
        self.text.bind("<Key>", self._block_edit)

        # Right-click context menu
        self._menu = tk.Menu(self.text, tearoff=0,
                             bg=C["surface0"], fg=C["text"],
                             activebackground=C["surface1"],
                             activeforeground=C["blue"],
                             font=FONT_LABEL, bd=0)
        self._menu.add_command(label="Copy",       command=self._copy)
        self._menu.add_command(label="Select All", command=self._select_all)
        self._menu.add_separator()
        self._menu.add_command(label="Clear",      command=self.clear)
        self.text.bind("<Button-3>", self._show_menu)

    def _block_edit(self, event: tk.Event) -> str:
        """Reject editing keystrokes; allow navigation + copy shortcuts."""
        if event.keysym in ("c", "C") and (event.state & 0x4):   # Ctrl+C
            return ""
        if event.keysym in ("a", "A") and (event.state & 0x4):   # Ctrl+A
            return ""
        if event.keysym in (
            "Left", "Right", "Up", "Down",
            "Home", "End", "Prior", "Next",
            "Shift_L", "Shift_R", "Control_L", "Control_R",
        ):
            return ""
        return "break"

    def _select_all(self, _event=None) -> str:
        self.text.tag_add("sel", "1.0", "end")
        return "break"

    def _copy(self, _event=None) -> str:
        try:
            selected = self.text.get("sel.first", "sel.last")
        except tk.TclError:
            selected = self.text.get("1.0", "end")
        if selected:
            self.text.clipboard_clear()
            self.text.clipboard_append(selected)
        return "break"

    def _show_menu(self, event: tk.Event):
        self._menu.tk_popup(event.x_root, event.y_root)

    def append(self, line: str):
        self.text.configure(state="normal")
        self.text.insert("end", line)
        self.text.see("end")
        self.text.configure(state="disabled")

    def clear(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")


def _btn(parent, text: str, cmd, color=None, **kw) -> tk.Button:
    color = color or C["blue"]
    return tk.Button(parent, text=text, command=cmd,
                     bg=color, fg=C["base"], activebackground=C["lavender"],
                     font=FONT_BOLD, relief="flat", cursor="hand2",
                     padx=10, pady=4, **kw)


# ---------------------------------------------------------------------------
# Subprocess runner mixin
# ---------------------------------------------------------------------------

class SubprocMixin:
    """Mixin that provides _run_cmd() to stream subprocess output to a LogWidget."""

    _proc: subprocess.Popen | None = None

    def _run_cmd(self, cmd: list[str], log: LogWidget,
                 on_done=None, cwd: str | None = None):
        log.clear()
        log.append(f"$ {' '.join(cmd)}\n\n")

        flags = 0
        if sys.platform == "win32":
            flags = subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]

        try:
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=cwd or str(ROOT),
                creationflags=flags,
            )
        except FileNotFoundError as exc:
            log.append(f"[ERROR] {exc}\n")
            if on_done:
                self.after(0, on_done, 1)  # type: ignore[attr-defined]
            return

        def _reader():
            assert self._proc is not None
            for line in self._proc.stdout:  # type: ignore[union-attr]
                self.after(0, log.append, line)  # type: ignore[attr-defined]
            self._proc.wait()
            rc = self._proc.returncode
            self.after(0, log.append, f"\n[Process exited with code {rc}]\n")  # type: ignore[attr-defined]
            if on_done:
                self.after(0, on_done, rc)  # type: ignore[attr-defined]

        threading.Thread(target=_reader, daemon=True).start()

    def _stop_proc(self):
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()


# ---------------------------------------------------------------------------
# Page: ChArUco Board
# ---------------------------------------------------------------------------

class CharucoPage(SubprocMixin, tk.Frame):

    def __init__(self, parent):
        super().__init__(parent, bg=C["base"])
        self._build()

    def _build(self):
        tk.Label(self, text="Generate ChArUco Board", font=FONT_HEADER,
                 bg=C["base"], fg=C["mauve"]).pack(anchor="w", pady=(0, 12))

        form = tk.Frame(self, bg=C["base"])
        form.pack(fill="x")

        self.sx  = LabeledEntry(form, "Squares X",       "7")
        self.sy  = LabeledEntry(form, "Squares Y",       "5")
        self.sq  = LabeledEntry(form, "Square length mm","40")
        self.mk  = LabeledEntry(form, "Marker length mm","30")
        self.dpi = LabeledEntry(form, "DPI",             "150")
        for w in (self.sx, self.sy, self.sq, self.mk, self.dpi):
            w.pack(fill="x", pady=2)

        # Output path row
        out_row = tk.Frame(self, bg=C["base"])
        out_row.pack(fill="x", pady=4)
        tk.Label(out_row, text="Output file", font=FONT_LABEL,
                 bg=C["base"], fg=C["text"], anchor="w", width=18).pack(side="left")
        self.out_var = tk.StringVar(value=str(ROOT / "charuco_board.png"))
        tk.Entry(out_row, textvariable=self.out_var, width=30,
                 bg=C["surface0"], fg=C["text"], insertbackground=C["text"],
                 relief="flat", font=FONT_LABEL).pack(side="left", padx=(4, 4))
        _btn(out_row, "Browse…", self._browse, color=C["surface1"]).pack(side="left")

        _btn(self, "Generate & Save", self._generate).pack(anchor="w", pady=8)

        tk.Label(self, text="Output", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w")
        self.log = LogWidget(self)
        self.log.pack(fill="both", expand=True, pady=(4, 0))

    def _browse(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG image", "*.png"), ("PDF file", "*.pdf"), ("All files", "*.*")],
            initialdir=str(ROOT),
        )
        if path:
            self.out_var.set(path)

    def _generate(self):
        out = self.out_var.get().strip()
        if not out:
            return
        cmd = _entry("generate-charuco") + [
            "--squares-x",    self.sx.value,
            "--squares-y",    self.sy.value,
            "--square-length", self.sq.value,
            "--marker-length", self.mk.value,
            "--output",        out,
        ]
        self._run_cmd(cmd, self.log)


# ---------------------------------------------------------------------------
# Page: Detect Cameras
# ---------------------------------------------------------------------------

class DetectCamerasPage(SubprocMixin, tk.Frame):

    def __init__(self, parent):
        super().__init__(parent, bg=C["base"])
        self._build()

    def _build(self):
        tk.Label(self, text="Detect Cameras", font=FONT_HEADER,
                 bg=C["base"], fg=C["mauve"]).pack(anchor="w", pady=(0, 12))
        tk.Label(self,
                 text="Scans for USB cameras connected to the system and prints their IDs.",
                 font=FONT_LABEL, bg=C["base"], fg=C["subtext0"],
                 wraplength=500, justify="left").pack(anchor="w", pady=(0, 10))

        _btn(self, "Detect Cameras", self._detect).pack(anchor="w", pady=4)

        tk.Label(self, text="Output", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(12, 2))
        self.log = LogWidget(self)
        self.log.pack(fill="both", expand=True)

    def _detect(self):
        self._run_cmd(_entry("detect-cameras"), self.log)


# ---------------------------------------------------------------------------
# Page: Intrinsic Calibration
# ---------------------------------------------------------------------------

class IntrinsicPage(SubprocMixin, tk.Frame):

    def __init__(self, parent):
        super().__init__(parent, bg=C["base"])
        self._build()

    def _build(self):
        tk.Label(self, text="Intrinsic Calibration", font=FONT_HEADER,
                 bg=C["base"], fg=C["mauve"]).pack(anchor="w", pady=(0, 12))

        form = tk.Frame(self, bg=C["base"])
        form.pack(fill="x")

        self.cam_id    = LabeledEntry(form, "Camera ID",          "0")
        self.sx        = LabeledEntry(form, "Squares X",          "7")
        self.sy        = LabeledEntry(form, "Squares Y",          "5")
        self.sq        = LabeledEntry(form, "Square length mm",   "40")
        self.mk        = LabeledEntry(form, "Marker length mm",   "30")
        self.num_img   = LabeledEntry(form, "Num images",         "30")
        self.auto_dly  = LabeledEntry(form, "Auto-delay s (0=manual)", "0")
        for w in (self.cam_id, self.sx, self.sy, self.sq, self.mk, self.num_img, self.auto_dly):
            w.pack(fill="x", pady=2)

        # Status indicator
        self.status_var = tk.StringVar(value="")
        self.status_lbl = tk.Label(self, textvariable=self.status_var,
                                   font=FONT_LABEL, bg=C["base"], fg=C["subtext0"])
        self.status_lbl.pack(anchor="w", pady=4)

        self.cam_id.var.trace_add("write", lambda *_: self._refresh_status())
        self._refresh_status()

        btn_row = tk.Frame(self, bg=C["base"])
        btn_row.pack(anchor="w", pady=4)
        self.run_btn = _btn(btn_row, "Start Calibration", self._start)
        self.run_btn.pack(side="left", padx=(0, 8))
        _btn(btn_row, "Stop", self._stop_proc, color=C["red"]).pack(side="left")

        tk.Label(self, text="Output", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(8, 2))
        self.log = LogWidget(self)
        self.log.pack(fill="both", expand=True)

    def _refresh_status(self):
        cid = self.cam_id.value
        if not cid:
            self.status_var.set("")
            return
        if has_intrinsic(cid):
            self.status_var.set(f"  Camera {cid}: Calibrated")
            self.status_lbl.config(fg=C["green"])
        else:
            self.status_var.set(f"  Camera {cid}: Not calibrated")
            self.status_lbl.config(fg=C["red"])

    def _start(self):
        cid = self.cam_id.value
        if not cid:
            return
        cmd = _entry("calibrate-intrinsic") + [cid,
              "--squares-x",     self.sx.value,
              "--squares-y",     self.sy.value,
              "--square-length", self.sq.value,
              "--marker-length", self.mk.value,
              "--num-images",    self.num_img.value,
        ]
        if self.auto_dly.value and self.auto_dly.value != "0":
            cmd += ["--auto-delay", self.auto_dly.value]

        def _done(rc):
            self._refresh_status()

        self._run_cmd(cmd, self.log, on_done=_done)

    def refresh(self):
        self._refresh_status()


# ---------------------------------------------------------------------------
# Page: Extrinsic Calibration
# ---------------------------------------------------------------------------

class ExtrinsicPage(SubprocMixin, tk.Frame):

    def __init__(self, parent):
        super().__init__(parent, bg=C["base"])
        self._build()

    def _build(self):
        tk.Label(self, text="Extrinsic Calibration", font=FONT_HEADER,
                 bg=C["base"], fg=C["mauve"]).pack(anchor="w", pady=(0, 12))

        form = tk.Frame(self, bg=C["base"])
        form.pack(fill="x")

        self.cam1     = LabeledEntry(form, "Camera 1 ID",         "0")
        self.cam2     = LabeledEntry(form, "Camera 2 ID",         "1")
        self.cam3     = LabeledEntry(form, "Camera 3 ID (opt)",   "")
        self.sx       = LabeledEntry(form, "Squares X",           "7")
        self.sy       = LabeledEntry(form, "Squares Y",           "5")
        self.sq       = LabeledEntry(form, "Square length mm",    "40")
        self.mk       = LabeledEntry(form, "Marker length mm",    "30")
        self.num_img  = LabeledEntry(form, "Num images",          "30")
        self.auto_dly = LabeledEntry(form, "Auto-delay s (0=manual)", "0")
        for w in (self.cam1, self.cam2, self.cam3, self.sx, self.sy,
                  self.sq, self.mk, self.num_img, self.auto_dly):
            w.pack(fill="x", pady=2)

        # Status indicator
        self.status_var = tk.StringVar(value="")
        self.status_lbl = tk.Label(self, textvariable=self.status_var,
                                   font=FONT_LABEL, bg=C["base"], fg=C["subtext0"])
        self.status_lbl.pack(anchor="w", pady=4)

        for v in (self.cam1.var, self.cam2.var, self.cam3.var):
            v.trace_add("write", lambda *_: self._refresh_status())
        self._refresh_status()

        btn_row = tk.Frame(self, bg=C["base"])
        btn_row.pack(anchor="w", pady=4)
        _btn(btn_row, "Start Calibration", self._start).pack(side="left", padx=(0, 8))
        _btn(btn_row, "Stop", self._stop_proc, color=C["red"]).pack(side="left")

        tk.Label(self, text="Output", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(8, 2))
        self.log = LogWidget(self)
        self.log.pack(fill="both", expand=True)

    def _cam_ids(self) -> list[str]:
        ids = [self.cam1.value, self.cam2.value]
        if self.cam3.value:
            ids.append(self.cam3.value)
        return ids

    def _refresh_status(self):
        ids = [i for i in self._cam_ids() if i]
        if len(ids) < 2:
            self.status_var.set("")
            return
        if has_extrinsic(ids):
            self.status_var.set(f"  Cameras {', '.join(ids)}: Calibrated")
            self.status_lbl.config(fg=C["green"])
        else:
            self.status_var.set(f"  Cameras {', '.join(ids)}: Not calibrated")
            self.status_lbl.config(fg=C["red"])

    def _start(self):
        ids = [i for i in self._cam_ids() if i]
        if len(ids) < 2:
            return
        cmd = _entry("calibrate-extrinsic") + ids + [
              "--squares-x",     self.sx.value,
              "--squares-y",     self.sy.value,
              "--square-length", self.sq.value,
              "--marker-length", self.mk.value,
              "--num-images",    self.num_img.value,
        ]
        if self.auto_dly.value and self.auto_dly.value != "0":
            cmd += ["--auto-delay", self.auto_dly.value]

        def _done(rc):
            self._refresh_status()

        self._run_cmd(cmd, self.log, on_done=_done)

    def refresh(self):
        self._refresh_status()


# ---------------------------------------------------------------------------
# Page: Run Inference
# ---------------------------------------------------------------------------

class InferencePage(SubprocMixin, tk.Frame):

    def __init__(self, parent):
        super().__init__(parent, bg=C["base"])
        self._build()

    def _build(self):
        tk.Label(self, text="Run Inference", font=FONT_HEADER,
                 bg=C["base"], fg=C["mauve"]).pack(anchor="w", pady=(0, 12))

        form = tk.Frame(self, bg=C["base"])
        form.pack(fill="x")

        self.cameras   = LabeledEntry(form, "Camera IDs (e.g. 0 1)", "0 1", width=16)
        self.model     = LabeledEntry(form, "Pose model",     "yolov8n-pose.pt", width=22)
        self.width_e   = LabeledEntry(form, "Width px",       "640")
        self.height_e  = LabeledEntry(form, "Height px",      "480")
        self.z_offset  = LabeledEntry(form, "Z offset mm",    "0")
        for w in (self.cameras, self.model, self.width_e, self.height_e, self.z_offset):
            w.pack(fill="x", pady=2)

        # Engine selection
        eng_row = tk.Frame(self, bg=C["base"])
        eng_row.pack(fill="x", pady=4)
        tk.Label(eng_row, text="Engine", font=FONT_LABEL,
                 bg=C["base"], fg=C["text"], width=18, anchor="w").pack(side="left")
        self.engine = tk.StringVar(value="python")
        tk.Radiobutton(eng_row, text="Python", variable=self.engine, value="python",
                       bg=C["base"], fg=C["text"], selectcolor=C["surface0"],
                       activebackground=C["base"], font=FONT_LABEL,
                       command=self._on_engine_change).pack(side="left")
        cpp_path = _cpp_exe()
        cpp_label = "C++ (pose3d.exe)" if cpp_path else "C++ (not built)"
        self.cpp_radio = tk.Radiobutton(eng_row, text=cpp_label, variable=self.engine,
                                        value="cpp", state="normal" if cpp_path else "disabled",
                                        bg=C["base"], fg=C["text"] if cpp_path else C["overlay0"],
                                        selectcolor=C["surface0"],
                                        activebackground=C["base"], font=FONT_LABEL,
                                        command=self._on_engine_change)
        self.cpp_radio.pack(side="left", padx=8)

        # Calibration status checklist
        tk.Label(self, text="Calibration status", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(8, 2))
        self.calib_frame = tk.Frame(self, bg=C["base"])
        self.calib_frame.pack(fill="x")
        self.calib_labels: list[tk.Label] = []

        # Run / Stop  (must be created before _refresh_calib references run_btn)
        btn_row = tk.Frame(self, bg=C["base"])
        btn_row.pack(anchor="w", pady=8)
        self.run_btn = _btn(btn_row, "Run", self._run)
        self.run_btn.pack(side="left", padx=(0, 8))
        _btn(btn_row, "Stop", self._stop_proc, color=C["red"]).pack(side="left")

        self.cameras.var.trace_add("write", lambda *_: self._refresh_calib())
        self._refresh_calib()

        tk.Label(self, text="Output", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(4, 2))
        self.log = LogWidget(self)
        self.log.pack(fill="both", expand=True)

    def _parse_cameras(self) -> list[str]:
        raw = self.cameras.value
        return [x for x in raw.split() if x]

    def _on_engine_change(self):
        self._refresh_calib()

    def _refresh_calib(self):
        for lbl in self.calib_labels:
            lbl.destroy()
        self.calib_labels.clear()

        ids = self._parse_cameras()
        if not ids:
            return

        all_ok = True

        for cid in ids:
            ok = has_intrinsic(cid)
            if not ok:
                all_ok = False
            color = C["green"] if ok else C["red"]
            sym   = "✔" if ok else "✘"
            lbl = tk.Label(self.calib_frame,
                           text=f"  {sym}  Intrinsic – Camera {cid}",
                           font=FONT_LABEL, bg=C["base"], fg=color, anchor="w")
            lbl.pack(fill="x")
            self.calib_labels.append(lbl)

        if len(ids) >= 2:
            ok = has_extrinsic(ids)
            if not ok:
                all_ok = False
            color = C["green"] if ok else C["red"]
            sym   = "✔" if ok else "✘"
            lbl = tk.Label(self.calib_frame,
                           text=f"  {sym}  Extrinsic – Cameras {', '.join(ids)}",
                           font=FONT_LABEL, bg=C["base"], fg=color, anchor="w")
            lbl.pack(fill="x")
            self.calib_labels.append(lbl)

        self.run_btn.config(state="normal" if all_ok else "disabled")

    def _run(self):
        ids = self._parse_cameras()
        if not ids:
            return

        engine = self.engine.get()
        if engine == "cpp":
            exe = _cpp_exe()
            if not exe:
                self.log.append("[ERROR] C++ binary not found.\n")
                return
            cmd = [str(exe), "--cameras"] + ids + [
                "--model",  self.model.value,
                "--width",  self.width_e.value,
                "--height", self.height_e.value,
            ]
        else:
            cmd = _entry("live-yolo-pose-3d") + [
                "--cameras"] + ids + [
                "--model",  self.model.value,
                "--width",  self.width_e.value,
                "--height", self.height_e.value,
            ]

        z = self.z_offset.value
        if z and z != "0":
            cmd += ["--z-offset", z]

        self._run_cmd(cmd, self.log)

    def refresh(self):
        self._refresh_calib()


# ---------------------------------------------------------------------------
# Page: ArUco Pose 3D  (tabbed: Print Markers | Run Detection)
# ---------------------------------------------------------------------------

class ArucoPosePage(tk.Frame):
    """
    Two-tab page for the classical-CV ArUco pose pipeline:
      • Print Markers  – generate a print-ready PDF of all 4 markers
      • Run Detection  – launch the detection app (Python or C++)
    aruco_pose.exe is built by the installer (which runs as admin).
    """

    def __init__(self, parent):
        super().__init__(parent, bg=C["base"])
        self._run_proc: subprocess.Popen | None = None
        self._build()

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def _build(self):
        # Header
        tk.Label(self, text="ArUco Pose 3D", font=FONT_HEADER,
                 bg=C["base"], fg=C["mauve"]).pack(anchor="w", pady=(0, 2))
        tk.Label(
            self,
            text="Classical CV – no deep learning.  "
                 "ID 0 = L.Shoulder  |  ID 1 = R.Shoulder  |  "
                 "ID 2 = Throat  |  ID 3 = Belly",
            font=FONT_LABEL, bg=C["base"], fg=C["subtext0"],
        ).pack(anchor="w", pady=(0, 8))

        nb = ttk.Notebook(self, style="Aruco.TNotebook")
        nb.pack(fill="both", expand=True)

        tab_print = tk.Frame(nb, bg=C["base"])
        tab_run   = tk.Frame(nb, bg=C["base"])

        nb.add(tab_print, text="  Print Markers  ")
        nb.add(tab_run,   text="  Run Detection  ")

        self._build_print_tab(tab_print)
        self._build_run_tab(tab_run)

    # ------------------------------------------------------------------
    # Tab 1 – Print Markers
    # ------------------------------------------------------------------

    def _build_print_tab(self, parent):
        pad = {"padx": 12}

        tk.Label(parent, text="Generate Printable Marker Sheet", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(10, 2), **pad)
        tk.Label(
            parent,
            text=(
                "Creates a single A4 PDF with all 4 ArUco markers laid out in a 2×2 grid.\n"
                "Print at 100 % scale, cut along the dashed border, and attach to the body."
            ),
            font=FONT_LABEL, bg=C["base"], fg=C["subtext0"],
            justify="left", wraplength=520,
        ).pack(anchor="w", pady=(0, 10), **pad)

        form = tk.Frame(parent, bg=C["base"])
        form.pack(fill="x", **pad)
        self.pdf_sz  = LabeledEntry(form, "Marker size mm", "60")
        self.pdf_dpi = LabeledEntry(form, "Print DPI",      "150")
        for w in (self.pdf_sz, self.pdf_dpi):
            w.pack(fill="x", pady=2)

        # Output path
        row = tk.Frame(parent, bg=C["base"])
        row.pack(fill="x", pady=4, **pad)
        tk.Label(row, text="Output PDF", font=FONT_LABEL,
                 bg=C["base"], fg=C["text"], anchor="w", width=18).pack(side="left")
        self.pdf_path = tk.StringVar(value=str(ROOT / "aruco_markers.pdf"))
        tk.Entry(row, textvariable=self.pdf_path, width=28,
                 bg=C["surface0"], fg=C["text"], insertbackground=C["text"],
                 relief="flat", font=FONT_LABEL).pack(side="left", padx=(4, 4))
        _btn(row, "Browse…", self._pdf_browse, color=C["surface1"]).pack(side="left")

        _btn(parent, "Save Marker PDF", self._generate_pdf,
             color=C["green"]).pack(anchor="w", pady=8, **pad)

        self.pdf_status = tk.StringVar(value="")
        self.pdf_status_lbl = tk.Label(parent, textvariable=self.pdf_status,
                                       font=FONT_LABEL, bg=C["base"],
                                       fg=C["subtext0"], anchor="w")
        self.pdf_status_lbl.pack(anchor="w", **pad)

    def _pdf_browse(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF file", "*.pdf"), ("All files", "*.*")],
            initialdir=str(ROOT),
        )
        if path:
            self.pdf_path.set(path)

    def _generate_pdf(self):
        """Generate the marker PDF inline (no subprocess – uses matplotlib + cv2)."""
        try:
            import cv2
            from matplotlib.backends.backend_pdf import PdfPages
            import matplotlib.pyplot as plt

            size_mm  = float(self.pdf_sz.value  or "60")
            dpi      = int(self.pdf_dpi.value   or "150")
            out_path = self.pdf_path.get().strip()
            if not out_path:
                self._set_pdf_status("Error: no output path set.", error=True)
                return

            aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
            size_px = max(64, int(size_mm * dpi / 25.4))

            names = {0: "L.Shoulder", 1: "R.Shoulder", 2: "Throat", 3: "Belly"}

            fig, axes = plt.subplots(2, 2, figsize=(8.27, 11.69), facecolor="white")
            fig.suptitle(
                "ArUco Pose Markers  –  DICT_4X4_50\n"
                f"Each square = {size_mm:.0f} × {size_mm:.0f} mm.  "
                "Print at 100 % scale, cut on dashed border.",
                fontsize=10, y=0.985,
            )

            for idx, (mid, name) in enumerate(names.items()):
                ax = axes[idx // 2][idx % 2]
                img = cv2.aruco.generateImageMarker(aruco_dict, mid, size_px)
                ax.imshow(img, cmap="gray", interpolation="nearest",
                          extent=[0, size_mm, 0, size_mm])
                ax.set_xlim(0, size_mm)
                ax.set_ylim(0, size_mm)
                ax.set_title(f"ID {mid}  –  {name}", fontsize=12, pad=6)
                # Dashed cut border
                for spine in ax.spines.values():
                    spine.set_linestyle("dashed")
                    spine.set_edgecolor("#888888")
                    spine.set_linewidth(0.8)
                ax.set_xticks([0, size_mm])
                ax.set_yticks([0, size_mm])
                ax.set_xticklabels(["0 mm", f"{size_mm:.0f} mm"], fontsize=7)
                ax.set_yticklabels(["0 mm", f"{size_mm:.0f} mm"], fontsize=7)
                ax.tick_params(length=2)

            plt.tight_layout(rect=[0, 0, 1, 0.94])
            with PdfPages(out_path) as pdf:
                pdf.savefig(fig, dpi=dpi, bbox_inches="tight")
            plt.close(fig)

            self._set_pdf_status(f"Saved: {out_path}", error=False)

        except Exception as exc:
            self._set_pdf_status(f"Error: {exc}", error=True)

    def _set_pdf_status(self, msg: str, *, error: bool = False):
        self.pdf_status.set(msg)
        self.pdf_status_lbl.config(fg=C["red"] if error else C["green"])

    # ------------------------------------------------------------------
    # Tab 2 – Run Detection
    # ------------------------------------------------------------------

    def _build_run_tab(self, parent):
        pad = {"padx": 12}

        form = tk.Frame(parent, bg=C["base"])
        form.pack(fill="x", pady=(8, 0), **pad)

        self.cameras   = LabeledEntry(form, "Camera IDs (e.g. 0 1)", "0 1", width=16)
        self.width_e   = LabeledEntry(form, "Width px",               "640")
        self.height_e  = LabeledEntry(form, "Height px",              "480")
        self.z_offset  = LabeledEntry(form, "Z offset mm",            "0")
        self.marker_sz = LabeledEntry(form, "Marker size mm",         "50")
        for w in (self.cameras, self.width_e, self.height_e,
                  self.z_offset, self.marker_sz):
            w.pack(fill="x", pady=2)

        # Engine selection
        eng_row = tk.Frame(parent, bg=C["base"])
        eng_row.pack(fill="x", pady=(6, 0), **pad)
        tk.Label(eng_row, text="Engine", font=FONT_LABEL,
                 bg=C["base"], fg=C["text"], width=18, anchor="w").pack(side="left")
        self.engine = tk.StringVar(value="python")
        tk.Radiobutton(
            eng_row, text="Python", variable=self.engine, value="python",
            bg=C["base"], fg=C["text"], selectcolor=C["surface0"],
            activebackground=C["base"], font=FONT_LABEL,
        ).pack(side="left")
        exe = _aruco_cpp_exe()
        self.cpp_radio = tk.Radiobutton(
            eng_row,
            text="C++ (aruco_pose.exe)" if exe else "C++ (not built)",
            variable=self.engine, value="cpp",
            state="normal" if exe else "disabled",
            bg=C["base"], fg=C["text"] if exe else C["overlay0"],
            selectcolor=C["surface0"], activebackground=C["base"],
            font=FONT_LABEL,
        )
        self.cpp_radio.pack(side="left", padx=8)

        # Calibration status
        tk.Label(parent, text="Calibration status", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(8, 2), **pad)
        self.calib_frame  = tk.Frame(parent, bg=C["base"])
        self.calib_frame.pack(fill="x", **pad)
        self.calib_labels: list[tk.Label] = []

        # Run / Stop
        btn_row = tk.Frame(parent, bg=C["base"])
        btn_row.pack(anchor="w", pady=6, **pad)
        self.run_btn = _btn(btn_row, "Run ArUco Pose 3D", self._run)
        self.run_btn.pack(side="left", padx=(0, 8))
        _btn(btn_row, "Stop", self._stop_run, color=C["red"]).pack(side="left")

        self.cameras.var.trace_add("write", lambda *_: self._refresh_calib())
        self._refresh_calib()

        tk.Label(parent, text="Output", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(2, 2), **pad)
        self.run_log = LogWidget(parent)
        self.run_log.pack(fill="both", expand=True, padx=12, pady=(0, 8))

    def _parse_cameras(self) -> list[str]:
        return [x for x in self.cameras.value.split() if x]

    def _refresh_calib(self):
        for lbl in self.calib_labels:
            lbl.destroy()
        self.calib_labels.clear()

        ids = self._parse_cameras()
        if not ids:
            return

        all_ok = True
        for cid in ids:
            ok    = has_intrinsic(cid)
            if not ok:
                all_ok = False
            color = C["green"] if ok else C["red"]
            sym   = "✔" if ok else "✘"
            lbl = tk.Label(self.calib_frame,
                           text=f"  {sym}  Intrinsic – Camera {cid}",
                           font=FONT_LABEL, bg=C["base"], fg=color, anchor="w")
            lbl.pack(fill="x")
            self.calib_labels.append(lbl)

        if len(ids) >= 2:
            ok    = has_extrinsic(ids)
            if not ok:
                all_ok = False
            color = C["green"] if ok else C["red"]
            sym   = "✔" if ok else "✘"
            lbl = tk.Label(self.calib_frame,
                           text=f"  {sym}  Extrinsic – Cameras {', '.join(ids)}",
                           font=FONT_LABEL, bg=C["base"], fg=color, anchor="w")
            lbl.pack(fill="x")
            self.calib_labels.append(lbl)

        self.run_btn.config(state="normal" if all_ok else "disabled")

    def _run(self):
        ids = self._parse_cameras()
        if not ids:
            return

        if self.engine.get() == "cpp":
            exe = _aruco_cpp_exe()
            if not exe:
                self.run_log.append(
                    "[ERROR] aruco_pose.exe not found.\n"
                    "        Run the Pose3D installer to build it (requires admin).\n"
                )
                return
            cmd = [str(exe), "--cameras"] + ids + [
                "--width",       self.width_e.value,
                "--height",      self.height_e.value,
                "--marker-size", self.marker_sz.value,
            ]
        else:
            cmd = _entry("aruco-pose-3d") + [
                "--cameras"] + ids + [
                "--width",       self.width_e.value,
                "--height",      self.height_e.value,
                "--marker-size", self.marker_sz.value,
            ]

        z = self.z_offset.value
        if z and z != "0":
            cmd += ["--z-offset", z]

        self._start_proc(cmd, self.run_log)

    def _stop_run(self):
        if self._run_proc and self._run_proc.poll() is None:
            self._run_proc.terminate()

    # ------------------------------------------------------------------
    # Generic subprocess runner
    # ------------------------------------------------------------------

    def _start_proc(self, cmd: list[str], log: LogWidget):
        log.clear()
        log.append(f"$ {' '.join(str(c) for c in cmd)}\n\n")

        flags = 0
        if sys.platform == "win32":
            flags = subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=str(ROOT),
                creationflags=flags,
            )
        except FileNotFoundError as exc:
            log.append(f"[ERROR] {exc}\n")
            return

        self._run_proc = proc

        def _reader():
            for line in proc.stdout:  # type: ignore[union-attr]
                self.after(0, log.append, line)
            proc.wait()
            rc = proc.returncode
            self.after(0, log.append, f"\n[Process exited with code {rc}]\n")

        threading.Thread(target=_reader, daemon=True).start()

    # ------------------------------------------------------------------
    # Refresh (called when the page is navigated to)
    # ------------------------------------------------------------------

    def refresh(self):
        self._refresh_calib()
        exe = _aruco_cpp_exe()
        if hasattr(self, "cpp_radio"):
            self.cpp_radio.config(
                text="C++ (aruco_pose.exe)" if exe else "C++ (not built)",
                state="normal" if exe else "disabled",
                fg=C["text"] if exe else C["overlay0"],
            )


# ---------------------------------------------------------------------------
# Page: MediaPipe Pose
# ---------------------------------------------------------------------------

class MediaPipePosePage(SubprocMixin, tk.Frame):

    def __init__(self, parent):
        super().__init__(parent, bg=C["base"])
        self._build()

    def _build(self):
        tk.Label(self, text="MediaPipe Pose", font=FONT_HEADER,
                 bg=C["base"], fg=C["mauve"]).pack(anchor="w", pady=(0, 12))
        tk.Label(
            self,
            text="Single-camera 2D pose detection using MediaPipe. Press q in the video window to stop.",
            font=FONT_LABEL, bg=C["base"], fg=C["subtext0"],
            wraplength=560, justify="left",
        ).pack(anchor="w", pady=(0, 10))

        form = tk.Frame(self, bg=C["base"])
        form.pack(fill="x")
        self.cam_id = LabeledEntry(form, "Camera ID", "0")
        self.width_e = LabeledEntry(form, "Width px", "640")
        self.height_e = LabeledEntry(form, "Height px", "480")
        self.min_det = LabeledEntry(form, "Min detection conf", "0.5")
        self.min_track = LabeledEntry(form, "Min tracking conf", "0.5")
        for w in (self.cam_id, self.width_e, self.height_e, self.min_det, self.min_track):
            w.pack(fill="x", pady=2)

        btn_row = tk.Frame(self, bg=C["base"])
        btn_row.pack(anchor="w", pady=8)
        _btn(btn_row, "Run MediaPipe Pose", self._run).pack(side="left", padx=(0, 8))
        _btn(btn_row, "Stop", self._stop_proc, color=C["red"]).pack(side="left")

        tk.Label(self, text="Output", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(4, 2))
        self.log = LogWidget(self)
        self.log.pack(fill="both", expand=True)

    def _run(self):
        cmd = _entry("live-mediapipe-pose") + [
            "--camera", self.cam_id.value,
            "--width", self.width_e.value,
            "--height", self.height_e.value,
            "--min-detection-confidence", self.min_det.value,
            "--min-tracking-confidence", self.min_track.value,
        ]
        self._run_cmd(cmd, self.log)


# ---------------------------------------------------------------------------
# Page: MediaPipe Pose 3D (dual-camera)
# ---------------------------------------------------------------------------

class MediaPipePose3DPage(SubprocMixin, tk.Frame):

    def __init__(self, parent):
        super().__init__(parent, bg=C["base"])
        self._build()

    def _build(self):
        tk.Label(self, text="MediaPipe Pose 3D", font=FONT_HEADER,
                 bg=C["base"], fg=C["mauve"]).pack(anchor="w", pady=(0, 4))
        tk.Label(
            self,
            text=(
                "Dual-camera pose detection via MediaPipe + 3D triangulation.\n"
                "Requires intrinsic & extrinsic calibration for both cameras.\n"
                "Controls in the video window:  q=quit  s=snapshot  a/d=rotate  w/z=tilt"
            ),
            font=FONT_LABEL, bg=C["base"], fg=C["subtext0"],
            wraplength=580, justify="left",
        ).pack(anchor="w", pady=(0, 10))

        form = tk.Frame(self, bg=C["base"])
        form.pack(fill="x")
        self.cameras   = LabeledEntry(form, "Camera IDs (e.g. 0 1)", "0 1", width=16)
        self.width_e   = LabeledEntry(form, "Width px",               "640")
        self.height_e  = LabeledEntry(form, "Height px",              "480")
        self.min_det   = LabeledEntry(form, "Min detection conf",     "0.5")
        self.min_pres  = LabeledEntry(form, "Min presence conf",      "0.5")
        self.min_track = LabeledEntry(form, "Min tracking conf",      "0.5")
        for w in (self.cameras, self.width_e, self.height_e,
                  self.min_det, self.min_pres, self.min_track):
            w.pack(fill="x", pady=2)

        # Calibration status
        tk.Label(self, text="Calibration status", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(8, 2))
        self.calib_frame = tk.Frame(self, bg=C["base"])
        self.calib_frame.pack(fill="x")
        self.calib_labels: list[tk.Label] = []

        btn_row = tk.Frame(self, bg=C["base"])
        btn_row.pack(anchor="w", pady=8)
        self.run_btn = _btn(btn_row, "Run MediaPipe Pose 3D", self._run,
                            color=C["green"])
        self.run_btn.pack(side="left", padx=(0, 8))
        _btn(btn_row, "Stop", self._stop_proc, color=C["red"]).pack(side="left")

        self.cameras.var.trace_add("write", lambda *_: self._refresh_calib())
        self._refresh_calib()

        tk.Label(self, text="Output", font=FONT_BOLD,
                 bg=C["base"], fg=C["subtext0"]).pack(anchor="w", pady=(4, 2))
        self.log = LogWidget(self)
        self.log.pack(fill="both", expand=True)

    def _parse_cameras(self) -> list[str]:
        return [x for x in self.cameras.value.split() if x]

    def _refresh_calib(self):
        for lbl in self.calib_labels:
            lbl.destroy()
        self.calib_labels.clear()

        ids = self._parse_cameras()
        if not ids:
            return

        all_ok = True
        for cid in ids:
            ok = has_intrinsic(cid)
            if not ok:
                all_ok = False
            sym = "✔" if ok else "✘"
            lbl = tk.Label(self.calib_frame,
                           text=f"  {sym}  Intrinsic – Camera {cid}",
                           font=FONT_LABEL, bg=C["base"],
                           fg=C["green"] if ok else C["red"], anchor="w")
            lbl.pack(fill="x")
            self.calib_labels.append(lbl)

        if len(ids) >= 2:
            ok = has_extrinsic(ids)
            if not ok:
                all_ok = False
            sym = "✔" if ok else "✘"
            lbl = tk.Label(self.calib_frame,
                           text=f"  {sym}  Extrinsic – Cameras {', '.join(ids)}",
                           font=FONT_LABEL, bg=C["base"],
                           fg=C["green"] if ok else C["red"], anchor="w")
            lbl.pack(fill="x")
            self.calib_labels.append(lbl)

        self.run_btn.config(state="normal" if all_ok else "disabled")

    def _run(self):
        ids = self._parse_cameras()
        if len(ids) < 2:
            self.log.append("[ERROR] Enter exactly 2 camera IDs.\n")
            return
        cmd = _entry("live-mediapipe-pose-3d") + [
            "--cameras", ids[0], ids[1],
            "--width",  self.width_e.value,
            "--height", self.height_e.value,
            "--min-detection-confidence", self.min_det.value,
            "--min-presence-confidence",  self.min_pres.value,
            "--min-tracking-confidence",  self.min_track.value,
        ]
        self._run_cmd(cmd, self.log)

    def refresh(self):
        self._refresh_calib()


# ---------------------------------------------------------------------------
# Main application window
# ---------------------------------------------------------------------------

class Pose3DGUI(tk.Tk):

    PAGES = [
        ("ChArUco Board",         CharucoPage),
        ("Detect Cameras",        DetectCamerasPage),
        ("Intrinsic Calibration", IntrinsicPage),
        ("Extrinsic Calibration", ExtrinsicPage),
        ("Run Inference",         InferencePage),
        ("ArUco Pose 3D",         ArucoPosePage),
        ("MediaPipe Pose",        MediaPipePosePage),
        ("MediaPipe Pose 3D",     MediaPipePose3DPage),
    ]

    def __init__(self):
        super().__init__()
        self.title("Pose3D Control Panel")
        self.geometry("920x660")
        self.minsize(760, 520)
        self.configure(bg=C["crust"])

        self._configure_styles()
        self._build_layout()
        self._select(0)

    def _configure_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Vertical.TScrollbar",
                        background=C["surface1"],
                        troughcolor=C["crust"],
                        arrowcolor=C["overlay1"],
                        borderwidth=0)
        # Dark notebook tabs used by ArucoPosePage
        style.configure("Aruco.TNotebook",
                        background=C["base"],
                        borderwidth=0,
                        tabmargins=[0, 4, 0, 0])
        style.configure("Aruco.TNotebook.Tab",
                        background=C["surface0"],
                        foreground=C["subtext0"],
                        font=FONT_LABEL,
                        padding=[12, 5],
                        borderwidth=0)
        style.map("Aruco.TNotebook.Tab",
                  background=[("selected", C["mantle"]), ("active", C["surface1"])],
                  foreground=[("selected", C["blue"]),   ("active", C["text"])])

    def _build_layout(self):
        # Sidebar
        sidebar = tk.Frame(self, bg=C["mantle"], width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Title in sidebar
        tk.Label(sidebar, text="Pose3D", font=("Segoe UI", 14, "bold"),
                 bg=C["mantle"], fg=C["mauve"], pady=16).pack(fill="x")

        ttk.Separator(sidebar, orient="horizontal").pack(fill="x", padx=12, pady=0)

        self._nav_btns: list[tk.Button] = []
        for idx, (label, _cls) in enumerate(self.PAGES):
            btn = tk.Button(
                sidebar, text=label,
                font=FONT_LABEL,
                bg=C["mantle"], fg=C["text"],
                activebackground=C["surface0"],
                relief="flat", cursor="hand2",
                anchor="w", padx=18, pady=10,
                command=lambda i=idx: self._select(i),
            )
            btn.pack(fill="x")
            self._nav_btns.append(btn)

        # Content area
        self.content = tk.Frame(self, bg=C["base"])
        self.content.pack(side="left", fill="both", expand=True, padx=20, pady=20)

        # Instantiate all pages (hidden by default)
        self._pages: list[tk.Frame] = []
        for _label, cls in self.PAGES:
            page = cls(self.content)
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._pages.append(page)

    def _select(self, idx: int):
        for i, btn in enumerate(self._nav_btns):
            if i == idx:
                btn.config(bg=C["surface0"], fg=C["blue"])
            else:
                btn.config(bg=C["mantle"], fg=C["text"])

        for i, page in enumerate(self._pages):
            if i == idx:
                page.lift()
                if hasattr(page, "refresh"):
                    page.refresh()
            else:
                page.lower()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    try:
        app = Pose3DGUI()
        app.mainloop()
    except Exception as exc:  # noqa: BLE001
        import traceback
        log_path = pathlib.Path(os.environ.get("APPDATA", str(ROOT))) / "pose3d_gui_error.log"
        with open(log_path, "w") as f:
            traceback.print_exc(file=f)
        # Try to show a message box even if tk failed to initialise
        try:
            import tkinter.messagebox as mb
            mb.showerror("Pose3D – startup error",
                         f"{exc}\n\nSee {log_path} for details.")
        except Exception:
            pass
        raise


if __name__ == "__main__":
    main()
