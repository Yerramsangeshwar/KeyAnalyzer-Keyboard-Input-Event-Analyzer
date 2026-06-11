"""
Keyboard Input Event Analyzer
Educational desktop application for analyzing keyboard input events
within its own application window only.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import os
import time
import threading
import uuid
from datetime import datetime
from collections import Counter
import json

# ── Try importing matplotlib for charts ──
try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    import matplotlib
    matplotlib.use('TkAgg')
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


# ══════════════════════════════════════════
#  DATA MODEL
# ══════════════════════════════════════════

class KeyEvent:
    def __init__(self, key: str, category: str, session_id: str):
        self.timestamp = datetime.now().isoformat(timespec='milliseconds')
        self.key = key
        self.category = category
        self.session_id = session_id
        self.epoch = time.time()


class SessionStats:
    def __init__(self):
        self.reset()

    def reset(self):
        self.events: list[KeyEvent] = []
        self.start_time: float = None
        self.pause_time: float = None
        self.total_paused: float = 0.0
        self.session_id: str = str(uuid.uuid4())[:8].upper()

    def add_event(self, event: KeyEvent):
        self.events.append(event)

    @property
    def total_keys(self) -> int:
        return len(self.events)

    @property
    def elapsed_seconds(self) -> float:
        if self.start_time is None:
            return 0.0
        end = time.time()
        paused = self.total_paused
        return max(0.0, (end - self.start_time) - paused)

    @property
    def wpm(self) -> float:
        """Rolling WPM over last 60 seconds (5 chars = 1 word)"""
        now = time.time()
        recent = [e for e in self.events if now - e.epoch <= 60]
        minutes = min(self.elapsed_seconds, 60) / 60
        if minutes < 0.01:
            return 0.0
        return round((len(recent) / 5) / minutes, 1)

    @property
    def key_frequency(self) -> Counter:
        return Counter(e.key for e in self.events)

    @property
    def category_counts(self) -> Counter:
        return Counter(e.category for e in self.events)

    def format_duration(self) -> str:
        s = int(self.elapsed_seconds)
        h, rem = divmod(s, 3600)
        m, sec = divmod(rem, 60)
        return f"{h:02d}:{m:02d}:{sec:02d}"


# ══════════════════════════════════════════
#  KEY CATEGORIZER
# ══════════════════════════════════════════

class KeyCategorizer:
    MODIFIERS = {'shift_l','shift_r','control_l','control_r','alt_l','alt_r',
                 'caps_lock','num_lock','scroll_lock','shift','ctrl','alt','win'}
    FUNCTION  = {f'f{i}' for i in range(1, 13)}
    NAVIGATION= {'left','right','up','down','home','end','prior','next',
                 'insert','delete','escape','tab','return','backspace','space'}
    SPECIAL   = {'print','pause','menu','apps'}

    @classmethod
    def categorize(cls, key_name: str) -> str:
        k = key_name.lower()
        if k in cls.MODIFIERS:   return 'Modifier'
        if k in cls.FUNCTION:    return 'Function'
        if k in cls.NAVIGATION:  return 'Navigation'
        if k in cls.SPECIAL:     return 'Special'
        if len(k) == 1:
            if k.isalpha():      return 'Alpha'
            if k.isdigit():      return 'Numeric'
            return 'Punctuation'
        return 'Other'

    @classmethod
    def display_name(cls, key_name: str) -> str:
        mapping = {
            'return': '⏎ Enter', 'backspace': '⌫ Backspace',
            'space': '␣ Space', 'tab': '⇥ Tab',
            'escape': 'Esc', 'shift_l': '⇧ Shift L',
            'shift_r': '⇧ Shift R', 'control_l': 'Ctrl L',
            'control_r': 'Ctrl R', 'alt_l': 'Alt L',
            'alt_r': 'Alt R', 'caps_lock': 'Caps Lock',
            'delete': 'Del', 'insert': 'Ins',
            'prior': 'Page Up', 'next': 'Page Down',
            'left': '← Left', 'right': '→ Right',
            'up': '↑ Up', 'down': '↓ Down',
            'home': 'Home', 'end': 'End',
        }
        return mapping.get(key_name.lower(), key_name)


# ══════════════════════════════════════════
#  FILE MANAGER
# ══════════════════════════════════════════

class FileManager:
    def __init__(self):
        self.output_dir = os.path.join(os.path.expanduser('~'), 'KeyAnalyzer')
        os.makedirs(self.output_dir, exist_ok=True)

    def save_csv(self, stats: SessionStats, filepath: str = None) -> str:
        if not filepath:
            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            filepath = os.path.join(self.output_dir, f'session_{stats.session_id}_{ts}.csv')
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Key', 'Category', 'Session ID'])
                for e in stats.events:
                    writer.writerow([e.timestamp, e.key, e.category, e.session_id])
            return filepath
        except PermissionError:
            raise RuntimeError(f"Permission denied: cannot write to {filepath}")
        except OSError as ex:
            raise RuntimeError(f"File error: {ex}")

    def save_summary(self, stats: SessionStats, filepath: str = None) -> str:
        if not filepath:
            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            filepath = os.path.join(self.output_dir, f'summary_{stats.session_id}_{ts}.txt')
        freq = stats.key_frequency.most_common(10)
        cats = stats.category_counts
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=" * 50 + "\n")
                f.write("  KEYBOARD INPUT EVENT ANALYZER — SESSION REPORT\n")
                f.write("=" * 50 + "\n\n")
                f.write(f"Session ID    : {stats.session_id}\n")
                f.write(f"Date          : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Duration      : {stats.format_duration()}\n")
                f.write(f"Total Keys    : {stats.total_keys}\n")
                f.write(f"Avg WPM       : {stats.wpm}\n\n")
                f.write("── TOP 10 KEYS ──\n")
                for key, count in freq:
                    bar = '█' * min(count, 30)
                    f.write(f"  {KeyCategorizer.display_name(key):<18} {count:>4}  {bar}\n")
                f.write("\n── KEY CATEGORIES ──\n")
                for cat, count in cats.most_common():
                    pct = (count / stats.total_keys * 100) if stats.total_keys else 0
                    f.write(f"  {cat:<14} {count:>4}  ({pct:.1f}%)\n")
            return filepath
        except OSError as ex:
            raise RuntimeError(f"File error: {ex}")


# ══════════════════════════════════════════
#  CONSENT DIALOG
# ══════════════════════════════════════════

class ConsentDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.result = False
        self.title("Privacy Notice & User Consent")
        self.resizable(False, False)
        self.configure(bg='#1a1f2e')
        self.grab_set()

        # Center on parent
        self.geometry("560x480")
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 560) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 480) // 2
        self.geometry(f"+{x}+{y}")

        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg='#2563eb', pady=16)
        hdr.pack(fill='x')
        tk.Label(hdr, text="🔒  Privacy Notice", font=('Inter', 15, 'bold'),
                 fg='white', bg='#2563eb').pack()

        # Notice text
        frame = tk.Frame(self, bg='#1a1f2e', padx=24, pady=16)
        frame.pack(fill='both', expand=True)

        notice = (
            "This application captures keyboard input events ONLY while this\n"
            "window is active and in focus. It does NOT:\n\n"
            "  ✗  Monitor keystrokes in other applications\n"
            "  ✗  Run in the background or as a system service\n"
            "  ✗  Transmit any data over a network\n"
            "  ✗  Capture passwords or sensitive fields\n\n"
            "It DOES:\n\n"
            "  ✓  Record keys pressed within this window only\n"
            "  ✓  Save data locally to your chosen folder\n"
            "  ✓  Show you all captured data in real time\n"
            "  ✓  Allow you to export or delete data at any time\n\n"
            "Data is saved as plain CSV/TXT files on your device.\n"
            "No data leaves your computer under any circumstances."
        )

        txt = tk.Text(frame, font=('Consolas', 10), bg='#111827', fg='#a8b8d0',
                      relief='flat', bd=0, wrap='word', height=14, padx=12, pady=10,
                      state='normal')
        txt.insert('1.0', notice)
        txt.config(state='disabled')
        txt.pack(fill='both', expand=True)

        # Consent checkbox
        self.consent_var = tk.BooleanVar()
        chk_frame = tk.Frame(self, bg='#1a1f2e', padx=24, pady=8)
        chk_frame.pack(fill='x')
        chk = tk.Checkbutton(chk_frame, text="I have read and understand this notice. I consent to keyboard input logging.",
                             variable=self.consent_var, bg='#1a1f2e', fg='#f0f4ff',
                             selectcolor='#2563eb', activebackground='#1a1f2e',
                             activeforeground='#f0f4ff', font=('Inter', 10),
                             command=self._toggle)
        chk.pack(anchor='w')

        # Buttons
        btn_frame = tk.Frame(self, bg='#1a1f2e', padx=24, pady=12)
        btn_frame.pack(fill='x')

        self.proceed_btn = tk.Button(btn_frame, text="Start Session →",
                                     font=('Inter', 11, 'bold'),
                                     bg='#374151', fg='#6b7280',
                                     relief='flat', padx=20, pady=10,
                                     state='disabled', cursor='arrow',
                                     command=self._accept)
        self.proceed_btn.pack(side='right', padx=(8, 0))

        tk.Button(btn_frame, text="Cancel", font=('Inter', 11),
                  bg='#374151', fg='#9ca3af', relief='flat',
                  padx=20, pady=10, cursor='hand2',
                  command=self.destroy).pack(side='right')

    def _toggle(self):
        if self.consent_var.get():
            self.proceed_btn.config(bg='#2563eb', fg='white',
                                    state='normal', cursor='hand2')
        else:
            self.proceed_btn.config(bg='#374151', fg='#6b7280',
                                    state='disabled', cursor='arrow')

    def _accept(self):
        self.result = True
        self.destroy()


# ══════════════════════════════════════════
#  MAIN APPLICATION
# ══════════════════════════════════════════

class KeyAnalyzerApp(tk.Tk):

    COLORS = {
        'bg':       '#06080f',
        'bg2':      '#0c1018',
        'bg3':      '#111827',
        'bg4':      '#1a2235',
        'blue':     '#3b82f6',
        'blue2':    '#60a5fa',
        'green':    '#10b981',
        'green2':   '#34d399',
        'red':      '#f43f5e',
        'red2':     '#fb7185',
        'yellow':   '#eab308',
        'purple':   '#a855f7',
        'text':     '#f0f4ff',
        'text2':    '#a8b8d0',
        'muted':    '#4a5a70',
        'border':   '#1f2d42',
    }

    CAT_COLORS = {
        'Alpha':      '#3b82f6',
        'Numeric':    '#eab308',
        'Punctuation':'#a855f7',
        'Modifier':   '#f97316',
        'Function':   '#06b6d4',
        'Navigation': '#10b981',
        'Special':    '#f43f5e',
        'Other':      '#6b7280',
    }

    def __init__(self):
        super().__init__()
        self.title("Keyboard Input Event Analyzer")
        self.geometry("1100x760")
        self.minsize(900, 640)
        self.configure(bg=self.COLORS['bg'])

        self.stats    = SessionStats()
        self.file_mgr = FileManager()
        self.logging  = False
        self.paused   = False
        self._buffer  = []
        self._buffer_lock = threading.Lock()
        self._auto_save_interval = 30  # seconds

        self._build_ui()
        self._update_clock()
        self._schedule_autosave()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── UI BUILD ──────────────────────────

    def _build_ui(self):
        c = self.COLORS

        # ── HEADER ──
        header = tk.Frame(self, bg=c['bg2'], pady=0)
        header.pack(fill='x')

        # top accent line
        tk.Frame(header, bg=c['blue'], height=3).pack(fill='x')

        inner_hdr = tk.Frame(header, bg=c['bg2'], padx=24, pady=14)
        inner_hdr.pack(fill='x')

        tk.Label(inner_hdr, text="⌨  KeyAnalyzer",
                 font=('Inter', 18, 'bold'), fg=c['text'],
                 bg=c['bg2']).pack(side='left')

        tk.Label(inner_hdr, text="Keyboard Input Event Analyzer  •  Educational Tool",
                 font=('Inter', 10), fg=c['muted'],
                 bg=c['bg2']).pack(side='left', padx=16)

        # status indicator (right side)
        self.status_frame = tk.Frame(inner_hdr, bg=c['bg2'])
        self.status_frame.pack(side='right')

        self.status_dot = tk.Label(self.status_frame, text="●",
                                   font=('Inter', 14), fg=c['muted'],
                                   bg=c['bg2'])
        self.status_dot.pack(side='left')

        self.status_lbl = tk.Label(self.status_frame, text="IDLE",
                                   font=('Inter', 10, 'bold'),
                                   fg=c['muted'], bg=c['bg2'])
        self.status_lbl.pack(side='left', padx=(4, 0))

        self.session_lbl = tk.Label(inner_hdr, text="Session: —",
                                    font=('Consolas', 10), fg=c['muted'],
                                    bg=c['bg2'])
        self.session_lbl.pack(side='right', padx=16)

        # ── CONTROL BAR ──
        ctrl = tk.Frame(self, bg=c['bg3'], padx=20, pady=12)
        ctrl.pack(fill='x')

        btn_cfg = [
            ('▶  Start',   c['green'],  '#065f46', self._start_logging,  'start_btn'),
            ('⏸  Pause',   c['yellow'], '#854d0e', self._pause_logging,  'pause_btn'),
            ('⏹  Stop',    c['red'],    '#9f1239', self._stop_logging,   'stop_btn'),
            ('🗑  Clear',   c['muted'],  '#374151', self._clear_session,  'clear_btn'),
        ]

        for text, fg, bg_hover, cmd, attr in btn_cfg:
            btn = tk.Button(ctrl, text=text, font=('Inter', 10, 'bold'),
                            bg=c['bg4'], fg=fg, relief='flat',
                            padx=16, pady=8, cursor='hand2', command=cmd)
            btn.pack(side='left', padx=(0, 8))
            setattr(self, attr, btn)

        # separator
        tk.Frame(ctrl, bg=c['border'], width=1).pack(side='left', fill='y', padx=8)

        tk.Button(ctrl, text="💾  Export CSV", font=('Inter', 10, 'bold'),
                  bg=c['bg4'], fg=c['blue2'], relief='flat',
                  padx=16, pady=8, cursor='hand2',
                  command=self._export_csv).pack(side='left', padx=(0, 8))

        tk.Button(ctrl, text="📊  Summary", font=('Inter', 10, 'bold'),
                  bg=c['bg4'], fg=c['purple'], relief='flat',
                  padx=16, pady=8, cursor='hand2',
                  command=self._show_summary).pack(side='left', padx=(0, 8))

        tk.Button(ctrl, text="📁  Open Folder", font=('Inter', 10, 'bold'),
                  bg=c['bg4'], fg=c['text2'], relief='flat',
                  padx=16, pady=8, cursor='hand2',
                  command=self._open_folder).pack(side='left')

        # clock
        self.clock_lbl = tk.Label(ctrl, text="00:00:00",
                                  font=('Consolas', 13, 'bold'),
                                  fg=c['blue2'], bg=c['bg3'])
        self.clock_lbl.pack(side='right')

        tk.Label(ctrl, text="Duration:",
                 font=('Inter', 10), fg=c['muted'],
                 bg=c['bg3']).pack(side='right', padx=(0, 6))

        self._update_btn_states()

        # ── MAIN CONTENT ──
        content = tk.Frame(self, bg=c['bg'])
        content.pack(fill='both', expand=True, padx=20, pady=16)
        content.columnconfigure(0, weight=3)
        content.columnconfigure(1, weight=2)
        content.rowconfigure(0, weight=1)

        # LEFT PANEL
        left = tk.Frame(content, bg=c['bg'])
        left.grid(row=0, column=0, sticky='nsew', padx=(0, 10))
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)

        # Stats row
        stats_row = tk.Frame(left, bg=c['bg'])
        stats_row.grid(row=0, column=0, sticky='ew', pady=(0, 10))

        self._stat_cards = {}
        stats_data = [
            ('total_keys', 'Total Keys', '0', c['blue2']),
            ('wpm',        'WPM',        '0', c['green2']),
            ('session',    'Session',    '—', c['purple']),
            ('unique',     'Unique Keys','0', c['yellow']),
        ]

        for i, (key, label, val, color) in enumerate(stats_data):
            card = tk.Frame(stats_row, bg=c['bg3'],
                            padx=14, pady=10,
                            relief='flat', bd=0)
            card.grid(row=0, column=i, sticky='ew', padx=(0 if i == 0 else 6, 0))
            stats_row.columnconfigure(i, weight=1)

            tk.Frame(card, bg=color, height=3).pack(fill='x')
            val_lbl = tk.Label(card, text=val, font=('Consolas', 20, 'bold'),
                               fg=color, bg=c['bg3'])
            val_lbl.pack(pady=(6, 2))
            tk.Label(card, text=label, font=('Inter', 9),
                     fg=c['muted'], bg=c['bg3']).pack()
            self._stat_cards[key] = val_lbl

        # Live feed
        feed_frame = tk.Frame(left, bg=c['bg3'])
        feed_frame.grid(row=1, column=0, sticky='nsew')

        feed_hdr = tk.Frame(feed_frame, bg=c['bg4'], padx=14, pady=10)
        feed_hdr.pack(fill='x')
        tk.Label(feed_hdr, text="● Live Key Feed",
                 font=('Inter', 11, 'bold'),
                 fg=c['text'], bg=c['bg4']).pack(side='left')
        tk.Label(feed_hdr, text="Real-time keystroke log",
                 font=('Inter', 9), fg=c['muted'],
                 bg=c['bg4']).pack(side='left', padx=10)

        # Feed text area
        feed_inner = tk.Frame(feed_frame, bg=c['bg3'], padx=4, pady=4)
        feed_inner.pack(fill='both', expand=True)

        self.feed_txt = tk.Text(feed_inner,
                                font=('Consolas', 11),
                                bg=c['bg2'], fg=c['text2'],
                                relief='flat', bd=0,
                                wrap='word',
                                state='disabled',
                                padx=12, pady=8)
        self.feed_txt.pack(side='left', fill='both', expand=True)

        scrollbar = ttk.Scrollbar(feed_inner, command=self.feed_txt.yview)
        scrollbar.pack(side='right', fill='y')
        self.feed_txt.config(yscrollcommand=scrollbar.set)

        # Configure tags for categories
        for cat, color in self.CAT_COLORS.items():
            self.feed_txt.tag_config(cat, foreground=color)
        self.feed_txt.tag_config('timestamp', foreground=c['muted'])
        self.feed_txt.tag_config('header', foreground=c['blue2'], font=('Consolas', 11, 'bold'))

        # RIGHT PANEL
        right = tk.Frame(content, bg=c['bg'])
        right.grid(row=0, column=1, sticky='nsew')
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)

        notebook = ttk.Notebook(right)
        notebook.pack(fill='both', expand=True)

        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TNotebook', background=c['bg3'], borderwidth=0)
        style.configure('TNotebook.Tab', background=c['bg4'], foreground=c['text2'],
                        padding=[12, 8], font=('Inter', 10, 'bold'))
        style.map('TNotebook.Tab', background=[('selected', c['blue'])],
                  foreground=[('selected', 'white')])

        # ── Frequency Tab ──
        freq_tab = tk.Frame(notebook, bg=c['bg3'])
        notebook.add(freq_tab, text='📊 Frequency')
        self._build_freq_tab(freq_tab)

        # ── Categories Tab ──
        cat_tab = tk.Frame(notebook, bg=c['bg3'])
        notebook.add(cat_tab, text='🏷 Categories')
        self._build_cat_tab(cat_tab)

        # ── Session Tab ──
        sess_tab = tk.Frame(notebook, bg=c['bg3'])
        notebook.add(sess_tab, text='📋 Session')
        self._build_session_tab(sess_tab)

        # ── STATUS BAR ──
        statusbar = tk.Frame(self, bg=c['bg4'], pady=6)
        statusbar.pack(fill='x', side='bottom')
        tk.Frame(statusbar, bg=c['border'], height=1).pack(fill='x', side='top')
        self.statusbar_lbl = tk.Label(statusbar,
                                      text="Ready — Press Start to begin a new logging session.",
                                      font=('Inter', 9), fg=c['muted'],
                                      bg=c['bg4'], padx=16)
        self.statusbar_lbl.pack(side='left')

        self.privacy_lbl = tk.Label(statusbar,
                                    text="🔒 Captures input within this window only",
                                    font=('Inter', 9), fg=c['green'],
                                    bg=c['bg4'], padx=16)
        self.privacy_lbl.pack(side='right')

    def _build_freq_tab(self, parent):
        c = self.COLORS
        tk.Label(parent, text="Top Keys by Frequency",
                 font=('Inter', 10, 'bold'), fg=c['text2'],
                 bg=c['bg3'], padx=12, pady=10).pack(anchor='w')

        self.freq_frame = tk.Frame(parent, bg=c['bg3'])
        self.freq_frame.pack(fill='both', expand=True, padx=8, pady=4)
        self._draw_freq_bars()

    def _build_cat_tab(self, parent):
        c = self.COLORS
        tk.Label(parent, text="Key Category Breakdown",
                 font=('Inter', 10, 'bold'), fg=c['text2'],
                 bg=c['bg3'], padx=12, pady=10).pack(anchor='w')

        self.cat_frame = tk.Frame(parent, bg=c['bg3'])
        self.cat_frame.pack(fill='both', expand=True, padx=8, pady=4)
        self._draw_cat_bars()

    def _build_session_tab(self, parent):
        c = self.COLORS
        self.session_info = tk.Text(parent, font=('Consolas', 11),
                                    bg=c['bg2'], fg=c['text2'],
                                    relief='flat', bd=0, padx=14, pady=12,
                                    state='disabled', wrap='word')
        self.session_info.pack(fill='both', expand=True)
        self._update_session_tab()

    # ── CONTROLS ──────────────────────────

    def _start_logging(self):
        dlg = ConsentDialog(self)
        self.wait_window(dlg)
        if not dlg.result:
            return

        self.stats.reset()
        self.stats.start_time = time.time()
        self.logging = True
        self.paused = False

        self._set_status("LOGGING", self.COLORS['green'], "● LOGGING ACTIVE")
        self._update_btn_states()
        self._set_statusbar("Logging active — type in this window to capture keystrokes.")
        self.session_lbl.config(text=f"Session: {self.stats.session_id}")

        self._append_feed(f"─── Session {self.stats.session_id} started ───\n", 'header')
        self.bind('<Key>', self._on_key)
        self.focus_force()

    def _pause_logging(self):
        if not self.logging:
            return
        if not self.paused:
            self.paused = True
            self.stats.pause_time = time.time()
            self.pause_btn.config(text='▶  Resume')
            self._set_status("PAUSED", self.COLORS['yellow'], "⏸ PAUSED")
            self._set_statusbar("Session paused — press Resume to continue.")
            self._append_feed("─── Paused ───\n", 'timestamp')
        else:
            self.paused = False
            paused_for = time.time() - self.stats.pause_time
            self.stats.total_paused += paused_for
            self.pause_btn.config(text='⏸  Pause')
            self._set_status("LOGGING", self.COLORS['green'], "● LOGGING ACTIVE")
            self._set_statusbar("Logging resumed.")
            self._append_feed("─── Resumed ───\n", 'timestamp')

    def _stop_logging(self):
        if not self.logging:
            return
        self.logging = False
        self.paused = False
        self.unbind('<Key>')
        self._set_status("STOPPED", self.COLORS['red2'], "■ STOPPED")
        self._update_btn_states()
        self._append_feed(f"─── Session {self.stats.session_id} ended — {self.stats.total_keys} keys captured ───\n", 'header')

        # Auto-save
        if self.stats.total_keys > 0:
            try:
                csv_path = self.file_mgr.save_csv(self.stats)
                sum_path = self.file_mgr.save_summary(self.stats)
                self._set_statusbar(f"Saved: {os.path.basename(csv_path)}")
                self._show_stop_summary(csv_path, sum_path)
            except RuntimeError as e:
                messagebox.showerror("Save Error", str(e))
        else:
            self._set_statusbar("Session stopped — no keys were captured.")

        self._update_stats_display()

    def _clear_session(self):
        if self.logging:
            messagebox.showwarning("Active Session", "Stop logging before clearing.")
            return
        if messagebox.askyesno("Clear Session", "Clear the current session display?\n(Saved files are not affected.)"):
            self.stats.reset()
            self.feed_txt.config(state='normal')
            self.feed_txt.delete('1.0', 'end')
            self.feed_txt.config(state='disabled')
            self._update_stats_display()
            self._draw_freq_bars()
            self._draw_cat_bars()
            self._update_session_tab()
            self.session_lbl.config(text="Session: —")
            self._set_status("IDLE", self.COLORS['muted'], "● IDLE")
            self._set_statusbar("Session cleared.")

    # ── KEY HANDLER ───────────────────────

    def _on_key(self, event):
        if not self.logging or self.paused:
            return

        raw = event.keysym or event.char or 'unknown'
        # Display name
        display = KeyCategorizer.display_name(raw)
        category = KeyCategorizer.categorize(raw)

        ev = KeyEvent(key=raw, category=category, session_id=self.stats.session_id)
        self.stats.add_event(ev)

        # Feed
        ts = datetime.now().strftime('%H:%M:%S.%f')[:12]
        line = f"[{ts}]  "
        self._append_feed(line, 'timestamp')
        self._append_feed(f"{display:<20}", category)
        self._append_feed(f"  {category}\n", 'timestamp')

        # Update every 5 keys to avoid UI lag
        if self.stats.total_keys % 5 == 0:
            self._update_stats_display()

    # ── EXPORT ────────────────────────────

    def _export_csv(self):
        if self.stats.total_keys == 0:
            messagebox.showinfo("No Data", "No keystrokes captured yet.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension='.csv',
            filetypes=[('CSV Files', '*.csv'), ('All Files', '*.*')],
            initialfile=f'session_{self.stats.session_id}.csv',
            initialdir=self.file_mgr.output_dir
        )
        if path:
            try:
                self.file_mgr.save_csv(self.stats, path)
                self._set_statusbar(f"Exported: {path}")
                messagebox.showinfo("Export Complete", f"CSV saved to:\n{path}")
            except RuntimeError as e:
                messagebox.showerror("Export Error", str(e))

    def _show_summary(self):
        if self.stats.total_keys == 0:
            messagebox.showinfo("No Data", "No keystrokes to summarize yet.")
            return

        win = tk.Toplevel(self)
        win.title("Session Summary")
        win.geometry("500x520")
        win.configure(bg=self.COLORS['bg2'])
        win.grab_set()

        c = self.COLORS
        tk.Frame(win, bg=c['blue'], height=3).pack(fill='x')

        tk.Label(win, text="Session Summary",
                 font=('Inter', 14, 'bold'), fg=c['text'],
                 bg=c['bg2'], pady=14).pack()

        txt = tk.Text(win, font=('Consolas', 11), bg=c['bg3'], fg=c['text2'],
                      relief='flat', bd=0, padx=16, pady=12, wrap='word')
        txt.pack(fill='both', expand=True, padx=16, pady=(0, 10))

        freq = self.stats.key_frequency.most_common(10)
        cats = self.stats.category_counts

        content = f"Session ID  : {self.stats.session_id}\n"
        content += f"Duration    : {self.stats.format_duration()}\n"
        content += f"Total Keys  : {self.stats.total_keys}\n"
        content += f"Unique Keys : {len(self.stats.key_frequency)}\n"
        content += f"Current WPM : {self.stats.wpm}\n\n"
        content += "── TOP 10 KEYS ──────────────────\n"
        for key, count in freq:
            bar = '█' * min(count, 20)
            content += f"  {KeyCategorizer.display_name(key):<18} {count:>4}  {bar}\n"
        content += "\n── CATEGORIES ───────────────────\n"
        for cat, count in cats.most_common():
            pct = (count / self.stats.total_keys * 100) if self.stats.total_keys else 0
            content += f"  {cat:<14} {count:>4}  ({pct:.1f}%)\n"

        txt.insert('1.0', content)
        txt.config(state='disabled')

        btn_frame = tk.Frame(win, bg=c['bg2'], pady=10)
        btn_frame.pack(fill='x', padx=16)

        tk.Button(btn_frame, text="Export Summary TXT",
                  font=('Inter', 10, 'bold'), bg=c['blue'], fg='white',
                  relief='flat', padx=16, pady=8, cursor='hand2',
                  command=lambda: self._save_summary_from_dialog(win)).pack(side='left')

        tk.Button(btn_frame, text="Close", font=('Inter', 10),
                  bg=c['bg4'], fg=c['text2'], relief='flat',
                  padx=16, pady=8, cursor='hand2',
                  command=win.destroy).pack(side='right')

    def _save_summary_from_dialog(self, parent):
        path = filedialog.asksaveasfilename(
            defaultextension='.txt',
            filetypes=[('Text Files', '*.txt')],
            initialfile=f'summary_{self.stats.session_id}.txt',
            initialdir=self.file_mgr.output_dir
        )
        if path:
            try:
                self.file_mgr.save_summary(self.stats, path)
                messagebox.showinfo("Saved", f"Summary saved to:\n{path}", parent=parent)
            except RuntimeError as e:
                messagebox.showerror("Error", str(e), parent=parent)

    def _show_stop_summary(self, csv_path, sum_path):
        msg = (f"Session {self.stats.session_id} complete!\n\n"
               f"Keys captured : {self.stats.total_keys}\n"
               f"Duration      : {self.stats.format_duration()}\n"
               f"Avg WPM       : {self.stats.wpm}\n\n"
               f"Files saved:\n• {os.path.basename(csv_path)}\n• {os.path.basename(sum_path)}")
        messagebox.showinfo("Session Complete", msg)

    def _open_folder(self):
        os.startfile(self.file_mgr.output_dir) if os.name == 'nt' else \
            os.system(f'open "{self.file_mgr.output_dir}"' if os.name == 'posix' and os.uname().sysname == 'Darwin'
                      else f'xdg-open "{self.file_mgr.output_dir}"')

    # ── UI HELPERS ────────────────────────

    def _append_feed(self, text: str, tag: str = None):
        self.feed_txt.config(state='normal')
        if tag:
            self.feed_txt.insert('end', text, tag)
        else:
            self.feed_txt.insert('end', text)
        self.feed_txt.see('end')
        # Keep max 500 lines
        lines = int(self.feed_txt.index('end-1c').split('.')[0])
        if lines > 500:
            self.feed_txt.delete('1.0', '50.0')
        self.feed_txt.config(state='disabled')

    def _set_status(self, state: str, color: str, label: str):
        self.status_dot.config(fg=color)
        self.status_lbl.config(text=label, fg=color)

    def _set_statusbar(self, msg: str):
        self.statusbar_lbl.config(text=msg)

    def _update_btn_states(self):
        if self.logging:
            self.start_btn.config(state='disabled', fg=self.COLORS['muted'])
            self.pause_btn.config(state='normal',   fg=self.COLORS['yellow'])
            self.stop_btn.config(state='normal',    fg=self.COLORS['red'])
        else:
            self.start_btn.config(state='normal',   fg=self.COLORS['green'])
            self.pause_btn.config(state='disabled', fg=self.COLORS['muted'], text='⏸  Pause')
            self.stop_btn.config(state='disabled',  fg=self.COLORS['muted'])

    def _update_stats_display(self):
        self._stat_cards['total_keys'].config(text=str(self.stats.total_keys))
        self._stat_cards['wpm'].config(text=str(self.stats.wpm))
        self._stat_cards['session'].config(text=self.stats.session_id)
        self._stat_cards['unique'].config(text=str(len(self.stats.key_frequency)))
        self._draw_freq_bars()
        self._draw_cat_bars()
        self._update_session_tab()

    def _draw_freq_bars(self):
        for w in self.freq_frame.winfo_children():
            w.destroy()
        c = self.COLORS
        freq = self.stats.key_frequency.most_common(12)
        if not freq:
            tk.Label(self.freq_frame, text="No data yet",
                     font=('Inter', 10), fg=c['muted'],
                     bg=c['bg3']).pack(pady=20)
            return
        max_count = freq[0][1] if freq else 1
        for key, count in freq:
            row = tk.Frame(self.freq_frame, bg=c['bg3'])
            row.pack(fill='x', pady=2)
            tk.Label(row, text=KeyCategorizer.display_name(key),
                     font=('Consolas', 10), fg=c['text2'],
                     bg=c['bg3'], width=18, anchor='w').pack(side='left')
            cat = KeyCategorizer.categorize(key)
            bar_color = self.CAT_COLORS.get(cat, c['blue'])
            bar_w = max(4, int((count / max_count) * 140))
            bar = tk.Frame(row, bg=bar_color, height=14, width=bar_w)
            bar.pack(side='left', padx=(4, 6))
            tk.Label(row, text=str(count),
                     font=('Consolas', 10), fg=c['muted'],
                     bg=c['bg3']).pack(side='left')

    def _draw_cat_bars(self):
        for w in self.cat_frame.winfo_children():
            w.destroy()
        c = self.COLORS
        cats = self.stats.category_counts
        total = self.stats.total_keys
        if not cats:
            tk.Label(self.cat_frame, text="No data yet",
                     font=('Inter', 10), fg=c['muted'],
                     bg=c['bg3']).pack(pady=20)
            return
        for cat, count in cats.most_common():
            pct = (count / total * 100) if total else 0
            color = self.CAT_COLORS.get(cat, c['blue'])
            row = tk.Frame(self.cat_frame, bg=c['bg3'])
            row.pack(fill='x', pady=3)
            tk.Label(row, text=cat, font=('Inter', 10, 'bold'),
                     fg=color, bg=c['bg3'], width=14, anchor='w').pack(side='left')
            bar_w = max(4, int(pct * 1.6))
            tk.Frame(row, bg=color, height=12, width=bar_w).pack(side='left', padx=4)
            tk.Label(row, text=f"{count}  ({pct:.1f}%)",
                     font=('Consolas', 10), fg=c['muted'],
                     bg=c['bg3']).pack(side='left')

    def _update_session_tab(self):
        c = self.COLORS
        self.session_info.config(state='normal')
        self.session_info.delete('1.0', 'end')
        content = (
            f"Session ID   : {self.stats.session_id}\n"
            f"Status       : {'LOGGING' if self.logging and not self.paused else 'PAUSED' if self.paused else 'IDLE'}\n"
            f"Duration     : {self.stats.format_duration()}\n"
            f"Total Keys   : {self.stats.total_keys}\n"
            f"Unique Keys  : {len(self.stats.key_frequency)}\n"
            f"Current WPM  : {self.stats.wpm}\n\n"
            f"Output Dir   :\n{self.file_mgr.output_dir}\n\n"
            f"Last Key     : {KeyCategorizer.display_name(self.stats.events[-1].key) if self.stats.events else '—'}\n"
        )
        self.session_info.insert('1.0', content)
        self.session_info.config(state='disabled')

    # ── TIMERS ────────────────────────────

    def _update_clock(self):
        self.clock_lbl.config(text=self.stats.format_duration())
        if self.logging and self.stats.total_keys % 15 == 0 and self.stats.total_keys > 0:
            self._stat_cards['wpm'].config(text=str(self.stats.wpm))
        self.after(1000, self._update_clock)

    def _schedule_autosave(self):
        if self.logging and not self.paused and self.stats.total_keys > 0:
            try:
                self.file_mgr.save_csv(self.stats)
            except RuntimeError:
                pass
        self.after(self._auto_save_interval * 1000, self._schedule_autosave)

    # ── CLOSE ─────────────────────────────

    def _on_close(self):
        if self.logging and self.stats.total_keys > 0:
            if messagebox.askyesno("Exit", "A session is active. Save data before exiting?"):
                try:
                    self.file_mgr.save_csv(self.stats)
                    self.file_mgr.save_summary(self.stats)
                except RuntimeError:
                    pass
        self.destroy()


# ══════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════

if __name__ == '__main__':
    app = KeyAnalyzerApp()
    app.mainloop()
