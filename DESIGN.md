# Life Up — Design Document

> Living document. Updated at the end of any session where the design changes,
> after Ayush has been told what changed. See the Changelog at the bottom.
>
> Status: **v2.7**. Playable on the Mac and on a real iPhone. v1.3 added character stats, mastery, the Focus timer and the Hero tab; v1.4 added a real gym log; v1.5 restyles the Home hero card as a game HUD; v1.6 lines hero evolutions up with rank-ups and splits Fitness into Workouts/PT pages; v1.7 adds Ayush's training plan; v1.8 tidies the Todos tab and live workout (progressive disclosure); v1.9 adds the sunflower, sun lamp and music to Focus; v2.0 adds skill levels fed by Focus time; v2.1 turns the skills into a tree that leads to job roles; v2.2 swaps typing in the gym log for scroll wheels; v2.3 redraws the tree as rings, each with a checklist of what to learn; v2.4 replaces the rings with the star map Ayush picked; v2.5 adds Focus reminders on iPhone; v2.6 adds editable form notes to exercises; v2.7 swaps in a simpler training plan. Hero art style: Korean manhwa.
> Items marked **(guess)** are Claude's proposals, not agreed yet.

---

## 1. Goals

1. Make personal growth feel like a game: visible progress, clear goals, rewards.
2. Track three kinds of activity: **quests** (big goals), **todos** (one-off tasks), **daily todos** (habits).
3. Pull real **workout and health data** from Apple devices and turn it into XP.
4. Run first as a **laptop (desktop) app**, then the **same app on iPhone** (v1.1).
5. Be a strong learning and portfolio project for Ayush.

**Non-goals for v1 (guess):** multiplayer/social features, an online account system, monetisation. (A phone app moved into scope in v1.1.)

---

## 2. Screens

| Screen | What's on it |
|---|---|
| **Home** | Animated character (center), level + XP bar, rank badge, today's daily todos, active quests, streak counter. Level-up plays a celebration animation. |
| **Quests** | Slim folded quest cards (name, difficulty, steps, reward, thin progress bar). Tap to open its steps and a ghost "Add a step" row; Abandon / Finish early hide in a ⋯ menu. Ready quests show CLAIM even when folded. New quest = ghost row (name + E/M/H). Completed quests fold into one line (v1.8). |
| **Todos** | Standalone one-off todos and daily todos. Quest steps show only on the Quests tab (v1.8). Adding is tucked away: a faint "ghost" row at the bottom of each list turns into a slim input with E / M / H difficulty dots when tapped. "Show done" is an eye icon. **Swipe a row left** (like iPhone Mail) for **Archive** (put away, keeps XP and history) and **Delete** (a mistake: removed and its XP taken back; for a daily only today's XP). |
| **Fitness** (v1.0, was "Health") | Week summary tiles, **Routines** and **Progress** cards (v1.4, section 7.1), a month calendar (cardio days blue, lifting days red, both = split tile, PT = green dot), the selected day's workouts with a quick-add form, a PT log with one-tap favourites, 14-day calories chart (active inside total), weight line chart, and the Apple Health sync card. See section 7. |
| **Hero** (v1.3, was "Stats") | Stat sheet (STR, END, INT, DIS) with each stat's mastery title and progress to the next tier, milestone badges, then the old totals, XP chart and XP log. See section 4.6. A card at the top opens the **Skills** page (v2.0, section 4.8), a tree of skills and jobs with checklists (v2.3, section 4.9). |
| **Focus** (v1.3) | Full-screen Pomodoro timer, opened from the ⚡ Focus button on Home. See section 4.7. |
| **Settings** | Health sync setup, XP tuning, theme, data export/backup. |

> **Learning note:** listing screens before writing code is a cheap way to find missing features. Each screen also hints at the data it needs, which feeds the data model in section 6.

---

## 2.0 Phone layout (v1.1)

The same screens run on iPhone. Below 760 px wide (or on a real phone) the app switches to a **phone layout**:

- **Bottom tab bar** (Home, Quests, Todos, Fitness, Hero) instead of the side rail, inside the iPhone safe area.
- **One column of cards**: the hero card sits on top of Home; stat tiles stack; forms split into two rows (name + add button, then the dropdowns/numbers).
- Smaller details: calendar cells 40 px, Stats shows 2 tiles per row and a 7-day XP chart, CSV export is hidden (it's a laptop job).
- Resizing a laptop window across the breakpoint swaps layouts live.

## 2.1 Visual style (v0.9)

**Decided (Ayush, 2026-12-02): game-like dark UI with glass cards.**

- **Glass cards:** see-through gradient panels with a thin light border, soft drop shadow and background blur, over a dark gradient with soft violet / cyan / pink glow "orbs".
- **Fonts (bundled, free OFL licence):** Rajdhani Bold for headings and numbers (techy game-HUD feel), Barlow for body text. Small all-caps labels with wide letter spacing, like a game HUD.
- **Icons:** Material *rounded* icons on small glowing gradient tiles; gradient-filled text for the logo, player name and big numbers.
- **Colours:** violet `#8B5CF6` + cyan `#22D3EE` accents; rank and stage each have their own glow colour.
- **Hero area:** the hero stands on a glowing platform ring with a stage-coloured spotlight and drifting sparks; a diamond rank emblem, a level ring (progress around the level number), and a "next form" bar.
- **Motion:** cards slide up and fade in one after another when you open a screen; the XP bar grows smoothly; "+12 XP" numbers float up from the hero; hovering a row lights it; level up / down shows a full-screen spinning burst (click to skip); stats chart bars rise from the floor.
- All of it lives in `ui/theme.py` (colours, fonts, helpers) and `ui/effects.py` (the burst), so restyling the app means editing one file.
- **Hero card HUD (v1.5, approved 2026-12-13):** the four stats float faintly (about 60% opacity) in the stage corners (STR and INT up top, END and DIS by the legs), each with value, mastery title and a tiny bar. The two best mastery titles sit under the hero's name. A soft light beam behind the hero, a second floor ring that pulses with the breathing, and thin corner brackets like a game status window. Recruit's glow is a cool steel-blue (was grey).

## 3. The character

- **Style (decided): a cool human hero, drawn in a dark Korean manhwa / webtoon style** (Ayush, 2026-12-01): spiky black hair, sharp jaw, glowing eyes, long coat, shadow aura and lightning that grow with level. An **original** character, not one from an existing series.
- **Art source (v0.8):** 6 stage images generated by Python (`tools/hero_art.py` draws SVG, rendered to `src/life_up/assets/hero/stage_N.png`). Any PNG with the same name replaces it, so AI-generated art can be dropped in later. Prompts are in `docs/hero_art_prompts.md`.
- **Planned (v1.5, guess): 3 character styles to pick from** on the Hero tab, e.g. Manhwa (made in VRoid Studio), Pixel RPG (Universal LPC Sprite Generator) and Chibi (Picrew; check each maker's licence). Art per style and stage in `assets/hero/STYLE/stage_N.png`; Ayush makes the characters, Claude wires up the picker. Until then the current drawn hero stays.
- Lives on the Home screen, always animated (idle loop: breathing, cape/hair movement, blinking).
- **Evolves at the same levels as the ranks (decided v1.6):** every rank-up is also a transformation, so there are 6 big moments. Normal level-ups in between only brighten the aura and ring. Looks are guesses.

| Stage | Rank | Levels | Look (manhwa style) |
|---|---|---|---|
| 1. Recruit | Bronze | 1–9 | Hoodie and plain clothes, tired eyes, no aura |
| 2. Squire | Silver | 10–19 | Light jacket, sharper hair, faint eye glow |
| 3. Adventurer | Gold | 20–29 | Long dark coat, gloves, small gold accents |
| 4. Knight | Platinum | 30–39 | Armoured coat, glowing eyes, light aura |
| 5. Champion | Diamond | 40–49 | Full dark armour, cape, strong coloured aura |
| 6. Legend | Mythic | 50+ | Flowing cape, crown or horns, huge aura |

- **Making the art in VRoid Studio (v1.6):** build one base character and keep the face the same; save a copy per stage and change only outfit, hair accents, eye glow, accessories and aura. Same pose, camera, zoom and lighting in Photo Booth for all 6, transparent background, same size (1024×1024), named `stage_1.png` to `stage_6.png`.

- Reacts to events: cheers on task complete, big animation on level-up and rank-up, a sad de-evolve animation on level-down or rank-down, looks tired / armor dims while XP is decaying (guess, optional).
- **Built:** `ui/hero.py` shows the stage image, breathes (slow scale), hops on XP gain, and shrinks/dims on a level-down. If an image is missing it falls back to a simple shape-drawn hero. The app only gives it a `stage`, so swapping art (or Rive later) only touches `hero.py` and the image files.
- **Animation tech (guess): [Rive](https://rive.app), shown through Flet's Rive control.** A Rive file contains a *state machine* with inputs like `level`, `stage`, `celebrate`. The app just sets the inputs and Rive picks the animation. Free editor, small files. Fallback: Lottie (also supported by Flet) or image/sprite frames switched by stage.
  - Alternatives: Lottie (simpler, no state machine), sprite sheets (pixel-art style, easiest to draw yourself), PixiJS (full control, more code).

> **Learning note:** driving animation from a state machine keeps game logic (levels) separate from visuals. The app never says "play animation 7"; it says "stage = 3" and the art decides how that looks. This is the same *separation of concerns* idea interviewers ask about.

---

## 4. Progression system

### 4.1 XP sources (guess, tunable in Settings)

| Activity | Base XP | Notes |
|---|---|---|
| Daily todo | 10 | Streak bonus: +5% per consecutive day, capped at +50% |
| Todo | 10 | × difficulty: Easy 1×, Medium 2×, Hard 3× |
| Quest complete | 250 | × difficulty (1×/2×/4×). Bonus on top of its todos' XP |
| Workout (manual or Health) | 1 XP per workout minute | Capped at 120 XP/day |
| Active energy (manual or Health) | 10 XP per 100 kcal | Capped at 50 XP/day |
| PT exercise (v1.0, guess) | 10 XP per exercise logged | Capped at 40 XP/day |
| Steps (Health) | 10 XP per 2,000 steps | **Not built yet** (steps aren't imported) |

Daily caps on health XP stop one source from dominating the game. Training XP is kept as **one `XpEvent(source="health")` per day**, re-synced as a delta whenever that day's workouts, PT or calories change, so re-importing never double-counts. Days before the hero was created earn no XP (importing years of history fills the calendar but doesn't hand out XP).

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
| Each missed daily todo, on a day that **fails** the n − 1 rule | −5 XP (half its reward) |
| A day that **passes** the n − 1 rule | No penalty (the one allowed skip is free). Decay stops and resets |
| Decay: from the **2nd failed day in a row** | −10 XP, then ×1.5 each further failed day (−10, −15, −23, −34…, rounded half up), capped at −100 XP/day. The first failed day only costs the missed-daily penalty |
| A day with no daily todos at all | Neutral: no penalty, streak neither grows nor breaks |

- Penalties are written as **negative `XpEvent` rows** (source = `penalty`), so they show in history and charts.
- Penalties run when the app opens / at day rollover, back-filling any days the app was closed.
- **Decided: you can level down.** If XP falls below the start of your current level, you drop a level; rank and character stage drop with it if you cross their thresholds. A level-down / de-evolve animation plays. Total XP never goes below 0 (level 1 is the floor).
  - Because level, rank and stage are **computed from the ledger** (section 6), level-down needs no extra code: the numbers just go down.

> **Learning note:** loss aversion makes penalties a strong motivator, but too strong and people quit. Caps, a slow ramp, and an easy way to stop the loss keep it fair. Also notice the penalty job must be **idempotent**: running it twice for the same day must not double-charge (store the day it was applied).


### 4.6 Character stats and mastery (v1.3)

**Decided (2026-12-13):** a game needs stats. Four stats, everyone starts at **10 = an average human**.

| Stat | Grows from | Gain |
|---|---|---|
| **STR** Strength | each lifting workout (manual or Apple Health) | +0.1 |
| **END** Endurance | each cardio session (run, walk, bike, swim…) | +0.1 |
| **INT** Intelligence | each finished Focus session (section 4.7) | +0.1 |
| **DIS** Discipline | each day that passes the n − 1 daily rule | +0.1 |

Keeping stats near a real human (numbers tunable):
- **Diminishing gains:** a gain is 0.1 × 10 ÷ current value. At 10 it's +0.10, at 20 it's +0.05. Beginners grow fast, like real life. Reaching a value *s* takes about (s² − 100) ÷ 2 sessions: 11 ≈ 11, 13 ≈ 35, 16 ≈ 78, 20 ≈ 150, 25 ≈ 263.
- **Daily cap:** at most +0.3 per stat per day, so many tiny walks can't farm END.
- **Decay:** after 7 days with no activity for a stat, it slips 0.05 a day, never below 10 (detraining).
- Only activity after the hero was created counts (like XP).
- Stored as a ledger like XP: `stat_events` rows (stat, amount, day, ref). The `ref` (e.g. `workout:12`, `focus:3`, `dis:2026-12-12`, `decay:STR:2026-12-12`) is unique, so syncing twice never double-counts.

**Mastery:** each stat has its own tiers, based on the **stat value** (not session counts). Reaching a tier unlocks a milestone badge on the Hero tab and a toast.

| Value | STR | END | INT | DIS |
|---|---|---|---|---|
| 10 | Dad Bod | Couch Potato | Curious | Drifter |
| 11 | Slim | Walker | Student | Steady |
| 13 | Fit | Jogger | Apprentice | Consistent |
| 16 | Athletic | Runner | Scholar | Disciplined |
| 20 | Strong | Marathoner | Sage | Unbreakable |
| 25 | Titan | Iron Lungs | Mastermind | Monk |

**Weekly workout rule (decided):** fewer than **3 workouts** in a week (Mon to Sun, any kind) costs **−20 XP per missing workout**, checked on the next app open after the week ends. Only full weeks after the hero was created count. Stored as a `week_records` row so it's charged once.

**Later (guess):** the highest mastery title shown under the hero's name; tiers tinting the hero's aura.

### 4.7 Focus timer (v1.3)

- A glowing **⚡ Focus** button on Home opens the timer **full screen** (tabs hidden, like a boss fight).
- **Sun-lamp look:** a warm background that keeps shifting: big soft blobs of amber, orange and yellow drift and breathe slowly, so some areas are more orange, others more yellow, never one flat colour.
- Big ring that drains, time in the middle, a scroll wheel to pick the skill (v2.0, section 4.8), dots for the 4 sessions of a set.
- **25 min focus → 5 min break**, a **15 min break** after every 4th session (tunable later in Settings).
- A finished focus session: **+10 XP** (source `focus`), **+INT** (section 4.6), the +XP pop. **Give up** ends it with nothing gained and no penalty. Breaks give nothing.
- The time is worked out from the start clock, so leaving the app (or the phone locking) doesn't break it.
- Saved in `focus_sessions` (start, minutes, label, completed).
- **Sunflower (v1.9):** every finished session grows the plant one stage (seed, sprout, little plant, bud, full bloom on the 4th). A half-grown plant waits for you between days; giving up grows nothing.
- **Sun lamp and music (v1.9):** a glowing sun wanders slowly around the screen, and soft original music plays while you focus. The note button mutes it.

### 4.8 Skill levels (v2.0)

Focus time goes into a skill, and the skill's title levels up by itself.

- **Picking (decided 2026-12-26):** an iPhone-style scroll wheel under "What are you learning?" on the Focus screen. It starts on the last skill used and locks while the timer runs. **+** adds a skill; "Just focus" counts toward no skill.
- **Each finished session:** +25 min to one skill, plus the usual +10 XP and INT **(decided: INT works as before)**. No extra XP for skill level-ups.
- **INT vs skills:** INT is how sharp you are now and slips when idle. A skill is lifetime hours in one subject and **never drops**, so a missed week costs nothing here.

| Title | Novice | Beginner | Intermediate | Advanced | Expert | Master | Grandmaster |
|---|---|---|---|---|---|---|---|
| Hours | 0 | 5 | 25 | 50 | 150 | 500 | 1,000 |

Beginner to Master split into I, II and III. The hours follow the study plan's suggestion (about 8 timer hours a week).

- **Proof star (decided 2026-12-26):** Advanced and above also need the skill's proof project. It becomes a normal quest when you tap **Start quest** on the Skills page; ticking every step and claiming it earns the star. "Finish early" gives the quest's XP but no star. One star covers all higher titles. Switch: `PROOF_FROM` in `core/skills.py` (`None` = hours alone).
- **Study plan skills**, loaded once per save from `core/study_plan.py`: Shell & Git, Python, SQL, CS Basics, APIs, Cloud, AI Apps, Customer Work, Interviewing. All start at 0 hours. The proof projects are versions of one project, "ticket desk".
- **Skills list** (the second button at the top of the Skills page since v2.1): cards for skills you've started, slim rows under "Up next" for the rest. Tap one for its checklist, proof project and Hide.
- **Not doing:** locks and perks. The tree in section 4.9 is a map, not a gate.

### 4.9 Skill tree and jobs (v2.1, star map since v2.4)

Source: Ayush's handoff doc "Life Up skill tree handoff" (2026-12-28). The checklists live in `core/skill_lists.py`, the rules and positions in `core/skill_tree.py`, the drawing in `ui/skill_tree.py`. Ayush picked the star map out of three designs (the others were a roadmap and a ring tree; the ring tree was built first by mistake, as v2.3).

- **20 skills, 11 jobs.** The nine study plan skills plus IT Support, Computer Networks, Active Directory, Security, Software Training, Data Analysis, Dashboards, Business Analysis, Data Pipelines, Web Apps and ML Basics. They branch out from Start to 11 jobs: IT to the left, coding to the right. Three were renamed in v2.3 (from Networking, Accounts & Access, Training & Demos); saves are updated once (flag `skill_names_v2`).
- **Each skill has a checklist:** Basics, The rest, and one Finish project. Tick a line only when you can do it without help. The Finish project can't be ticked; it is the proof star from section 4.8, earned through its quest.
- **Wheels:** one dot per line of the checklist. Basics sit on the inner circle, the rest on the outer one, the Finish project is the diamond in the middle. Green = learned, gold = your goal job needs it, gray = extra. The name shows the count, like 2/13.
- **What a job needs:** a level for each skill: Basics, Whole list, or Complete (whole list plus the Finish project). Every job needs at least the Interviewing basics.
- **Job progress** = lines learned out of the lines that job needs (for example "5 of 77"). **Hours no longer count here**; they only drive the titles in section 4.8. Learning everything plays a "JOB READY!" burst.
- **No XP for ticks (guess):** they are self-reported, so XP stays with Focus, quests and todos.
- **Nothing is locked.** Any skill can be ticked or picked in Focus at any time.
- **One goal job** (starts as Forward Deployed Engineer, setting `goal_role`). Its branch lights up gold. Changing it never costs progress.
- **Interviewing** sits beside the tree because every job uses it.
- **Mac:** the whole map is in view. Tap a dot and the card in the middle shows what it says, with "I can do this without help". Drag or zoom to get closer; the card then moves to the corner. The corner button switches between close up and whole map.
- **Phone:** one skill's wheel at a time, with buttons to the skills it leads to and back. "Whole map" opens the map to drag around; tap a wheel there to open it.
- **Full checklist:** "Everything in Python" opens the skill's list, first course, project quest and Hide. Tap a job for what it needs and "Make this my goal".
- **Focus wheel order:** skills you've started, then the goal job's, then the rest.
- **Day job (guess):** a switch on IT Support counts the day job as 25 hours, once, with no XP. It changes the title only, not the checklist. Off until Ayush turns it on.

---

## 5. Quests, todos and daily todos

```
Quest  "Learn Python basics"   (big XP on completion)
 ├─ Todo  "Finish chapter 1"   (todo XP)
 ├─ Todo  "Practice 30 min"    (todo XP, can repeat)
 └─ Todo  "Build a small CLI"  (todo XP)

Daily todo "Read 10 pages"     (small XP, repeats every day, builds streak)
```

- **Built:** a quest shows a **"Claim +XP"** button that lights up when all its steps are done; a "Mark done anyway" link lets you finish it early. Claiming gives the quest bonus XP. Abandoning gives no XP.
- Todos can exist without a quest.
- Daily todos reset at local midnight (configurable "day starts at" time, e.g. 4 AM for night owls: not built yet).
- Deleting is "archive": an archived daily stays in the database so past days are still judged correctly.
- Undoing a completion removes the XP it gave.

---

## 6. Data model (first draft)

```
Character   id, name, created_at
Quest       id, title, description, difficulty, status(active|done|abandoned), created_at, completed_at
Task        id, title, kind(todo|daily), difficulty, quest_id?, created_at, archived_at?
Completion  id, task_id, for_date, completed_at          (dailies: one row per day)
XpEvent     id, source(task|quest|health|bonus|penalty), source_id?, amount (can be negative), note, for_date, created_at
DayRecord   day (PK), n_done, n_total, passed, failed_days_in_row, processed_at
Workout     id, activity, kind(cardio|lifting|other), start, minutes, active_kcal?, distance_km?, notes, source(manual|apple), external_id? (unique)
PtLog       id, day, name, sets, reps, notes
DailyEnergy day (PK), active_kcal, basal_kcal, source        (total = active + basal)
BodyWeight  day (PK), lb, source
Skill       id, name (unique), icon, topics, position, created_at, archived_at?      (v2.0)
SkillEvent  id, skill_id, focus_id (unique), minutes, day                             (v2.0, one row per session)
SkillQuest  quest_id (PK), skill_id                                                   (v2.0, a skill's proof project)
SkillCredit skill_id (PK), minutes, note, created_at                                  (v2.1, hours from outside the app)
SkillCheck  skill_id + item (PK), learned_at                                           (v2.3, one row per ticked checklist line)
```

- **v1.0:** `HealthSample` was replaced by the four fitness tables above. One row per real thing is easier to query (and to chart in Tableau) than one generic sample table. `kind` is guessed from the activity name (run/walk/cycle → cardio, strength/lift → lifting), and the user can pick it for manual workouts.

- **DayRecord** (new in v0.7) is how the penalty job stays idempotent: a day that has a record was already judged and is never charged again. It also stores the streak history.
- **Undo** of a task adds a negative `XpEvent` equal to what that task gave (the ledger is never edited).
- SQL views built so far: `v_daily_xp` (XP gained / lost / net per day) and `v_quest_progress` (steps and steps done per quest), `v_skill_weeks` (sessions and hours per skill per week, v2.0).

- **Level, rank and total XP are not stored; they are computed** from the sum of `XpEvent.amount`.
- `Workout.external_id` (`apple:<activity>:<start>`) stops the same workout being imported twice.

> **Learning note:** this is a *ledger* (append-only log) pattern, the same way banks store transactions instead of one "balance" number. Benefits: undo is just a negative event, history charts are free, and you can change the level formula and everything recalculates. Great interview topic: "event sourcing vs. storing current state".

---

## 7. Apple Health integration

**Key constraint:** HealthKit (Apple's health data API) is only available on **iPhone and Apple Watch**. A Mac app cannot read Health data directly. So we need one of:

| Option | How | Pros | Cons |
|---|---|---|---|
| **A. Manual export import** | iPhone Health app → Profile → Export All Health Data → share `export.zip` to the Mac → Life Up parses `export.xml` with Python `lxml.iterparse` | No iOS app needed, works now, good Python parsing practice | Manual, not real-time, file can be large (hundreds of MB) |
| **B. Shortcuts automation** | An iOS Shortcut reads Health samples daily and saves JSON to iCloud Drive; desktop app reads the folder | No App Store, semi-automatic | Shortcuts' Health actions are limited; fiddly to set up |
| **C. iOS companion app** | Small SwiftUI app reads HealthKit, syncs to the desktop via iCloud/CloudKit or a backend | Real automatic sync, best UX, great portfolio piece | Needs Swift, Xcode, Apple dev account ($99/yr to install long-term on device; free account works for 7-day sideloads) |

**Health data in scope:** workouts, active + resting energy, body weight (added v1.0). Steps still decided but not imported yet. (Sleep, mindful minutes: not for now.)

**Approach (v1.0, built):** A + B together, plus manual entry, with C later.

- **Sync folder:** `iCloud Drive/Life Up` (or `~/Life Up Inbox` without iCloud; `LIFE_UP_INBOX` overrides). Files saved there on the iPhone appear on the Mac by themselves. Life Up checks it on start and every 5 minutes (and on "Sync now"), imports each file, then moves it to `imported/`.
- **What it reads:** Apple's `export.zip` / `export.xml` (option A, streamed with `iterparse`, only days from a few days before the last import), JSON from the **Health Auto Export** iPhone app (automatic daily export, paid app; recommended), or Life Up's own simple JSON that an **iOS Shortcut** can write (option B, free).
- **Manual:** "Import Health export" button to pick a file, plus typing workouts, PT, calories and weight by hand.
- **iPhone (v1.1, option C, decided):** the same Flet app runs on iPhone and reads HealthKit **live**: on start, whenever the app comes back to the front, and on "Sync now". It reads from 3 days before the newest imported day (30 days on the first run). This needs a tiny **Flet extension**, `extensions/flet-healthkit/`: a Python `HealthKit` service plus a Dart half that wraps the [`health`](https://pub.dev/packages/health) Flutter package. Samples come back as small dicts and `life_up/health/healthkit.py` turns them into a `HealthBatch` (energy deduped like the export reader: per source per day, biggest source wins). iOS never tells an app whether read access was denied, so the card tells the user where to switch it on.
- **Mac and iPhone keep separate save files for now** (open question 13).

All readers produce the same `HealthBatch` (workouts, energy, weights), and `FitnessService.import_health()` saves any batch.

> **Learning note:** this is the *adapter* pattern: many input sources, one internal format. It keeps the core app stable while integrations change.

---

### 7.1 Gym log (v1.4)

**Decided (2026-12-13):** the workout section should track lifting properly. Weights in **lb**, logged **live at the gym** on the phone.

- **Exercises:** starter list Bicep Curls, Chest Press, Matrix Leg Curl, Tricep Machine, Lat Pulldown, plus your own (typed in the routine editor, no duplicates).
- **Routines:** a saved plan, e.g. *Push day* = Chest Press 3×8, Tricep Machine 3×12. Made once, edited any time, **Start** at the gym.
- **Live workout screen** (full screen, tabs hidden): each exercise shows its target and **what you did last time**; sets come pre-filled (see "Starting weights" below). Tap ✓ per set; a **90 s rest timer** starts after each ✓. "Add set" for extras. **Finish** saves only ticked sets. v1.8 layout: a compact set table (SET · LAST · LB · REPS · ✓) per exercise, ticked sets turn green, a per-exercise counter and an overall "x of y sets" bar; timed moves (name tagged `(min)` / `(sec)`) log only the time, with no lb box and no +5 lb hint. Closing with ticked sets asks "Discard?" once.
- **Overload hint:** if every set last time hit the target reps, suggest **+5 lb**. Since v2.2 this is only the green tag next to the exercise name; it no longer fills the boxes.
- **Scroll wheels instead of typing (v2.2):** tap a number and its box grows into a small wheel right where it is (no pop-up). Tap anywhere else, another box or ✓ and it shrinks back; only one is open at a time. Used for weight, reps and time while logging, and for sets, reps and time in the routine editor. Seconds open as two wheels, minutes and seconds (90 shows as 1:30). You tap before scrolling so that swiping the page can't change a weight. Press and hold a box to type a number that isn't on the wheel.
  - Weight wheel: every 1 lb up to 30, then 2.5 lb steps up to 600 **(guess)**. An odd weight you already use is slotted in.
  - Changing a set's weight also changes the later unticked sets that had the same weight **(guess)**.
- **Starting weights (v2.2):** the weight box is never empty. Each set opens on the weight you used for that set last time. The first time, it opens on a light beginner weight for that exercise, e.g. Barbell Bench Press 45, Lat Pulldown 50, DB Curl 15, Cable Lateral Raise 5; bodyweight moves open at 0. Custom exercises are matched by words in the name, else 10 lb. The numbers are Claude's estimates **(guess)** and live in `STARTER_WEIGHTS` in `core/lifting.py`. Reps and times still open on the routine's target.
- **Exercise notes (v2.6):** each exercise has a small grey note button. Tap it and a form note opens under the exercise name; tap the note to edit it. It saves as you type. Common moves come with a starter note matched by words in the name (`STARTER_NOTES` in `core/notes.py`). Ayush's own cues are the starters for DB shoulder press, chest press, cable lateral raise and chest-supported row; the other starters are Claude's **(guess)**. "Use starter note" brings the original back, and a note you clear stays empty. Notes live in a new table, `exercise_notes`. The daily PT checklist has no notes yet.
- **Saved as** a normal lifting `Workout` (calendar, training XP and STR keep working) plus one `set_logs` row per set (weight_lb, reps). Tables: `exercises`, `routines`, `routine_items`, `set_logs` (new tables only, no changes to old ones).
- **Progress card:** pick an exercise, see a chart of **top weight** (red) and **estimated 1RM** (green, Epley: weight × (1 + reps ÷ 30)) per session, plus "last time".
- **PRs:** beating your best estimated 1RM on an exercise (not the first time) = a PR toast and **+10 XP** per exercise (max +30 per workout, XP source `pr`). Deleting the workout removes its sets and PR XP.
- **Apple Watch overlap:** an imported strength workout that overlaps a gym-log session (±15 min) is merged into it (keeps the Watch calories) instead of counted twice.

### 7.2 Fitness layout and training plan (v1.6–v1.7)

- **Fitness overview (v1.6):** three small stat tiles, then two tappable cards side by side, **Workouts** and **PT**, each opening its own page with a back arrow. The calendar, calories, weight and Health sync stay on the overview.
- **Training plan (v1.7, rethought 2026-12-29 with Ayush, in `core/plan.py`):** every day starts with 5 min easy bike, then the PT block, then the day's workout. Moves are seated, lying down or standing on both feet: no kneeling, lunging, twisting or leaning over a bench. The gym's cable machine has no seat.

| Day | Plan |
|---|---|
| Mon | PT + Push A: Chest Press 4×10, Incline DB Press 3×10, Seated DB Shoulder Press 3×10, Cable Lateral Raise 3×15, Cable Triceps Pushdown 3×12 |
| Tue | PT + Pull A: Lat Pulldown 4×10, Standing Cable Row 3×12, Face Pulls 3×15, Seated DB Curl 3×10, easy bike 20 min |
| Wed | PT + Conditioning: steady bike 25 min, Dead Bug 3×10 and Pallof Press 3×10 per side, Plank 3×30 s |
| Thu | PT + Push B: Barbell Bench Press 4×8, Seated DB Shoulder Press 3×10, Seated DB Lateral Raise 3×15, Tricep Machine 3×12 |
| Fri | PT + Pull B: Close-Grip Lat Pulldown 4×10, Standing Cable Row 3×12, Straight-Arm Cable Pulldown 3×12, Seated Hammer Curl 3×12, Cable Curl 2×15 |
| Sat | PT + Long Cardio: easy bike 40 min, lying hip flexor and hamstring stretch 2×30 s each, seated upper back openers 2×10 (stretch times are a guess) |
| Sun | PT only, rest, easy walk |

- **PT page:** the daily PT block is a 9-item checklist (knee up on stairs, stair heel + quad stretch, bodyweight squats, high knee series, Matrix leg curls, leg raises, heel slides, single leg knee up + knee bend holds, glute bridges). Tap to mark done (tap again to undo), "All done" logs the rest. Extra exercises can still be added below. PT XP is unchanged: 10 per exercise, max 40 a day.
- **Routines (one per day, Mon–Sat; Sunday is PT only):** Push A, Pull A (ends with 20 min easy bike), Conditioning, Push B, Pull B and Long Cardio are loaded once into each save. In cardio and timed moves the reps box holds minutes or seconds (the exercise name says which) and weight stays 0, so no +5 lb hint. Conditioning and Long Cardio save as **cardio** workouts (END), the rest as lifting (STR). Routines are listed in weekday order with the day shown (a flag remembers it, so a deleted routine stays deleted). Rep ranges are stored as the top of the range (e.g. 4 × 6–8 is 4 × 8): the +5 lb hint only appears once every set reaches it. Today's routine is shown first with a TODAY tag, under a line saying what today's plan is.
- **Getting the new plan:** each save gets it once, the next time the app opens. The six old routines with the same names are replaced (including any edits to them); logged sets, progress charts and your own routines stay.
- **Not built yet:** per-exercise rest times (the rest timer is still 90 s for everything).

## 8. Tech stack

**Decided (2026-11-26): Python.** Ayush wants Python as his main language, plus SQL and BI (Power BI / Tableau) skills for data / IT / AI roles.

| Layer | Choice | Why |
|---|---|---|
| Language | **Python 3.12+** | Ayush's main language; core of AI/data roles |
| Desktop UI | **[Flet](https://flet.dev)** (Python, Flutter-based) | Whole UI in Python; packages as a real macOS app (`flet build macos`); built-in Rive and Lottie controls for the character; smooth animations |
| Local database | **SQLite + SQLAlchemy 2.0** | Single file, offline. ORM for app CRUD, **hand-written SQL** for stats/report views (SQL practice) |
| Migrations | Alembic (**not added yet**; tables are created with `create_all` for now) | Add it the first time the schema changes after real data exists |
| Health import | `lxml.iterparse` (streaming) + `pandas` | `export.xml` is too big to load at once; pandas for daily aggregation |
| Analytics | SQL views + CSV export; Streamlit dashboard (optional) | Feeds Tableau or Power BI (see section 8.1) |
| Tests | **pytest** | XP/level/streak math must be unit tested |
| Tooling | `uv` (env + packages), `ruff` (lint/format) | Modern, fast Python tooling |
| iPhone (v1.1) | Same Flet app, built with `flet build ipa` on the Mac (Xcode) | One Python codebase for laptop and phone |
| HealthKit bridge | `flet-healthkit` extension (Python service + ~100 lines of Dart around the `health` package) | Apple only exposes Health to native code; the Dart half is that native piece |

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
| 5 | Health v1 approach | **Decided (v1.0):** iCloud Drive sync folder (Health Auto Export / Shortcut JSON / export.zip) + manual entry; native iPhone HealthKit app later |
| 6 | Health data | **Decided:** workouts, steps, active energy; v1.0 adds resting energy, weight and PT logs. Steps not imported yet |
| 12 | Fitness page | **Decided (v1.0):** calendar colours cardio blue / lifting red (split tile when both), PT green dot; weight in lb |
| 7 | Penalties | **Decided:** missed dailies remove XP; broken streak causes slow decay (section 4.5) |
| 8 | AI features | **Decided:** later phase |
| 9 | Backup | **Decided:** local file only for now |
| 10 | Can XP loss drop a level/rank? | **Decided:** yes, you can level down (floor: 0 XP / level 1) |
| 13 | Sync Mac and iPhone saves | **Open:** each device has its own SQLite file for now. Options later: iCloud file sync, export/import, or a small backend |
| 14 | iPhone approach | **Decided (v1.1):** one Python/Flet app on both, HealthKit through a Flet extension (not a Swift companion or a rewrite) |
| 15 | Skill levels | **Decided (v2.0):** Focus hours, scroll wheel, INT unchanged, proof star needed from Advanced up |
| 16 | Skill tree | **Decided (v2.4):** star map, checklists from the handoff doc, job progress by lines learned and not hours, no locks or perks. **Open:** first goal role (now Forward Deployed Engineer) and whether the day job counts (now a switch, off) |
| 17 | Gym log input | **Decided (v2.2):** wheel inside the number box (a bottom sheet was tried and rejected), last-used weight first, beginner weight the first time. **Open:** the beginner numbers, and whether PT, manual workout, calorie and body weight boxes get wheels too |
| 11 | Character art source | **Decided style:** Korean manhwa, original character. **Now:** Python-drawn art; AI-generated art can replace it (prompts in `docs/hero_art_prompts.md`) |

---

## 11. Build plan

### Build status (2026-12-05)

Claude built the first playable version on top of Ayush's `uv init` skeleton:

- **Done:** Phase 0 (core rules + tests), Phase 1 (SQLite ledger, Home screen, hero, XP bar, dailies), Phase 2 (Todos and Quests screens, penalty job on app start and at midnight).
- **Done from Phase 5:** Stats screen (totals, 14-day XP chart, XP log), two SQL views, CSV export.
- **Done (v1.0):** Phase 4 as the Fitness screen: workouts, PT log, calendar, calories, weight, Apple Health sync folder + file import (`src/life_up/health/`, `db/fitness.py`).
- **v1.1:** phone layout, HealthKit extension, iPhone build settings in `pyproject.toml` (`[tool.flet.ios]`), entry point `src/main.py`. Building needs Xcode on the Mac.
- **v1.2 (first iPhone run, 2026-12-12):** runs on the iPhone. Build notes: SQLAlchemy ships as its pure-Python wheel (no compiled speedups on iOS); after each `flet build ipa` turn Xcode's User Script Sandboxing off and keep Automatic signing on.
- **Not built yet:** Settings screen, "day starts at" time, Alembic, streak freeze, Rive hero art (Phase 3), steps import, Mac/iPhone save sync, dashboards, AI features.
- Real layout uses uv's `src/` layout: `src/life_up/{core,db,ui}`, tests in `tests/`. Save file: `~/.life_up/life_up.db`.
- 62 tests pass, `ruff check` clean.

### Phase 0: game engine (no UI) — **done**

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
| 4 | Apple Health import + Fitness screen — **done (v1.0)** |
| 5 | Stats, SQL views, CSV export, Tableau / Power BI / Streamlit dashboards, settings, backup |
| 6 | iPhone version: same Flet app + HealthKit extension — **in progress (v1.1)** |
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
| 2026-12-05 | v1.1 | iPhone version decided and coded: same Python/Flet app on iPhone (decision 14). New section 2.0 phone layout (bottom tabs, one column). Section 7: live HealthKit sync via the `flet-healthkit` extension (Python + Dart around the `health` package), synced on open/resume. Tech stack: `flet build ipa`. Mac and iPhone saves stay separate for now (open question 13). Non-goals no longer exclude a phone app. |
| 2026-12-12 | v1.2 | First run on a real iPhone. Todo XP lowered: base 10 (Easy 10, Medium 20, Hard 30; was 25/50/75). Phone fixes: taller bottom tab bar, wider difficulty picker, weight chart layout that debug builds accept. |
| 2026-12-13 | v1.3 | Character stats STR/END/INT/DIS starting at 10 with diminishing gains, a +0.3/day cap and decay toward 10 (section 4.6). Mastery tiers by stat value with fun names and milestone badges. Weekly rule: fewer than 3 workouts = −20 XP each. Full-screen Focus (Pomodoro) timer with a warm sun-lamp background, +10 XP and +INT per session (section 4.7). Stats tab renamed Hero. Skills list planned for later. |
| 2026-12-13 | v1.4 | Gym log (section 7.1): starter exercises + custom, routines, full-screen live workout with last-time weights, ✓ per set, 90 s rest timer and +5 lb overload hint; progress chart (top weight, est. 1RM); PR toasts +10 XP; Apple Watch strength workouts merge into logged sessions. Weights in lb. |
| 2026-12-13 | v1.5 | Home hero card restyled as a game HUD: faint stats in the stage corners, best mastery titles under the name, light beam, pulsing floor ring, corner brackets, steel-blue Recruit glow. Planned: 3 selectable character styles (section 3). |
| 2026-12-02 | v1.0 | Fitness page (section 2): workout calendar (cardio blue, lifting red, split for both, PT dot), daily workouts, PT log, calories (active/total), weight chart. Health approach decided (section 7): iCloud Drive sync folder for Health Auto Export / Shortcut JSON / export.zip, plus manual entry; iPhone HealthKit app later. Data model: Workout, PtLog, DailyEnergy, BodyWeight replace HealthSample. XP: PT 10/exercise (max 40/day, guess); training XP synced per day, none before the hero existed. Steps not imported yet. |
| 2026-12-02 | v0.9 | Visual glow-up (new section 2.1): glass cards over a glowing gradient background, Rajdhani + Barlow fonts, rounded icons on glowing tiles, game-style hero area (platform, spotlight, sparks, rank emblem, level ring, next-form bar), smoother animations (slide-in cards, growing XP bar, floating +XP, full-screen level-up burst). |
| 2026-12-01 | v0.8 | Hero art style decided: dark Korean manhwa, original character. New Python-drawn art for all 6 stages (`tools/hero_art.py`), shown as images with a drop-in slot for AI art; stage looks table rewritten; decision 11 updated. |
| 2026-12-01 | v0.7 | First playable build (Phases 0–2 + Stats/CSV). Rules clarified: passing days cost nothing, decay starts on the 2nd failed day in a row, no-daily days are neutral, half-up rounding. Quests finish via a Claim button (or "mark done anyway"). Data model: DayRecord table, Task.archived_at, Completion.for_date, XpEvent.note. Alembic deferred. Placeholder shape-drawn hero for all 6 stages. Build status added to section 11. |
| 2026-11-27 | v0.6 | Section 11 rewritten as a build plan: detailed Phase 0 (setup, project layout, core logic + tests) and renumbered later phases. |
| 2026-11-26 | v0.5 | Decided: XP losses can drop your level, rank and character stage (floor 0 XP). Added level-down animation. |
| 2026-11-26 | v0.4 | Decisions: human hero character (new stage names), ranks by level only, n − 1 streak rule, XP penalties + decay (new section 4.5), health data = workouts/steps/active energy (added active-energy XP), AI later, local backup. Data model: penalty source, negative amounts, for_date. Section 10 turned into a decisions table. Replaced § with "section". |
| 2026-11-26 | v0.3 | Analytics made BI-tool neutral: Tableau added (native on Mac; Tableau Public privacy warning), Power BI kept for later on a Windows VM. Added interview question 8. |
| 2026-11-26 | v0.2 | Stack decided: Python (Flet UI, SQLite + SQLAlchemy, lxml/pandas, pytest). Added section 8.1 Analytics & Power BI (SQL views, CSV export, Mac caveat). Updated build phases and interview questions. |
| 2026-11-26 | v0.1 | First draft: screens, character stages, XP/level/rank rules, data model, Apple Health options, tech stack proposal, open questions. |
| 2026-12-13 | v1.6 | Hero stages now change at the same levels as ranks (1, 10, 20, 30, 40, 50; was 1, 5, 10, 20, 35, 50), so every rank-up is a transformation. New stage looks and VRoid Studio art tips (section 3). |
| 2026-12-13 | v1.7 | Fitness overview with tappable Workouts / PT cards (side by side on phone) opening their own pages. Ayush's training plan (section 7.2): daily PT block as a checklist, a routine for every day Mon–Sat (Push A, Pull A, Conditioning, Push B, Pull B, Long Cardio) loaded once, today's routine highlighted. |
| 2026-12-19 | v1.8 | Progressive disclosure: Todos tab no longer lists quest steps (they live on Quests) and drops the always-open add form for a ghost row at the bottom (picked from 3 prototypes). Quests page: folded quest cards, ghost rows for new quests and steps, rare actions in a ⋯ menu. Swipe left on a todo for Archive / Delete (replaces the archive icon; Delete takes back the XP). Live workout restyled as a compact set table with last-time per set, green ticked sets, progress bar; timed exercises log time only. |
| 2026-12-19 | v1.9 | Focus: a sunflower that grows every session and blooms on the 4th, a wandering sun lamp, soft original music with a mute button (section 4.7). |
| 2026-12-26 | v2.0 | Skill levels (new section 4.8): scroll wheel on the Focus screen, Skills page opened from Hero, titles Novice to Grandmaster by Focus hours, proof projects that earn a star, Ayush's 9 study plan skills. New tables Skill, SkillEvent, SkillQuest and view `v_skill_weeks`. The Focus label box is replaced by the wheel. |
| 2026-12-28 | v2.1 | Skill tree (new section 4.9): 11 more skills, 11 job roles, one goal role with progress, tree and list views, Focus wheel puts started and goal skills first, optional day job hours on IT Support. New table SkillCredit. |
| 2026-12-28 | v2.2 | Gym log (section 7.1): number boxes turn into scroll wheels in place, in the live workout and the routine editor. Weights open on what you used last time, or a beginner weight the first time. The +5 lb hint is now only a tag and no longer fills the boxes. |
| 2026-12-28 | v2.3 | Skill tree redrawn as rings (section 4.9). Each skill has a checklist from the handoff doc, job progress counts lines learned instead of hours, three skills renamed, "ROLE REACHED!" is now "JOB READY!". New table SkillCheck. |
| 2026-12-28 | v2.4 | Skill tree is now the star map (section 4.9), the design Ayush meant: a dot for every line, tap a dot to read and mark it, one wheel at a time on the phone. Replaces the rings from v2.3. Saved progress is unchanged. |
| 2026-12-29 | v2.5 | Focus reminders on iPhone: a lock-screen banner while the timer runs and an alert with sound when it ends. |
| 2026-12-29 | v2.6 | Exercise notes (section 7.1): a small button on each exercise in the live workout opens a form note you can edit, with starter notes for common moves. New table ExerciseNote. |
| 2026-12-29 | v2.7 | Simpler training plan (section 7.2): 4 or 5 lifts a day, 57 lifting sets a week, no bench-supported or seated cable rows, no kneeling moves, steady bike instead of intervals. Replaces the old routines once per save; logged sets stay. |
