# ⌨ KeyAnalyzer — Keyboard Input Event Analyzer

A professional educational desktop application that captures and analyzes keyboard input events **exclusively within its own window**.

---

## Features

- **Real-time key feed** — see every keystroke as it happens with timestamps
- **Statistics dashboard** — total keys, WPM, unique keys, session ID
- **Key frequency bars** — visual bar chart of most-used keys
- **Category breakdown** — Alpha, Numeric, Modifier, Function, Navigation, Special
- **Session controls** — Start, Pause/Resume, Stop, Clear
- **Export** — CSV export and plain-text summary report
- **Auto-save** — saves every 30 seconds automatically
- **Privacy-first** — explicit consent dialog before every session, captures only within window

---

## Requirements

- Python 3.8 or higher
- Tkinter (included with standard Python on Windows/macOS)
- No external packages required

### Optional (for enhanced charts)
```bash
pip install matplotlib
```

---

## How to Run

```bash
# 1. Go to the project folder
cd KeyAnalyzer

# 2. Run the application
python main.py
```

---

## How to Use

1. Launch the app — it opens a dark-themed desktop window
2. Click **▶ Start** — read and accept the privacy notice
3. **Type anything** in the window — keystrokes are captured in real time
4. Watch the live feed, stats cards, and frequency bars update
5. Click **⏸ Pause** to temporarily suspend logging
6. Click **⏹ Stop** to end the session — files are saved automatically
7. Click **💾 Export CSV** to manually export at any time
8. Click **📊 Summary** to view and export a text summary report
9. Click **📁 Open Folder** to open the output directory

---

## Output Files

Files are saved to: `~/KeyAnalyzer/`

| File | Format | Contents |
|---|---|---|
| `session_XXXX_timestamp.csv` | CSV | Timestamp, Key, Category, Session ID |
| `summary_XXXX_timestamp.txt` | TXT | Full stats report with frequency bars |

---

## Privacy Design

- Keyboard events are bound **only** to this application window
- No system-wide hooks or background monitoring
- No network calls — fully offline
- All data stays on your device
- Consent dialog required before every session
- Persistent "LOGGING ACTIVE" indicator while capturing

---

## Project Structure

```
KeyAnalyzer/
├── main.py        # Full application (single file)
└── README.md      # This file
```
