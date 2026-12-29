"""The app shell: background, navigation, screen refresh, animations and game reactions."""

import asyncio
import os
import zipfile
from datetime import date, datetime, time, timedelta
from pathlib import Path

import flet as ft

from life_up.core.stats import STAT_NAMES
from life_up.db.database import make_engine
from life_up.db.game import Game, PlayerStatus
from life_up.db.skills import roles_for
from life_up.health.healthkit import parse_samples
from life_up.health.inbox import inbox_folder, mark_imported, pending_files, read_any
from life_up.ui import theme as t
from life_up.ui.effects import burst
from life_up.ui.fitness import build_fitness
from life_up.ui.hero import Hero
from life_up.ui.home import build_home
from life_up.ui.quests import build_quests
from life_up.ui.stats import build_stats
from life_up.ui.tasks import build_tasks

SCREENS = [
    ("home", "Home", ft.Icons.SPACE_DASHBOARD_OUTLINED, ft.Icons.SPACE_DASHBOARD_ROUNDED, build_home),
    ("quests", "Quests", ft.Icons.EMOJI_EVENTS_OUTLINED, ft.Icons.EMOJI_EVENTS_ROUNDED, build_quests),
    ("tasks", "Todos", ft.Icons.TASK_ALT_OUTLINED, ft.Icons.TASK_ALT_ROUNDED, build_tasks),
    ("fitness", "Fitness", ft.Icons.FITNESS_CENTER_OUTLINED, ft.Icons.FITNESS_CENTER_ROUNDED, build_fitness),
    ("stats", "Hero", ft.Icons.SHIELD_OUTLINED, ft.Icons.SHIELD_ROUNDED, build_stats),
]


class LifeUpApp:
    def __init__(self, page: ft.Page, game: Game):
        self.page = page
        self.game = game
        self.screen = "home"
        self.ui_state: dict = {}  # small bits of screen state, e.g. "show done todos"
        status = game.status()
        self.hero = Hero(status.stage)
        self.shown_progress = 0.0  # what the XP bar showed last time (so it can grow from there)
        self.shown_level = status.level.level
        self._after_render: list = []
        self.focus = None  # the open Focus timer, if any (ui/focus.py)
        self.lift = None  # the open live workout, if any (ui/lift.py)
        self._mastery: dict[str, int] = {}  # last seen mastery tier per stat, for "tier up" toasts
        self.entering = True  # True right after switching screens: cards slide in
        self.mobile = is_phone(page)  # phone layout: bottom tabs, one column of cards
        self.health_inbox = inbox_folder()  # iCloud Drive/Life Up: health files land here
        self.healthkit = None  # on iPhone: live Apple Health access (see start_healthkit)
        self.notifier = None  # on iPhone: lock-screen banners for the Focus timer (start_notifier)
        self._syncing = False
        self.content = ft.Container(expand=True)
        self.rail = ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.ALL,
            bgcolor=ft.Colors.TRANSPARENT,
            indicator_color=ft.Colors.with_opacity(0.25, t.ACCENT),
            min_width=92,
            group_alignment=-0.85,
            leading=ft.Container(
                ft.Column(
                    [t.gradient_text("LIFE", 24), t.gradient_text("UP", 24)],
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.Padding.only(top=18, bottom=22),
            ),
            selected_label_text_style=ft.TextStyle(font_family="BodyBold", color=t.TEXT),
            unselected_label_text_style=ft.TextStyle(font_family="Body", color=t.TEXT_DIM),
            destinations=[
                ft.NavigationRailDestination(icon=icon, selected_icon=sel, label=label)
                for _, label, icon, sel, _ in SCREENS
            ],
            on_change=lambda e: self.go(SCREENS[e.control.selected_index][0]),
        )

    # ---------- layout & navigation ----------

    def mount(self) -> None:
        """Build the app frame: side rail on a laptop, bottom tab bar on a phone."""
        self.page.controls.clear()
        t.set_compact(self.mobile)
        if self.mobile:
            self._mount_phone()
        else:
            self._mount_desktop()
        self.refresh()

    def _mount_phone(self) -> None:
        self.content.padding = ft.Padding.only(left=12, right=12, top=8, bottom=0)
        self.page.navigation_bar = ft.NavigationBar(
            selected_index=[s[0] for s in SCREENS].index(self.screen),
            bgcolor="#141126",
            indicator_color=ft.Colors.with_opacity(0.25, t.ACCENT),
            label_behavior=ft.NavigationBarLabelBehavior.ALWAYS_SHOW,
            destinations=[
                ft.NavigationBarDestination(icon=icon, selected_icon=sel, label=label)
                for _, label, icon, sel, _ in SCREENS
            ],
            on_change=lambda e: self.go(SCREENS[e.control.selected_index][0]),
        )
        self.page.add(ft.Stack([t.background(), ft.SafeArea(self.content, expand=True)], expand=True))

    def _mount_desktop(self) -> None:
        self.content.padding = ft.Padding.only(left=8, right=24, top=22, bottom=16)
        self.page.navigation_bar = None
        rail_panel = ft.Container(
            self.rail,
            margin=ft.Margin.only(left=14, top=14, bottom=14, right=8),
            border_radius=24,
            border=ft.Border.all(1, t.GLASS_BORDER),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_CENTER,
                end=ft.Alignment.BOTTOM_CENTER,
                colors=[t.GLASS_TOP, t.GLASS_BOTTOM],
            ),
            blur=ft.Blur(20, 20),
        )
        self.page.add(
            ft.Stack(
                [t.background(), ft.Row([rail_panel, self.content], expand=True, spacing=0)], expand=True
            )
        )

    def on_resize(self, _e=None) -> None:
        """Switch between phone and laptop layouts when the window crosses the breakpoint."""
        mobile = is_phone(self.page)
        if mobile != self.mobile:
            self.mobile = mobile
            self.entering = True
            self.mount()

    def go(self, screen: str) -> None:
        if screen != self.screen:
            self.ui_state["fit_page"] = None  # tabs always open on their overview
            self.ui_state["hero_page"] = None
        self.screen = screen
        index = [s[0] for s in SCREENS].index(screen)
        self.rail.selected_index = index
        if self.page.navigation_bar:
            self.page.navigation_bar.selected_index = index
        self.entering = True
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the current screen from the database, then run its animations."""
        builder = next(s[4] for s in SCREENS if s[0] == self.screen)
        self._after_render = []
        self.ui_state["swipe_close"] = None  # rows are rebuilt, so no row is swiped open
        self.content.content = builder(self)
        self.entering = False
        self.page.update()
        if self._after_render:
            self.page.run_task(self._run_after_render, list(self._after_render))

    def after_render(self, fn) -> None:
        """Run `fn()` just after the screen is drawn (used to start animations)."""
        self._after_render.append(fn)

    async def _run_after_render(self, fns) -> None:
        await asyncio.sleep(0.05)
        for fn in fns:
            result = fn()
            if asyncio.iscoroutine(result):
                await result
        self.page.update()

    def reveal(self, *cards: ft.Control) -> None:
        """Make cards slide up and fade in one after another (only when entering a screen)."""
        if not self.entering:
            return
        for c in cards:
            c.offset, c.opacity = ft.Offset(0, 0.08), 0.0
            c.animate_offset = ft.Animation(550, ft.AnimationCurve.EASE_OUT_CUBIC)
            c.animate_opacity = ft.Animation(450, ft.AnimationCurve.EASE_OUT)

        async def show():
            for c in cards:
                c.offset, c.opacity = ft.Offset(0, 0), 1.0
                self.page.update()
                await asyncio.sleep(0.07)

        self.after_render(show)

    def set_ui(self, key: str, value) -> None:
        self.ui_state[key] = value
        self.refresh()

    # ---------- actions (each one checks for level changes) ----------

    def toggle_task(self, task_id: int, done: bool) -> None:
        before = self.game.status()
        xp = self.game.complete_task(task_id) if done else -self.game.undo_task(task_id)
        if xp:
            self.page.run_task(self.hero.pop_xp, xp)
        self.after_xp_change(before)

    def add_daily(self, field: ft.TextField) -> None:
        if field.value and field.value.strip():
            self.game.add_daily(field.value)
            self.refresh()

    def archive(self, task_id: int) -> None:
        self.game.archive_task(task_id)
        self.refresh()

    def delete_task(self, task_id: int) -> None:
        before = self.game.status()
        taken = self.game.delete_task(task_id)
        if taken:
            self.toast(f"Deleted · -{taken} XP", t.LOSS_RED, ft.Icons.DELETE_ROUNDED)
        self.after_xp_change(before)

    def claim_quest(self, quest_id: int) -> None:
        before = self.game.status()
        skill = self.game.skills.for_quest(quest_id)  # set if this quest proves a skill
        xp = self.game.complete_quest(quest_id)
        self.toast(f"Quest complete!  +{xp} XP", t.GOLD, ft.Icons.EMOJI_EVENTS_ROUNDED)
        self.after_xp_change(before)
        if skill:
            self.check_skill_up(skill, before)

    def abandon_quest(self, quest_id: int) -> None:
        self.game.abandon_quest(quest_id)
        self.toast("Quest abandoned.", t.TEXT_DIM, ft.Icons.FLAG_ROUNDED)
        self.refresh()

    # ---------- reactions ----------

    def check_mastery(self) -> None:
        """Toast when a stat reaches a new mastery tier (e.g. STR: Dad Bod -> Slim)."""
        now = {m.stat: m for m in self.game.stats.masteries()}
        for stat, m in now.items():
            old = self._mastery.get(stat)
            if old is not None and m.tier > old:
                self.toast(
                    f"{STAT_NAMES[stat]} mastery: {m.title}!", t.GOLD, ft.Icons.WORKSPACE_PREMIUM_ROUNDED
                )
        self._mastery = {stat: m.tier for stat, m in now.items()}

    def check_skill_up(self, old, before: PlayerStatus) -> None:
        """Celebrate if a skill's title or star changed. `old` is the skill before the change."""
        new = self.game.skills.get(old.id)
        if new is None:
            return
        got_star = new.starred and not old.starred
        skills = self.game.skills.all()
        was = roles_for([old if k.id == old.id else k for k in skills])
        reached = [n for n, p in roles_for(skills).items() if p.reached and not was[n].reached]
        if reached:  # a job role on the skill tree lit up: bigger than a title
            lines = [*reached, f"{new.name}: {new.level.name}"]
            headline, color = "JOB READY!", t.GOLD
        elif new.level.tier > old.level.tier:
            lines = [f"{new.name}: {new.level.name}"]
            if got_star:
                lines.append("Proven by a finished project")
            headline, color = "SKILL UP!", t.SKILL_COLORS[new.level.title]
        elif got_star:
            headline, lines, color = "SKILL PROVEN!", [f"{new.name} earned its star"], t.GOLD
        else:
            return
        # A hero level-up burst may be playing already (about 4 s): let it finish first.
        wait = 4.2 if self.game.status().level.level != before.level.level else 0

        async def show():
            await asyncio.sleep(wait)
            await burst(self.page, headline, lines, color)

        self.page.run_task(show)

    def check_roles(self, was: dict) -> None:
        """Celebrate if a job on the skill tree was just reached. `was` is `skills.roles()` from before."""
        reached = [n for n, p in self.game.skills.roles().items() if p.reached and not was[n].reached]
        if reached:
            self.page.run_task(burst, self.page, "JOB READY!", reached, t.GOLD)

    def after_xp_change(self, before: PlayerStatus) -> None:
        self.check_mastery()
        after = self.game.status()
        self.hero.set_stage(after.stage)
        self.refresh()
        if after.level.level > before.level.level:
            self.page.run_task(self.hero.celebrate)
            if after.rank != before.rank:  # rank-up = evolution too, the big moment (v1.6)
                self._announce("RANK UP!", before, after, t.GOLD, up=True)
            else:
                self._announce("LEVEL UP!", before, after, t.ACCENT_2, up=True)
        elif after.level.level < before.level.level:
            self.page.run_task(self.hero.sulk)
            self._announce("LEVEL DOWN", before, after, t.LOSS_RED, up=False)
        elif after.total_xp > before.total_xp:
            self.page.run_task(self.hero.celebrate)

    def _announce(
        self, headline: str, before: PlayerStatus, after: PlayerStatus, color: str, up: bool
    ) -> None:
        lines = [f"You are now level {after.level.level}"]
        if after.rank != before.rank:
            lines.append(f"Rank  {before.rank}  →  {after.rank}")
        if after.stage != before.stage:
            verb = "evolved into" if after.stage > before.stage else "fell back to"
            lines.append(f"Your hero {verb} a {after.stage_name}!")
        self.page.run_task(burst, self.page, headline, lines, color, up)

    def toast(self, message: str, color: str = t.TEXT, icon=ft.Icons.BOLT_ROUNDED) -> None:
        self.page.show_dialog(
            ft.SnackBar(
                ft.Row(
                    [
                        ft.Icon(icon, color=color, size=20),
                        ft.Text(message, color=color, font_family="BodyBold", size=15),
                    ],
                    spacing=10,
                ),
                bgcolor="#1C1830",
                behavior=ft.SnackBarBehavior.FLOATING,
                shape=ft.RoundedRectangleBorder(radius=14),
                width=420,
                duration=ft.Duration(milliseconds=2200),
            )
        )

    # ---------- Apple Health sync ----------

    def sync_health(self, quiet: bool = False) -> None:
        """Import every health file waiting in the inbox folder (runs in the background)."""
        self.page.run_task(self._sync_files, pending_files(self.health_inbox), quiet)

    async def pick_health_file(self, _e=None) -> None:
        """Let the player choose an export.zip / .xml / .json by hand."""
        picker = ft.FilePicker()
        self.page.services.append(picker)
        files = await picker.pick_files(allowed_extensions=["zip", "xml", "json"], dialog_title="Health file")
        self.page.services.remove(picker)
        if files and files[0].path:
            await self._sync_files([Path(files[0].path)], quiet=False, move=False)

    async def _sync_files(self, files, quiet: bool, move: bool = True) -> None:
        if self._syncing:
            return
        if not files:
            if not quiet:
                self.toast("Nothing new in the sync folder.", t.TEXT_DIM, ft.Icons.CLOUD_DONE_ROUNDED)
            return
        self._syncing = True
        before = self.game.status()
        added = xp = 0
        try:
            last = self.game.fitness.last_import_day()
            for path in files:
                # Reading a big export.zip takes a few seconds: do it off the UI thread.
                batch = await asyncio.to_thread(read_any, path, last)
                report = self.game.fitness.import_health(batch)
                added += report.workouts_added
                xp += report.xp_change
                if move:
                    mark_imported(path)
        except (
            OSError,
            ValueError,
            KeyError,
            SyntaxError,
            zipfile.BadZipFile,
        ) as err:  # bad file: tell, don't crash
            self.toast(f"Sync failed: {err}", t.LOSS_RED, ft.Icons.ERROR_OUTLINE_ROUNDED)
            return
        finally:
            self._syncing = False
        self.ui_state["last_sync"] = datetime.now()
        sign = "+" if xp >= 0 else ""
        self.toast(f"Synced {added} new workout(s)  {sign}{xp} XP", t.XP_GREEN, ft.Icons.FAVORITE_ROUNDED)
        self.after_xp_change(before)

    # ---------- Apple Health on iPhone (HealthKit) ----------

    def start_healthkit(self) -> bool:
        """On iPhone, connect to Apple Health. Returns False anywhere else."""
        if not on_iphone(self.page):
            return False
        try:
            from flet_healthkit import HealthKit  # only installed in the iPhone build
        except ImportError:
            return False
        self.healthkit = HealthKit()
        self.page.on_app_lifecycle_state_change = self._on_lifecycle
        self.page.run_task(self.sync_iphone_health, True)
        return True

    def start_notifier(self) -> None:
        """On iPhone, set up local notifications (flet-notify) for the Focus timer."""
        if not on_iphone(self.page):
            return
        try:
            from flet_notify import Notifier  # only installed in the iPhone build
        except ImportError:
            return
        self.notifier = Notifier()

    def _on_lifecycle(self, e: ft.AppLifecycleStateChangeEvent) -> None:
        if e.state == ft.AppLifecycleState.RESUME:  # back from another app: grab new workouts
            self.page.run_task(self.sync_iphone_health, True)

    async def sync_iphone_health(self, quiet: bool = False) -> None:
        """Read new workouts, calories and weight straight from Apple Health."""
        if self._syncing or not self.healthkit:
            return
        self._syncing = True
        before = self.game.status()
        try:
            await self.healthkit.request_access()  # Apple shows the sheet only the first time
            since = self.game.fitness.last_import_day() or date.today() - timedelta(days=30)
            samples = await self.healthkit.read(datetime.combine(since, time.min), datetime.now())
            report = self.game.fitness.import_health(parse_samples(samples))
        except Exception as err:  # noqa: BLE001 - a HealthKit hiccup must never crash the app
            if not quiet:
                self.toast(f"Apple Health sync failed: {err}", t.LOSS_RED, ft.Icons.ERROR_OUTLINE_ROUNDED)
            return
        finally:
            self._syncing = False
        self.ui_state["last_sync"] = datetime.now()
        if report.workouts_added or report.xp_change or not quiet:
            sign = "+" if report.xp_change >= 0 else ""
            self.toast(
                f"Apple Health: {report.workouts_added} new workout(s)  {sign}{report.xp_change} XP",
                t.XP_GREEN,
                ft.Icons.FAVORITE_ROUNDED,
            )
        self.after_xp_change(before)

    async def health_watch(self) -> None:
        """Checks the sync folder every 5 minutes, so phone exports show up by themselves."""
        while True:
            if pending_files(self.health_inbox):
                self.sync_health(quiet=True)
            await asyncio.sleep(300)

    # ---------- background jobs ----------

    def run_penalties(self) -> None:
        """Judge finished days and tell the player if XP was lost."""
        before = self.game.status()
        report = self.game.process_past_days()
        if report.xp_lost:
            self.toast(
                f"While you were away: -{report.xp_lost} XP"
                + (" (missed dailies and workouts)" if report.workouts_lost else " from missed dailies"),
                t.LOSS_RED,
                ft.Icons.HEART_BROKEN_ROUNDED,
            )
            self.after_xp_change(before)

    async def midnight_watch(self) -> None:
        """Checks once a minute whether the day has rolled over."""
        day = date.today()
        while True:
            await asyncio.sleep(60)
            if date.today() != day:
                day = date.today()
                self.run_penalties()


PHONE_WIDTH = 760  # narrower than this = phone layout


def on_iphone(page: ft.Page) -> bool:
    """True inside the real iPhone app (not a phone browser)."""
    return page.platform == ft.PagePlatform.IOS and not page.web


def is_phone(page: ft.Page) -> bool:
    if on_iphone(page) or (page.platform == ft.PagePlatform.ANDROID and not page.web):
        return True
    return bool(page.width) and page.width < PHONE_WIDTH


def save_file(page: ft.Page) -> Path | None:
    """Where the save file lives. On iPhone: the app's private storage. Elsewhere: the default."""
    if on_iphone(page):
        folder = os.environ.get("FLET_APP_STORAGE_DATA") or str(Path.home() / "Documents")
        return Path(folder) / "life_up.db"
    return None  # ~/.life_up/life_up.db (or LIFE_UP_DB)


def ask_name(page: ft.Page, on_done) -> None:
    """First launch: name your hero."""
    field = t.text_field("Hero name", autofocus=True)

    def submit(_e):
        page.pop_dialog()
        on_done(field.value or "Hero")

    field.on_submit = submit
    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            bgcolor="#16132A",
            title=t.gradient_text("WELCOME, HUNTER", 30),
            content=ft.Column(
                [ft.Text("Every real-life win earns XP. What's your hero called?", color=t.TEXT), field],
                tight=True,
                spacing=14,
            ),
            actions=[ft.FilledButton("Start", on_click=submit)],
        )
    )


def main(page: ft.Page) -> None:
    page.title = "Life Up"
    page.fonts = t.FONTS
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = t.theme()
    page.dark_theme = t.theme()
    page.bgcolor = t.BG
    page.padding = 0
    page.window.width, page.window.height = 1240, 840
    page.window.min_width, page.window.min_height = 1000, 700

    game = Game(make_engine(save_file(page)))
    game.skills.ensure_plan()  # the study plan's skills, once per save (v2.0)
    game.lifting.ensure_plan()  # Push/Pull A/B routines, once per save (v1.7)
    app = LifeUpApp(page, game)

    def start(name: str | None = None) -> None:
        if name:
            game.create_character(name)
        app.mount()
        page.on_resize = app.on_resize
        app.run_penalties()
        app.game.stats.sync()
        app.check_mastery()  # remember today's tiers, so only new ones get a toast
        page.run_task(app.hero.idle_loop)
        page.run_task(app.midnight_watch)
        app.start_notifier()
        if not app.start_healthkit():  # iPhone reads Health directly; the Mac watches the sync folder
            page.run_task(app.health_watch)

    if game.player_name() is None:
        ask_name(page, start)
    else:
        start()
