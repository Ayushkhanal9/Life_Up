"""The skill tree: how skills branch, which job roles they reach and how close you are.

No database. The study plan's nine skills stay in core/study_plan.py; this file
adds eleven more, says what each skill grows from, and lists the job roles.
What to learn inside each skill is in core/skill_lists.py.
"""

from dataclasses import dataclass

from life_up.core.skill_lists import SKILL_LISTS
from life_up.core.study_plan import SKILLS, PlannedSkill


@dataclass(frozen=True)
class Role:
    name: str
    icon: str
    grows_from: str  # the last skill on its branch
    needs: dict[str, int]  # skill -> how much of its checklist: BASICS, WHOLE or COMPLETE


# fmt: off
# What each skill grows from. None = it grows from the ground.
# Interviewing is left out on purpose: it isn't a branch, every role uses it.
PARENT = {
    "Shell & Git": None, "Python": "Shell & Git", "CS Basics": "Python", "SQL": "Python",
    "APIs": "SQL", "Web Apps": "APIs", "Cloud": "APIs", "AI Apps": "APIs",
    "ML Basics": "AI Apps", "Customer Work": "AI Apps",
    "Data Analysis": "SQL", "Dashboards": "Data Analysis",
    "Business Analysis": "Data Analysis", "Data Pipelines": "Data Analysis",
    "IT Support": None, "Active Directory": "IT Support", "Computer Networks": "IT Support",
    "Security": "Computer Networks", "Software Training": "IT Support",
}

NEW_SKILLS = [
    PlannedSkill(
        "IT Support", "COMPUTER_ROUNDED",
        "Windows, macOS, iOS, hardware, tickets, writing guides",
        (), "Write five how-to guides", "easy",
        ("Write 5 guides with no company details", "Someone follows one without help"),
    ),
    PlannedSkill(
        "Active Directory", "BADGE_ROUNDED",
        "Active Directory, Entra ID, Microsoft 365, MFA, Intune",
        ("IT Support",), "Run a practice company's logins", "medium",
        ("Create 10 test users and 3 groups", "Turn on MFA", "Add and remove a user from a checklist"),
    ),
    PlannedSkill(
        "Computer Networks", "ROUTER_ROUNDED",
        "TCP/IP, DNS, DHCP, Wi-Fi, VPN, firewalls",
        ("IT Support",), "Map and fix a home network", "medium",
        ("Draw your home network", "Break DNS on purpose and fix it", "Write down how you found it"),
    ),
    PlannedSkill(
        "Security", "SHIELD_ROUNDED",
        "Logs, alerts, SIEM tools, common attacks, incident reports",
        ("Computer Networks", "Active Directory"), "Catch a practice attack", "hard",
        ("Collect logs from a practice machine", "Alert on repeated failed logins", "Write a one-page incident report"),
    ),
    PlannedSkill(
        "Software Training", "CO_PRESENT_ROUNDED",
        "Live demos, short videos, guides, checking people learned it",
        ("IT Support",), "Teach a tool to three people", "medium",
        ("Record a 5-minute demo", "Run one live session", "All three can do it alone"),
    ),
    PlannedSkill(
        "Data Analysis", "QUERY_STATS_ROUNDED",
        "Excel, pandas, cleaning data, basic statistics",
        ("SQL", "Python"), "Find the story in ticket desk data", "medium",
        ("Clean 500 practice tickets in pandas", "Answer 3 questions in Excel", "Write one page on what to change"),
    ),
    PlannedSkill(
        "Dashboards", "INSERT_CHART_ROUNDED",
        "Tableau, Power BI, picking metrics, clear charts",
        ("Data Analysis",), "Ticket desk dashboard", "medium",
        ("Build it in Tableau or Power BI", "Show 3 numbers a manager needs", "Someone else answers a question with it"),
    ),
    PlannedSkill(
        "Business Analysis", "ACCOUNT_TREE_ROUNDED",
        "Interviews, process maps, requirements, user stories",
        ("Data Analysis",), "Plan one ticket desk feature", "medium",
        ("Interview 2 users", "Draw the process before and after", "Write requirements a developer could build"),
    ),
    PlannedSkill(
        "Data Pipelines", "SYNC_ALT_ROUNDED",
        "Data models, warehouses, dbt, scheduled jobs, quality checks",
        ("Data Analysis", "Python"), "Nightly ticket pipeline", "hard",
        ("Load tickets into a warehouse every night", "Catch bad rows automatically", "Rebuild the tables with dbt"),
    ),
    PlannedSkill(
        "Web Apps", "WEB_ROUNDED",
        "HTML, CSS, JavaScript, TypeScript, React",
        ("APIs", "CS Basics"), "Ticket desk web page", "hard",
        ("Build the page in React", "Connect it to your API", "Make it work on a phone"),
    ),
    PlannedSkill(
        "ML Basics", "PSYCHOLOGY_ROUNDED",
        "Training and test data, scikit-learn, embeddings, PyTorch basics",
        ("AI Apps", "Python"), "Train a ticket sorter", "hard",
        ("Split tickets into training and test sets", "Train it with scikit-learn", "Compare it with the AI helper"),
    ),
]

# How much of a skill's checklist a job needs. Each level includes the ones before it.
BASICS, WHOLE, COMPLETE = 1, 2, 3
LEVEL_NAMES = {BASICS: "Basics", WHOLE: "Whole list", COMPLETE: "Complete"}
PROJECT = "project"  # the key of a skill's finish project; its proof star ticks it

B, W, C = BASICS, WHOLE, COMPLETE
ROLES = [
    Role("IT Specialist", "SUPPORT_ROUNDED", "Active Directory",
         {"Active Directory": C, "IT Support": W, "Computer Networks": B, "Shell & Git": B,
          "Interviewing": B}),
    Role("Security Analyst", "SECURITY_ROUNDED", "Security",
         {"Security": C, "Computer Networks": W, "IT Support": B, "Active Directory": B, "Python": B,
          "Interviewing": B}),
    Role("AI Adoption Specialist", "TIPS_AND_UPDATES_ROUNDED", "Software Training",
         {"Software Training": C, "IT Support": B, "AI Apps": B, "Interviewing": B}),
    Role("Data Analyst", "ANALYTICS_ROUNDED", "Dashboards",
         {"Dashboards": C, "SQL": W, "Data Analysis": W, "Shell & Git": B, "Python": B,
          "Interviewing": B}),
    Role("Business Analyst", "SCHEMA_ROUNDED", "Business Analysis",
         {"Business Analysis": C, "Shell & Git": B, "Python": B, "SQL": B, "Data Analysis": B,
          "Dashboards": B, "Interviewing": B}),
    Role("Data Engineer", "DNS_ROUNDED", "Data Pipelines",
         {"Data Pipelines": C, "Python": W, "SQL": W, "Shell & Git": B, "Data Analysis": B,
          "Cloud": B, "Interviewing": W}),
    Role("Software Engineer", "TERMINAL_ROUNDED", "Web Apps",
         {"Web Apps": C, "Python": W, "CS Basics": W, "APIs": W, "Shell & Git": B, "SQL": B,
          "Cloud": B, "Interviewing": W}),
    Role("Cloud Engineer", "CLOUD_DONE_ROUNDED", "Cloud",
         {"Cloud": C, "Shell & Git": W, "Computer Networks": W, "Python": B, "SQL": B, "APIs": B,
          "Interviewing": W}),
    Role("AI Engineer", "AUTO_AWESOME_ROUNDED", "ML Basics",
         {"AI Apps": C, "Python": W, "APIs": W, "Shell & Git": B, "CS Basics": B, "SQL": B,
          "Cloud": B, "ML Basics": B, "Interviewing": W}),
    Role("Solutions Engineer", "HANDSHAKE_ROUNDED", "Customer Work",
         {"Customer Work": C, "APIs": W, "Software Training": W, "Shell & Git": B, "Python": B,
          "SQL": B, "AI Apps": B, "Interviewing": W}),
    Role("Forward Deployed Engineer", "ROCKET_LAUNCH_ROUNDED", "Customer Work",
         {"AI Apps": C, "Customer Work": C, "Python": W, "SQL": W, "APIs": W, "Shell & Git": B,
          "CS Basics": B, "Cloud": B, "Interviewing": W}),
]

# Where each ring sits in the drawing: 760 wide, y grows downward, the ground is at 822.
POS = {
    "Shell & Git": (384, 736), "Python": (384, 640), "SQL": (384, 532), "APIs": (384, 416),
    "AI Apps": (384, 276), "Customer Work": (384, 162), "IT Support": (172, 736),
    "Active Directory": (60, 632), "Computer Networks": (172, 632), "Software Training": (284, 632),
    "Security": (172, 540), "CS Basics": (506, 632), "Data Analysis": (588, 518),
    "Dashboards": (476, 416), "Business Analysis": (588, 416), "Data Pipelines": (700, 416),
    "Web Apps": (272, 306), "Cloud": (152, 356), "ML Basics": (508, 212),
    "IT Specialist": (60, 530), "Security Analyst": (172, 450),
    "AI Adoption Specialist": (284, 530), "Data Analyst": (476, 316),
    "Business Analyst": (588, 316), "Data Engineer": (700, 316), "Software Engineer": (272, 202),
    "Cloud Engineer": (152, 256), "AI Engineer": (508, 116), "Solutions Engineer": (240, 86),
    "Forward Deployed Engineer": (384, 52), "Interviewing": (660, 60),
}
# fmt: on

ALL_SKILLS = {s.name: s for s in [*SKILLS, *NEW_SKILLS]}
ROLE_BY_NAME = {r.name: r for r in ROLES}
DEFAULT_GOAL = "Forward Deployed Engineer"

# Real work that can count once toward a skill: skill -> (hours, what it was).
# It's a switch on the Skills page, off until Ayush turns it on.
HEAD_START = {"IT Support": (25, "Day job")}

# Skills renamed since v2.1: old name -> new name. Their hours stay.
RENAMED = {
    "Accounts & Access": "Active Directory",
    "Networking": "Computer Networks",
    "Training & Demos": "Software Training",
}


def needed_keys(skill: str, level: int) -> set[str]:
    """The checklist keys a job needs from a skill: "b1", "r2"... and the project if it wants it all."""
    lists = SKILL_LISTS[skill]
    keys = set(lists.basics)
    if level >= WHOLE:
        keys |= set(lists.rest)
    if level >= COMPLETE:
        keys.add(PROJECT)
    return keys


@dataclass(frozen=True)
class RoleProgress:
    role: Role
    parts: dict[str, tuple[int, int]]  # skill -> (learned, needed)

    @property
    def learned(self) -> int:
        return sum(done for done, _ in self.parts.values())

    @property
    def total(self) -> int:
        return sum(needed for _, needed in self.parts.values())

    @property
    def progress(self) -> float:
        return self.learned / self.total

    @property
    def reached(self) -> bool:
        return self.learned == self.total


def role_progress(role: Role, learned: dict[str, frozenset[str]]) -> RoleProgress:
    """How close you are to a job, from the checklist keys learned in each skill."""
    parts = {}
    for skill, level in role.needs.items():
        keys = needed_keys(skill, level)
        parts[skill] = (len(keys & learned.get(skill, frozenset())), len(keys))
    return RoleProgress(role, parts)
