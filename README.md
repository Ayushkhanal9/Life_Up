# Life Up

> Reference and context file. Read this first before working on Life Up.
> Last updated: 2026-12-05 (iPhone version: phone layout + live Apple Health)

## Demo

A 2-minute walkthrough of Life Up running on iPhone: home screen and hero, Focus timer, quests, daily todos, Fitness (workout calendar, weight, Apple Health sync, gym log, physical therapy) and the Hero stat sheet.

<p align="center">
  <a href="docs/demo/life_up_demo.mp4?raw=true">
    <img src="docs/demo/life_up_demo_preview.gif" alt="Life Up demo preview (8x speed)" width="260">
  </a>
</p>

<p align="center"><b><a href="docs/demo/life_up_demo.mp4?raw=true">▶ Watch the full demo video (2 min, MP4)</a></b></p>

<p align="center"><sub>🎵 Background music: an original lofi track composed in Python with <code>tools/make_lofi.py</code> (numpy + scipy, no samples).</sub></p>

## What it is

**Life Up** is a personal-growth activity tracker that turns real life into an RPG.
You do real things (practice a skill, finish a todo, work out), earn **XP**, **level up**,
climb **ranks**, and watch an **animated character** on the home screen grow and change as you progress.

## Why

Most habit trackers are checklists. Games are good at making progress *feel* rewarding:
visible growth, clear goals, streaks, and milestones. Life Up borrows those mechanics
to make personal growth stick.

## Core ideas (short version)

| Concept | What it means |
|---|---|
| **Character** | Animated human hero on the home page. Gear and look evolve at level milestones. |
| **XP & Levels** | Every completed activity gives XP. XP fills a level bar. |
| **Quests** | Big, multi-step goals (e.g. "Learn Python basics"). Give the most XP. |
| **Todos** | One-off tasks, often steps of a quest (e.g. "Practice 30 min"). Medium XP. |
| **Daily todos** | Repeating habits (e.g. "Drink water", "Read 10 pages"). Small XP, streak bonus. Missing them costs XP. |
| **Ranks** | Tiers above levels (e.g. Bronze → Silver → Gold …). A long-term status goal. |
| **Fitness** | Workout calendar (cardio blue, lifting red), PT log, calories, weight, and Apple Health / Watch sync. Training earns XP. |

## Platform

- **Stack:** Python (Flet desktop UI, SQLite + SQL). Also a playground for SQL and BI practice (Tableau, Power BI). Details in DESIGN.md section 8.

- **First target:** a desktop app for a laptop (macOS first, since the data source is Apple).
- **Later:** an iPhone companion app to read Apple Health (HealthKit only runs on iPhone/Apple Watch, not on Mac).

## Who

- **Owner / developer:** Ayush.
- Built as a learning project to practise Python, SQL, Tableau/Power BI, and software/AI engineering, and as a portfolio piece for IT / AI engineer roles.

## How we work

- Design lives in [DESIGN.md](./DESIGN.md).
- Since 2026-12-01 Claude builds the app code and explains the key parts; Ayush reviews and steers.
- **Standing rule:** whenever the design changes in a session, Claude tells Ayush what changed at the end of the session, *then* updates `DESIGN.md` (and its changelog).
- Claude adds short **learning notes** explaining design choices, and can turn decisions into interview practice questions.

## Files

| File | Purpose |
|---|---|
| `README.md` | This file. Project overview, how to run it. |
| `DESIGN.md` | Living design document: features, data model, XP rules, tech stack, open questions, changelog. |
| `src/life_up/core/` | Pure game rules (XP, levels, ranks, streaks, penalties). No UI, no database. |
| `src/life_up/db/` | SQLite tables (`models.py`), SQL views (`database.py`) and the game service (`game.py`). |
| `src/life_up/ui/` | Flet screens: Home with the hero, Quests, Todos, Fitness, Stats. |
| `src/main.py` | Entry point for the iPhone build (`flet build ipa`). |
| `extensions/flet-healthkit/` | Small Flet extension (Python + Dart) that reads Apple Health on iPhone. |
| `src/life_up/health/` | Apple Health readers (export.zip, Health Auto Export JSON, Shortcut JSON) and the sync folder. |
| `src/life_up/assets/fonts/` | Rajdhani + Barlow fonts (free OFL licence, see the OFL files). |
| `src/life_up/assets/hero/` | Hero art, one PNG per stage. Replace them to change the look. |
| `tools/hero_art.py` | Draws the manhwa-style hero art as SVG. |
| `tools/make_lofi.py` | Composes the demo video's lofi background track from scratch (numpy + scipy). |
| `docs/hero_art_prompts.md` | Prompts for making AI art for the hero. |
| `docs/demo/` | Demo video of the app on iPhone and its README preview GIF. |
| `tests/` | pytest tests for the rules and the game service. |

## Run it

> **Mac + iCloud note:** `~/Documents` is synced by iCloud, which breaks Python
> virtual environments (it hides or duplicates files inside `.venv`, so you get
> `ModuleNotFoundError: No module named 'life_up'`). Keep the venv out of iCloud
> once, with a `.nosync` folder and a link:
>
> ```bash
> rm -rf .venv
> mkdir .venv.nosync && ln -s .venv.nosync .venv
> uv sync
> ```

```bash
uv sync                 # install Flet, SQLAlchemy, pytest, ruff
uv run life-up          # open the app
uv run pytest           # run the tests
uv run ruff check .     # lint
```

Your save file lives at `~/.life_up/life_up.db` (SQLite, open it with any SQL tool).
Set `LIFE_UP_DB=/some/other/file.db` to use a different save, e.g. for experiments.
The Stats screen can export everything to CSV in `~/Documents/Life Up exports/` for Tableau or Power BI.

## Apple Watch / Health sync

Macs can't read Apple Health directly, so the iPhone sends files to a sync folder:
**iCloud Drive › Life Up** (Life Up creates nothing there until you do; make the folder once).
Life Up checks it every 5 minutes and when you press **Sync now**, imports anything new,
and moves the file into `imported/`. Override the folder with `LIFE_UP_INBOX=/some/folder`.

- **Automatic (recommended):** the *Health Auto Export* iPhone app, with an automation that
  exports JSON (workouts, active energy, resting energy, weight) to iCloud Drive/Life Up daily.
- **Free option:** an iOS Shortcut that writes Life Up's simple JSON (format in `src/life_up/health/json_feed.py`).
- **One-off:** Health app › your picture › Export All Health Data, then **Import Health export** on the Fitness page.
- Or just type workouts, PT, calories and weight on the Fitness page.

## Build it for your iPhone

Needs a Mac with **Xcode** (App Store) and **CocoaPods** (`brew install cocoapods`), plus your Apple Developer account.

1. **App ID** — developer.apple.com › Certificates, IDs & Profiles › Identifiers › **+** › App IDs.
   Bundle ID `com.ayushkhanal9.lifeup` (or change `bundle_id` in `pyproject.toml` to match yours),
   and tick **HealthKit** under Capabilities.
2. **Your Team ID** — developer.apple.com › Membership. Put it in `pyproject.toml` (`team_id = "..."`).
3. **Register your iPhone** — plug it in, open Xcode › Window › Devices, and turn on
   Developer Mode on the phone (Settings › Privacy & Security › Developer Mode).
4. **Build and open in Xcode:**
   ```bash
   uv sync
   ./tools/build_iphone.sh
   ```
   This runs `uv run flet build ipa` (the first build is slow, it downloads Flutter), switches off
   Xcode's *User Script Sandboxing* (it blocks Flutter's copy step) and opens the Xcode project.
   "No .ipa was produced" at the end is fine: Xcode installs straight from the project.
5. **Run** — in Xcode check Runner › Signing & Capabilities has *Automatically manage signing*
   ticked with your team, pick your iPhone at the top and press ▶. If the phone says
   "Untrusted Developer": Settings › General › VPN & Device Management › trust it.
6. The script sets ▶ to build **Release**, so the app is fast and opens from its icon later
   without Xcode (iOS only lets *debug* Flutter apps start from Xcode). To chase a layout bug,
   switch back to Debug in Product › Scheme › Edit Scheme › Run: it shows mistakes as red boxes.
7. Open Life Up, allow Health access, and your workouts, calories and weight sync on their own.

Try it without a phone first with `uv run flet build ios-simulator` (no signing needed;
the simulator has no real Health data, though).
