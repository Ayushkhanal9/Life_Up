"""The skill tree: how skills branch and which job roles they reach.

No database. The study plan's nine skills stay in core/study_plan.py; this file
adds eleven more, says what each skill grows from, and lists the job roles.
"""

from dataclasses import dataclass

from life_up.core.skills import TITLES, skill_level
from life_up.core.study_plan import SKILLS, PlannedSkill


@dataclass(frozen=True)
class Role:
    name: str
    icon: str
    grows_from: str  # the last skill on its branch; the role also needs this skill's star
    needs: dict[str, str]  # skill -> title from core/skills.py; covers the role's whole branch


# fmt: off
# What each skill grows from. None = it grows from the ground.
# Interviewing is left out on purpose: it isn't a branch, every role uses it.
PARENT = {
    "Shell & Git": None, "Python": "Shell & Git", "CS Basics": "Python", "SQL": "Python",
    "APIs": "SQL", "Web Apps": "APIs", "Cloud": "APIs", "AI Apps": "APIs",
    "ML Basics": "AI Apps", "Customer Work": "AI Apps",
    "Data Analysis": "SQL", "Dashboards": "Data Analysis",
    "Business Analysis": "Data Analysis", "Data Pipelines": "Data Analysis",
    "IT Support": None, "Accounts & Access": "IT Support", "Networking": "IT Support",
    "Security": "Networking", "Training & Demos": "IT Support",
}

NEW_SKILLS = [
    PlannedSkill(
        "IT Support", "COMPUTER_ROUNDED",
        "Windows, macOS, iOS, hardware, tickets, writing guides",
        (), "Write five how-to guides", "easy",
        ("Write 5 guides with no company details", "Someone follows one without help"),
    ),
    PlannedSkill(
        "Accounts & Access", "BADGE_ROUNDED",
        "Active Directory, Entra ID, Microsoft 365, MFA, Intune",
        ("IT Support",), "Run a practice company's logins", "medium",
        ("Create 10 test users and 3 groups", "Turn on MFA", "Add and remove a user from a checklist"),
    ),
    PlannedSkill(
        "Networking", "ROUTER_ROUNDED",
        "TCP/IP, DNS, DHCP, Wi-Fi, VPN, firewalls",
        ("IT Support",), "Map and fix a home network", "medium",
        ("Draw your home network", "Break DNS on purpose and fix it", "Write down how you found it"),
    ),
    PlannedSkill(
        "Security", "SHIELD_ROUNDED",
        "Logs, alerts, SIEM tools, common attacks, incident reports",
        ("Networking", "Accounts & Access"), "Catch a practice attack", "hard",
        ("Collect logs from a practice machine", "Alert on repeated failed logins", "Write a one-page incident report"),
    ),
    PlannedSkill(
        "Training & Demos", "CO_PRESENT_ROUNDED",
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

B, I, A = "Beginner", "Intermediate", "Advanced"
ROLES = [
    Role("IT Specialist", "SUPPORT_ROUNDED", "Accounts & Access",
         {"IT Support": I, "Accounts & Access": I, "Networking": B, "Shell & Git": B}),
    Role("Security Analyst", "SECURITY_ROUNDED", "Security",
         {"Security": I, "Networking": I, "IT Support": B, "Accounts & Access": B, "Python": B}),
    Role("AI Adoption Specialist", "TIPS_AND_UPDATES_ROUNDED", "Training & Demos",
         {"Training & Demos": I, "IT Support": B, "AI Apps": B}),
    Role("Data Analyst", "ANALYTICS_ROUNDED", "Dashboards",
         {"SQL": I, "Data Analysis": I, "Dashboards": I, "Shell & Git": B, "Python": B}),
    Role("Business Analyst", "SCHEMA_ROUNDED", "Business Analysis",
         {"Business Analysis": I, "Shell & Git": B, "Python": B, "SQL": B, "Data Analysis": B,
          "Dashboards": B}),
    Role("Data Engineer", "DNS_ROUNDED", "Data Pipelines",
         {"Data Pipelines": A, "Python": I, "SQL": I, "Shell & Git": B, "Data Analysis": B,
          "Cloud": B}),
    Role("Software Engineer", "TERMINAL_ROUNDED", "Web Apps",
         {"Web Apps": A, "Python": I, "CS Basics": I, "APIs": I, "Shell & Git": B, "SQL": B,
          "Cloud": B}),
    Role("Cloud Engineer", "CLOUD_DONE_ROUNDED", "Cloud",
         {"Cloud": A, "Shell & Git": I, "Networking": I, "Python": B, "SQL": B, "APIs": B}),
    Role("AI Engineer", "AUTO_AWESOME_ROUNDED", "ML Basics",
         {"AI Apps": A, "Python": I, "APIs": I, "Shell & Git": B, "CS Basics": B, "SQL": B,
          "Cloud": B, "ML Basics": B}),
    Role("Solutions Engineer", "HANDSHAKE_ROUNDED", "Customer Work",
         {"Customer Work": I, "Training & Demos": I, "APIs": I, "Shell & Git": B, "Python": B,
          "SQL": B, "AI Apps": B}),
    Role("Forward Deployed Engineer", "ROCKET_LAUNCH_ROUNDED", "Customer Work",
         {"AI Apps": A, "Customer Work": A, "Python": I, "SQL": I, "APIs": I, "Shell & Git": B,
          "CS Basics": B, "Cloud": B}),
]

# Where each circle sits in the drawing: 760 wide, 1010 tall, y grows downward.
POS = {
    "Shell & Git": (384, 912), "Python": (384, 832), "SQL": (384, 732), "APIs": (384, 592),
    "AI Apps": (384, 444), "Customer Work": (384, 304), "IT Support": (172, 896),
    "Accounts & Access": (72, 808), "Networking": (172, 796), "Training & Demos": (272, 808),
    "Security": (172, 716), "CS Basics": (506, 808), "Data Analysis": (588, 696),
    "Dashboards": (488, 596), "Business Analysis": (588, 580), "Data Pipelines": (688, 596),
    "Web Apps": (272, 520), "Cloud": (152, 500), "ML Basics": (508, 376),
    "IT Specialist": (72, 716), "Security Analyst": (172, 632),
    "AI Adoption Specialist": (272, 716), "Data Analyst": (488, 508),
    "Business Analyst": (588, 492), "Data Engineer": (688, 508), "Software Engineer": (272, 428),
    "Cloud Engineer": (152, 408), "AI Engineer": (508, 288), "Solutions Engineer": (248, 228),
    "Forward Deployed Engineer": (384, 136), "Interviewing": (632, 136),
}
# fmt: on

ALL_SKILLS = {s.name: s for s in [*SKILLS, *NEW_SKILLS]}
ROLE_BY_NAME = {r.name: r for r in ROLES}
DEFAULT_GOAL = "Forward Deployed Engineer"

# Real work that can count once toward a skill: skill -> (hours, what it was).
# It's a switch on the Skills page, off until Ayush turns it on.
HEAD_START = {"IT Support": (25, "Day job")}

HOURS = {title: hours for hours, title in TITLES}


@dataclass(frozen=True)
class RoleProgress:
    role: Role
    hours: float  # hours that count: each skill stops at its target
    total: float
    missing: tuple[str, ...]  # skills still below their title
    needs_star: bool  # the last skill on the branch has no proof star yet

    @property
    def progress(self) -> float:
        return self.hours / self.total

    @property
    def reached(self) -> bool:
        return not self.missing and not self.needs_star


def role_progress(role: Role, minutes: dict[str, float], starred: set[str]) -> RoleProgress:
    """How close you are to a role, from each skill's minutes and stars."""
    done, missing = 0.0, []
    for skill, title in role.needs.items():
        have = minutes.get(skill, 0.0)
        done += min(have / 60, HOURS[title])
        if HOURS[skill_level(have, skill in starred).title] < HOURS[title]:
            missing.append(skill)
    total = sum(HOURS[title] for title in role.needs.values())
    return RoleProgress(role, done, total, tuple(missing), role.grows_from not in starred)
