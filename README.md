<div align="center">

# Telegram Downloader (`v3.10.0`)

**High-performance asynchronous Telegram media downloader & manager — CLI TUI and native Windows Desktop GUI**

[![Version](https://img.shields.io/badge/version-3.10.0-0088cc?style=flat-square)](https://github.com/Alex-0099/Telegram-dl/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-Flet-EC4899?style=flat-square)](https://flet.dev/)
[![Library](https://img.shields.io/badge/MTProto-Telethon-26A5E4?style=flat-square&logo=telegram&logoColor=white)](https://docs.telethon.dev/)
[![License](https://img.shields.io/badge/license-MIT-10B981?style=flat-square)](LICENSE)

Download photos, videos, documents, audio, voice notes, and stickers from public & private chats, channels, groups, forum topics, and bots — with resumable chunk downloads, live monitoring, scheduled queues, cloud sync, offline search, and HTML galleries.

[Releases](https://github.com/Alex-0099/Telegram-dl/releases/latest) • [Features](#-features) • [Quick Start](#-quick-start) • [Architecture](#-project-structure) • [Testing & CI](#-testing--quality-checks)

</div>

---

## ✨ What's New in `v3.10.0`

A comprehensive **4-wave architectural hardening** release focused on reliability, data integrity, concurrency safety, security, and maintainability:

- **Fixed Full-Chat Worker Drain:** `download_full()` now drains all queued and in-flight downloads cleanly on normal completion instead of cancelling workers prematurely.
- **Fixed Concurrency Semaphore Bug:** Replaced the broken `_value`-based semaphore recreation check so `max_concurrent_downloads` is strictly enforced across parallel downloads.
- **Fixed Private Channel Link Parser:** Corrected regex backtracking in `utils/parser.py` so `https://t.me/c/<id>` links without a message ID resolve to `-100<id>` instead of username `'c'`.
- **Fixed Duplicate Checker & Sequential Renamer:** Duplicate deletion now removes only the exact `(chat_id, message_id)` record (never sibling chats sharing a filename), handles chat names containing commas cleanly via Python grouping, and fixes an infinite collision loop in sequential batch renaming.
- **Single Config & SQLite Ownership:** Centralized atomic, thread-safe config handling in `utils/config.py` and routed all SQLite access through `utils/archive.py` (WAL mode, context managers, cached one-time initialization).
- **Gallery XSS Hardening:** Escaped all HTML text and attribute values in generated `gallery.html` files and only emits `t.me/c/` links when a valid numeric chat ID is available.
- **Desktop GUI Lifecycle Hardening:**
  - Added **Audio** and **Voice** checkboxes in Settings so saving never clears those media types.
  - Offloaded statistics, archive search, and disk scans to background threads (`asyncio.to_thread`) to keep the UI responsive.
  - Added safe updates for unmounted tab controls and graceful task cancellation + client disconnect on window close.
  - Removed dead/unwired Settings handlers and duplicate utility code.
- **Automated Tests & CI Ratchet:** Added `pytest` + `hypothesis` property tests, `scripts/check_invariants.py`, and `.github/workflows/ci.yml`.

---

## 🌟 Features

| Area | Capabilities |
| --- | --- |
| **Download Modes** | Single message link, inclusive message range (with forum topic filtering), and full chat history scan |
| **Desktop GUI (Flet)** | 5 dark-themed tabs: **Downloader**, **Scheduler**, **Live Monitor**, **History & Stats**, and **Settings** — packaged as a console-free Windows `.exe` |
| **Terminal UI (TUI)** | Keyboard-navigable menu (`questionary`) with live countdown ticker, colorized progress bars, and `telegram-dl.bat` launcher |
| **Reliability & Speed** | Resumable `.part` downloads (4KB-aligned), configurable chunk size (up to 512KB), `FloodWait` auto-sleep, token-bucket speed limiter |
| **Live Monitor Daemon** | Real-time auto-downloads for watched channels/groups/bots with **Bot Session Grouping** and optional daily/monthly folders |
| **Scheduled Queue** | Persistent download queue (`queue.json`) with 24h scheduling and live countdown |
| **Web Galleries** | Responsive HTML galleries (`gallery.html`) with search, media/topic filters, audio/video players, and image lightbox |
| **Media Utilities** | 2-pass video compressor, video-to-GIF, audio volumizer/normalizer, MP3 extraction, WebP/TGS sticker conversion, batch renamer, folder organizer, AES-256 `.7z`/`.zip` archiving, and fast-hash duplicate finder |
| **Cloud & Mirroring** | Background **Rclone** copy/move uploads (optional local cleanup) and real-time **Telegram Mirror** forwarding |
| **Offline Search & Stats** | Search archived history by keyword, chat, or type; open files directly in OS file explorer; storage distribution & top chats dashboard |

---

## 📁 Project Structure

```text
telegram-dl/
├── .github/workflows/ci.yml     # Automated syntax, invariant, lint, and test CI
├── assets/icon.ico              # Custom Win32 DIB application icon (16×16–256×256)
├── scripts/check_invariants.py  # Architecture ratchet (SQLite, config, version checks)
├── tests/                       # pytest & hypothesis unit, async, and property tests
├── modules/
│   ├── single.py                # Single message downloader
│   ├── range.py                 # Range & forum topic downloader
│   ├── full.py                  # Concurrent full-chat history downloader
│   ├── daemon.py                # Live monitor daemon & bot session grouping
│   ├── queue_manager.py         # Persistent queue & scheduled runner
│   ├── duplicates.py            # Fast-hash & SQLite duplicate scanner/cleaner
│   ├── search.py                # Offline archive search & statistics TUI
│   ├── cloud.py                 # Rclone cloud backup & Telegram mirroring
│   └── utilities.py             # FFmpeg converters, renamer, organizer, archiver
├── utils/
│   ├── config.py                # Single source of truth for version & atomic config
│   ├── archive.py               # Sole SQLite owner (WAL mode, queries, stats)
│   ├── auth.py                  # MTProto client & session authentication
│   ├── download.py              # Core downloader, semaphore, rate limiter, metadata
│   ├── gallery_template.py      # XSS-escaped HTML/CSS/JS gallery generator
│   ├── parser.py                # Telegram link & chat identifier parser
│   └── telegram_helpers.py      # Shared format_size, chat title & entity label helpers
├── telegram-dl-gui.py           # Flet Desktop GUI entry point
├── telegram-dl.py               # CLI / TUI entry point
├── telegram-dl.bat              # Windows global launcher helper
├── build_gui.py                 # Standalone GUI executable builder (Flet + PyInstaller)
├── build.py                     # Standalone CLI executable builder (PyInstaller)
├── requirements.txt             # Runtime dependencies
├── requirements-dev.txt         # Test, property-testing & lint dependencies
└── .env.example                 # Environment variable template
```

---

## ⚡ Quick Start

### Option A — Standalone Windows Executable (Recommended)

1. Download **`Telegram-DL-GUI.exe`** from the [latest GitHub Release](https://github.com/Alex-0099/Telegram-dl/releases/latest).
2. Place it in its own folder and run it (no console window, zero setup).
3. Enter your Telegram **API ID**, **API Hash**, and phone number when prompted. Credentials and settings are stored locally in `config.json` and `telegram_dl_session.session`.

### Option B — Run from Source

1. **Get Telegram API credentials** from [my.telegram.org](https://my.telegram.org) → *API development tools*.
2. **Create `.env`** from `.env.example`:
   ```ini
   TELEGRAM_API_ID=your_api_id
   TELEGRAM_API_HASH=your_api_hash
   TELEGRAM_PHONE=+1234567890
   ```
3. **Install dependencies** (Python 3.10+):
   ```bash
   pip install -r requirements.txt
   ```
   > [!NOTE]
   > Optional external tools: **FFmpeg** (audio extraction, compression, GIF, loudnorm), **7-Zip** (`7z`, AES-256 encrypted archives), and **Rclone** (cloud backups).

4. **Launch GUI or CLI:**
   ```bash
   # Desktop GUI
   python telegram-dl-gui.py

   # Interactive CLI / TUI
   python telegram-dl.py
   ```
   On Windows, add this folder to your `PATH` to run `telegram-dl` from anywhere via `telegram-dl.bat`.

### Building Standalone Executables

```bash
# Desktop GUI (outputs dist/Telegram-DL-GUI.exe)
python build_gui.py

# CLI executable (outputs dist/telegram-dl.exe)
python build.py
```

---

## 🧪 Testing & Quality Checks

Install development dependencies and run the suite:

```bash
pip install -r requirements-dev.txt
python scripts/check_invariants.py
pytest -q
```

> [!TIP]
> On Windows with Python 3.13, if `pytest-asyncio` stalls during collection, run sync + hypothesis tests with `pytest -q -p no:asyncio` and execute the async tests directly via `asyncio.run(...)`.

---

## ⚠️ Notes & Security Best Practices

- **Never commit secrets:** Keep `.env`, `config.json`, `archive.db`, `queue.json`, and `*.session` files out of version control (all ignored by `.gitignore`).
- **Rate limits:** Large full-chat downloads may trigger Telegram `FloodWait`. The downloader automatically sleeps and resumes; consider setting a speed cap or moderate concurrency in Settings.
- **Resuming downloads:** Interrupted files stay as `.part` files and resume automatically from the nearest 4KB boundary on the next run.

---

## 📄 License

Released under the [MIT License](LICENSE).
