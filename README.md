# Life Up — About

> Reference and context file. Read this first before working on Life Up.
> Last updated: 2026-11-26 (v0.5: core game decisions)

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
| **Health sync** | Pull workouts and health data from Apple Health and turn them into XP. |

## Platform

- **Stack:** Python (Flet desktop UI, SQLite + SQL). Also a playground for SQL and BI practice (Tableau, Power BI). Details in DESIGN.md section 8.

- **First target:** a desktop app for a laptop (macOS first, since the data source is Apple).
- **Later:** an iPhone companion app to read Apple Health (HealthKit only runs on iPhone/Apple Watch, not on Mac).

## Who

- **Owner / developer:** Ayush.
- Built as a learning project to practise Python, SQL, Tableau/Power BI, and software/AI engineering, and as a portfolio piece for IT / AI engineer roles.

## How we work

- Design first, then code. No app code until the design is agreed.
- Design lives in [DESIGN.md](./DESIGN.md).
- **Standing rule:** whenever the design changes in a session, Claude tells Ayush what changed at the end of the session, *then* updates `DESIGN.md` (and its changelog).
- Claude adds short **learning notes** explaining design choices, and can turn decisions into interview practice questions.

## Files

| File | Purpose |
|---|---|
| `ABOUT.md` | This file. Project overview and context. |
| `DESIGN.md` | Living design document: features, data model, XP rules, tech stack, open questions, changelog. |
