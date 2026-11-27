# Life Up — Design Document

> Living document. Updated at the end of any session where the design changes,
> after Ayush has been told what changed. See the Changelog at the bottom.
>
> Status: **v0.6**. Core game decisions made (see section 10). Open: character art source.
> Items marked **(guess)** are Claude's proposals, not agreed yet.

---

## 1. Goals

1. Make personal growth feel like a game: visible progress, clear goals, rewards.
2. Track three kinds of activity: **quests** (big goals), **todos** (one-off tasks), **daily todos** (habits).
3. Pull real **workout and health data** from Apple devices and turn it into XP.
4. Run first as a **laptop (desktop) app**.
5. Be a strong learning and portfolio project for Ayush.

**Non-goals for v1 (guess):** multiplayer/social features, an online account system, a mobile app (beyond what Health sync needs), monetisation.

---

## 2. Screens

| Screen | What's on it |
|---|---|
| **Home** | Animated character (center), level + XP bar, rank badge, today's daily todos, active quests, streak counter. Level-up plays a celebration animation. |
| **Quests** | List of quests with progress bars. Open a quest to see its todos (steps). Create / edit / complete / abandon. |
| **Todos** | One-off todos (standalone or linked to a quest) and daily todos, filterable. |
| **Health** | Today's and this week's workouts, steps, active energy, and the XP they earned. Sync status. |
| **Profile / Stats** | XP history chart, levels over time, rank history, longest streaks, character evolution gallery. |
| **Settings** | Health sync setup, XP tuning, theme, data export/backup. |

> **Learning note:** listing screens before writing code is a cheap way to find missing features. Each screen also hints at the data it needs, which feeds the data model in section 6.

---

## 3. The character

- **Style (decided): a cool human hero.** Art source still open: free assets or AI-generated art to start, custom art later (guess).
- Lives on the Home screen, always animated (idle loop: breathing, cape/hair movement, blinking).
- **Evolves at level milestones (stage names and looks are guesses):**

| Stage | Levels | Look |
|---|---|---|
| 1. Recruit | 1–4 | Plain clothes, wooden training weapon |
| 2. Squire | 5–9 | Light armor, first real weapon |
| 3. Adventurer | 10–19 | Cloak, better gear, faint aura |
| 4. Knight | 20–34 | Full armor, glowing weapon |
| 5. Champion | 35–49 | Ornate armor, strong aura, particle effects |
| 6. Legend | 50+ | Final form: radiant, wings/halo-style effect |

- Reacts to events: cheers on task complete, big animation on level-up and rank-up, a sad de-evolve animation on level-down or rank-down, looks tired / armor dims while XP is decaying (guess, optional).
- **Animation tech (guess): [Rive](https://rive.app), shown through Flet's Rive control.** A Rive file contains a *state machine* with inputs like `level`, `stage`, `celebrate`. The app just sets the inputs and Rive picks the animation. Free editor, small files. Fallback: Lottie (also supported by Flet) or image/sprite frames switched by stage.
  - Alternatives: Lottie (simpler, no state machine), sprite sheets (pixel-art style, easiest to draw yourself), PixiJS (full control, more code).

> **Learning note:** driving animation from a state machine keeps game logic (levels) separate from visuals. The app never says "play animation 7"; it says "stage = 3" and the art decides how that looks. This is the same *separation of concerns* idea interviewers ask about.

---

## 4. Progression system

### 4.1 XP sources (guess, tunable in Settings)

| Activity | Base XP | Notes |
|---|---|---|
| Daily todo | 10 | Streak bonus: +5% per consecutive day, capped at +50% |
| Todo | 25 | × difficulty: Easy 1×, Medium 2×, Hard 3× |
| Quest complete | 250 | × difficulty (1×/2×/4×). Bonus on top of its todos' XP |
| Workout (Health) | 1 XP per active minute | Capped at 120 XP/day |
| Steps (Health) | 10 XP per 2,000 steps | Capped at 50 XP/day |
| Active energy (Health) | 10 XP per 100 kcal | Capped at 50 XP/day |

Daily caps on health XP stop one source from dominating the game.

### 4.2 Levels

XP needed to go from level *n* to *n+1* (guess):

```
xp_to_next(n) = round(100 * n ^ 1.5)
```

| Level | XP to next | Approx. total XP |
|---|---|---|
| 1 | 100 | 0 |
| 5 | 1,118 | ~2,500 |
| 10 | 3,162 | ~13,000 |
| 20 | 8,944 | ~75,000 |
| 50 | 35,355 | ~720,000 |

> **Learning note:** a power curve (n^1.5) makes early levels quick (hooks the user) and later levels slower (keeps them meaningful). Keeping the formula in one function means it can be retuned without touching anything else.

### 4.3 Ranks

Ranks are a slower layer on top of levels (guess):

| Rank | Unlocks at level |
|---|---|
| Bronze | 1 |
| Silver | 10 |
| Gold | 20 |
| Platinum | 30 |
| Diamond | 40 |
| Mythic | 50 |

**Decided:** rank depends **only on level**.

### 4.4 Streaks

- **Decided: n − 1 rule.** A day counts if you finish all your daily todos **except one** (5 dailies → 4 needed).
  - Edge case: with only 1 daily todo, it must be done (need at least 1).
- A day that fails the rule breaks the streak (back to 0). Optional "streak freeze" earned every 7 days (guess).

### 4.5 XP penalties and decay

**Decided:** missing daily todos removes XP, and a broken streak makes XP slowly drain.

Rules (numbers are guesses, tunable):

| Event | XP change |
|---|---|
| Each missed daily todo | −5 XP (half its reward) |
| Each consecutive failed day after the streak breaks | Decay: −10 XP on day 1, ×1.5 each further day (−10, −15, −23, −34…), capped at −100 XP/day |
| A day that passes the n − 1 rule | Decay stops and resets |

- Penalties are written as **negative `XpEvent` rows** (source = `penalty`), so they show in history and charts.
- Penalties run when the app opens / at day rollover, back-filling any days the app was closed.
- **Decided: you can level down.** If XP falls below the start of your current level, you drop a level; rank and character stage drop with it if you cross their thresholds. A level-down / de-evolve animation plays. Total XP never goes below 0 (level 1 is the floor).
  - Because level, rank and stage are **computed from the ledger** (section 6), level-down needs no extra code: the numbers just go down.

> **Learning note:** loss aversion makes penalties a strong motivator, but too strong and people quit. Caps, a slow ramp, and an easy way to stop the loss keep it fair. Also notice the penalty job must be **idempotent**: running it twice for the same day must not double-charge (store the day it was applied).

---

## 5. Quests, todos and daily todos

```
Quest  "Learn Python basics"   (big XP on completion)
 ├─ Todo  "Finish chapter 1"   (todo XP)
 ├─ Todo  "Practice 30 min"    (todo XP, can repeat)
 └─ Todo  "Build a small CLI"  (todo XP)

Daily todo "Read 10 pages"     (small XP, repeats every day, builds streak)
```

- A quest is complete when all its todos are done (or the user marks it done manually; guess: both allowed).
- Todos can exist without a quest.
- Daily todos reset at local midnight (guess: configurable "day starts at" time, e.g. 4 AM for night owls).
- Undoing a completion removes the XP it gave.

---

## 6. Data model (first draft)

```
Character   id, name, created_at
Quest       id, title, description, difficulty, status(active|done|abandoned), created_at, completed_at
Task        id, title, kind(todo|daily), difficulty, quest_id?, recurrence?, archived
Completion  id, task_id, completed_at
XpEvent     id, source(task|quest|health|bonus|penalty), source_id, amount (can be negative), for_date, created_at
HealthSample id, type(workout|steps|energy|...), start, end, value, unit, external_id, imported_at
```

- **Level, rank and total XP are not stored; they are computed** from the sum of `XpEvent.amount`.
- `HealthSample.external_id` (Apple's UUID) stops the same workout being imported twice.

> **Learning note:** this is a *ledger* (append-only log) pattern, the same way banks store transactions instead of one "balance" number. Benefits: undo is just a negative event, history charts are free, and you can change the level formula and everything recalculates. Great interview topic: "event sourcing vs. storing current state".

---

## 7. Apple Health integration

**Key constraint:** HealthKit (Apple's health data API) is only available on **iPhone and Apple Watch**. A Mac app cannot read Health data directly. So we need one of:

| Option | How | Pros | Cons |
|---|---|---|---|
| **A. Manual export import** | iPhone Health app → Profile → Export All Health Data → share `export.zip` to the Mac → Life Up parses `export.xml` with Python `lxml.iterparse` | No iOS app needed, works now, good Python parsing practice | Manual, not real-time, file can be large (hundreds of MB) |
| **B. Shortcuts automation** | An iOS Shortcut reads Health samples daily and saves JSON to iCloud Drive; desktop app reads the folder | No App Store, semi-automatic | Shortcuts' Health actions are limited; fiddly to set up |
| **C. iOS companion app** | Small SwiftUI app reads HealthKit, syncs to the desktop via iCloud/CloudKit or a backend | Real automatic sync, best UX, great portfolio piece | Needs Swift, Xcode, Apple dev account ($99/yr to install long-term on device; free account works for 7-day sideloads) |

**Health data in scope (decided):** workouts, steps, active energy. (Sleep, mindful minutes: not for now.)

**Approach: to be decided when we reach the Health phase** (Claude will ask again). Current recommendation: start with **A** (it unblocks everything), and build **C** as a later phase. Design the importer so all three options produce the same `HealthSample` rows; then the rest of the app doesn't care where data came from.

> **Learning note:** this is the *adapter* pattern: many input sources, one internal format. It keeps the core app stable while integrations change.

---

## 8. Tech stack

**Decided (2026-11-26): Python.** Ayush wants Python as his main language, plus SQL and BI (Power BI / Tableau) skills for data / IT / AI roles.

| Layer | Choice | Why |
|---|---|---|
| Language | **Python 3.12+** | Ayush's main language; core of AI/data roles |
| Desktop UI | **[Flet](https://flet.dev)** (Python, Flutter-based) | Whole UI in Python; packages as a real macOS app (`flet build macos`); built-in Rive and Lottie controls for the character; smooth animations |
| Local database | **SQLite + SQLAlchemy 2.0** | Single file, offline. ORM for app CRUD, **hand-written SQL** for stats/report views (SQL practice) |
| Migrations | Alembic | Change the schema safely as the design grows |
| Health import | `lxml.iterparse` (streaming) + `pandas` | `export.xml` is too big to load at once; pandas for daily aggregation |
| Analytics | SQL views + CSV export; Streamlit dashboard (optional) | Feeds Tableau or Power BI (see section 8.1) |
| Tests | **pytest** | XP/level/streak math must be unit tested |
| Tooling | `uv` (env + packages), `ruff` (lint/format) | Modern, fast Python tooling |
| Later: iOS | SwiftUI + HealthKit | Apple requires native iOS code for Health data; Python can't do this part |

**Code layout idea (guess):** keep game rules in a plain-Python `core/` package (XP, levels, ranks, streaks) with no UI imports, so it can be tested alone and reused by the UI, the Streamlit dashboard or a future API.

### 8.1 Analytics and BI (Tableau / Power BI)

Life Up doubles as a personal data warehouse, so Ayush practices SQL and BI on his own real data. The design is **BI-tool neutral**: the app exposes clean data, any tool reads it.

- SQL **views** over the ledger, e.g. `v_daily_xp`, `v_quest_progress`, `v_streaks`, `v_workouts_weekly`.
- **Export to CSV** (and the raw SQLite file) from Settings. CSV works in every BI tool.

| Tool | Runs on Mac? | Cost | Notes |
|---|---|---|---|
| **Tableau Desktop** | Yes, native | Paid; free trial; free for students | Private. Best fit on a Mac |
| **Tableau Public** | Yes | Free | **Every saved workbook is public.** Use only fake/anonymized data, or for portfolio pieces |
| **Power BI Desktop** | No (Windows only) | Free | Needs a Windows VM (Parallels/UTM) or PC. Appears in more job listings |
| **Streamlit** (Python) | Yes | Free | Fallback; also good Python practice |

**Plan (guess):** build dashboards in Tableau on the Mac first; later rebuild one in Power BI on a Windows VM so both appear on the resume.

- Practice targets: star-schema thinking (fact = XpEvent / HealthSample, dimensions = date, task, quest); calculated fields in Tableau, DAX measures in Power BI, e.g. "XP this week vs last week".

> **Learning note:** exposing data through SQL views and a neutral format (CSV) means the app isn't locked to one reporting tool. Swapping Tableau for Power BI changes nothing in the app. Same layered idea as keeping game rules in `core/`.

### Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| Electron + React + TypeScript (v0.1 proposal) | Most flexible UI/animation | Not Python; dropped for Ayush's goals |
| PySide6 / Qt | Mature, powerful native widgets | Game-like animation is harder; more boilerplate |
| Python backend (FastAPI) + web UI in `pywebview` | Teaches APIs; any web animation works | Needs HTML/JS for the UI |
| Pygame / Arcade | Great for game visuals | Poor for forms, lists, settings |
| NiceGUI | Python, web-based, easy | Desktop packaging and animation less polished than Flet |

> **Learning note:** the stack is picked to match goals, not popularity. Goals here: (1) master Python, (2) practice SQL/BI, (3) rich animation. Flet covers (1) and (3), SQLite + views covers (2). Keeping game rules in a UI-free `core/` package is *layered architecture*: if Flet ever disappoints, only the UI layer changes.

---

## 9. Possible AI features (later phase, guess)

Fits Ayush's AI-engineering practice goal:

- **Quest builder:** type "learn guitar" and an LLM (e.g. Claude API) proposes a quest with 5–10 todos and difficulty.
- **Weekly reflection:** summarise the week's XP, streaks and workouts into a short coach-style note.
- **Smart XP:** suggest difficulty for a new todo based on similar past tasks.

These would teach prompt design, structured outputs (JSON), API key handling, and cost control.

---

## 10. Decisions and open questions

| # | Question | Status |
|---|---|---|
| 1 | Tech stack | **Decided:** Python (Flet + SQLite). See section 8 |
| 2 | Character style | **Decided:** cool human hero. Art source still open |
| 3 | Ranks | **Decided:** level only |
| 4 | Streak rule | **Decided:** n − 1 daily todos |
| 5 | Health v1 approach | **Deferred:** ask again at the Health phase |
| 6 | Health data | **Decided:** workouts, steps, active energy |
| 7 | Penalties | **Decided:** missed dailies remove XP; broken streak causes slow decay (section 4.5) |
| 8 | AI features | **Decided:** later phase |
| 9 | Backup | **Decided:** local file only for now |
| 10 | Can XP loss drop a level/rank? | **Decided:** yes, you can level down (floor: 0 XP / level 1) |
| 11 | Character art source: free assets, AI-generated, or draw it yourself? | **Open** |

---

## 11. Build plan

### Phase 0: game engine (no UI) — **next up**

1. **First commit:** add ABOUT.md + DESIGN.md to the `~/Life_Up` git repo (remote: GitHub `Life_Up`) and push.
2. **Project setup:** `uv init`, Python 3.12, `ruff`, `pytest`, `.gitignore`. Layout:

```
Life_Up/
  pyproject.toml
  life_up/
    core/        # pure game rules, no UI or DB imports
      levels.py      xp_to_next, level_from_total_xp, rank_for_level, stage_for_level
      streaks.py     day_passes(n_done, n_total), current_streak(days)
      penalties.py   missed_daily_penalty, decay_for_day, apply_floor
    db/          # SQLAlchemy models, Alembic migrations, SQL views
    ui/          # Flet screens
    health/      # Apple Health importer
  tests/
```

3. **`core/levels.py` + tests:** XP curve, level from total XP, rank and hero stage lookups. Test edges: 0 XP, exact thresholds, very large XP.
4. **`core/streaks.py` + `core/penalties.py` + tests:** n − 1 rule (and the 1-daily edge case), decay ramp and cap, level-down, 0-XP floor, idempotent daily penalty.

**Done when:** `uv run pytest` passes and `ruff check` is clean.

### Later phases

| Phase | Scope |
|---|---|
| 1 | SQLite schema (SQLAlchemy + Alembic), XP ledger, Flet Home screen with placeholder hero, XP bar, daily todos |
| 2 | Todos and quests screens; penalty job on app open / day rollover |
| 3 | Animated hero (Rive), level-up / level-down / rank animations |
| 4 | Apple Health import (approach decided then), Health screen |
| 5 | Stats, SQL views, CSV export, Tableau / Power BI / Streamlit dashboards, settings, backup |
| 6 | iOS companion for automatic Health sync (optional) |
| 7 | AI features |

> **Learning note:** Phase 0 builds the rules first, with tests, before any screens. That's *test-driven development* on the riskiest logic: XP math bugs would quietly corrupt every level. Pure functions in `core/` are the easiest code to test.

---

## 12. Interview practice from this design

Questions you could be asked about a project like this:

1. Why compute level from an XP ledger instead of storing it? What are the trade-offs?
2. How do you avoid importing the same workout twice? (idempotency)
3. How would you parse a 500 MB XML file without running out of memory?
4. Why Flet over PySide6 or a web stack? What would make you switch?
5. How would you test the XP/level formula?
6. Write a SQL query for XP per week and the week-over-week change. (window functions)
7. What's a star schema, and how would you model Life Up's data for Tableau or Power BI?
8. Tableau vs Power BI: when would you pick each?

---

## Changelog

| Date | Version | Change |
|---|---|---|
| 2026-11-27 | v0.6 | Section 11 rewritten as a build plan: detailed Phase 0 (setup, project layout, core logic + tests) and renumbered later phases. |
| 2026-11-26 | v0.5 | Decided: XP losses can drop your level, rank and character stage (floor 0 XP). Added level-down animation. |
| 2026-11-26 | v0.4 | Decisions: human hero character (new stage names), ranks by level only, n − 1 streak rule, XP penalties + decay (new section 4.5), health data = workouts/steps/active energy (added active-energy XP), AI later, local backup. Data model: penalty source, negative amounts, for_date. Section 10 turned into a decisions table. Replaced § with "section". |
| 2026-11-26 | v0.3 | Analytics made BI-tool neutral: Tableau added (native on Mac; Tableau Public privacy warning), Power BI kept for later on a Windows VM. Added interview question 8. |
| 2026-11-26 | v0.2 | Stack decided: Python (Flet UI, SQLite + SQLAlchemy, lxml/pandas, pytest). Added section 8.1 Analytics & Power BI (SQL views, CSV export, Mac caveat). Updated build phases and interview questions. |
| 2026-11-26 | v0.1 | First draft: screens, character stages, XP/level/rank rules, data model, Apple Health options, tech stack proposal, open questions. |
