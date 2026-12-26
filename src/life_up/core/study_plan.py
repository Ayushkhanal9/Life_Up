"""Ayush's study plan as skills (v2.0): what to learn, in order, and the project
that proves each one. One project, "ticket desk", grows through most of them.

Loaded once per save by `SkillsService.ensure_plan()`. A proof project only
becomes a quest when you tap it on the Skills page.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PlannedSkill:
    name: str
    icon: str  # a Material icon name, see ui/skills.py
    topics: str
    builds_on: tuple[str, ...]
    proof: str  # the quest title
    difficulty: str  # sets the quest's XP
    steps: tuple[str, ...]  # the plan's "Done when" test


SKILLS = [
    PlannedSkill(
        "Shell & Git",
        "TERMINAL_ROUNDED",
        "Six shell commands, commits, GitHub",
        (),
        "Set up the ticket desk repo",
        "easy",
        ("Create the ticket-desk repo", "Write and run hello.py", "Push it to GitHub"),
    ),
    PlannedSkill(
        "Python",
        "CODE_ROUNDED",
        "Functions, loops, dictionaries, errors, tests, files, JSON, classes",
        ("Shell & Git",),
        "Ticket desk v1: terminal app",
        "medium",
        ("The app runs in the terminal", "Tickets are saved to JSON", "5 tests pass"),
    ),
    PlannedSkill(
        "SQL",
        "STORAGE_ROUNDED",
        "Filters, joins, grouping, window functions, CTEs, table design",
        ("Python",),
        "Ticket desk v2: SQLite",
        "medium",
        ("Tickets are stored in SQLite", "Three questions answered in SQL"),
    ),
    PlannedSkill(
        "CS Basics",
        "MEMORY_ROUNDED",
        "Big-O, memory, data structures, easy LeetCode",
        ("Python",),
        "Show the CS basics",
        "medium",
        ("Solve 3 easy LeetCode problems a week", "Explain why dictionary lookup is fast"),
    ),
    PlannedSkill(
        "APIs",
        "API_ROUNDED",
        "HTTP, FastAPI, Postgres, logs, sign-in, secrets",
        ("Python", "SQL"),
        "Ticket desk v3: web API",
        "hard",
        ("The web API works", "It sends a Slack alert", "15 tests pass"),
    ),
    PlannedSkill(
        "Cloud",
        "CLOUD_ROUNDED",
        "Docker, GitHub Actions, AWS",
        ("APIs", "Shell & Git"),
        "Ticket desk goes live",
        "medium",
        ("It runs at a public link", "A broken test stops a deploy"),
    ),
    PlannedSkill(
        "AI Apps",
        "SMART_TOY_ROUNDED",
        "Model calls, RAG, agents, evals, MCP",
        ("Python", "APIs"),
        "Ticket desk v4: AI helper",
        "hard",
        ("The AI helper answers tickets", "It is scored on 50 real questions"),
    ),
    PlannedSkill(
        "Customer Work",
        "SUPPORT_AGENT_ROUNDED",
        "User interviews, scoping, measuring results",
        ("AI Apps",),
        "Get a real user for ticket desk",
        "hard",
        ("Someone else used it in the last 7 days", "Measure a before-and-after number"),
    ),
    PlannedSkill(
        "Interviewing",
        "RECORD_VOICE_OVER_ROUNDED",
        "Coding, system design, decomposition, role-play, stories",
        ("Customer Work",),
        "Pass two mock interviews in a row",
        "medium",
        ("First full mock without freezing", "Second in a row without freezing"),
    ),
]

BY_NAME = {p.name: p for p in SKILLS}
