"""Focus garden (v1.9): every 4 finished Focus sessions grow one sunflower.

The plant in the pot shows how far you are into the current set of 4:

    finished in set   0      1        2       3     4 (set done)
    stage             seed   sprout   plant   bud   bloom

A full bloom stays on screen until you start the next session, then a new
seed goes in the pot. Only *finished* sessions count (giving up grows nothing).
The set of 4 is the same one the Pomodoro long break uses, and it carries over
between days, so a half-grown plant waits for you.
"""

from dataclasses import dataclass

SET_SIZE = 4
STAGE_NAMES = ["Seed", "Sprout", "Little plant", "Bud", "Full bloom"]


@dataclass(frozen=True)
class Garden:
    stage: int  # 0..4, which picture to show
    grown: int  # sunflowers fully grown so far
    session: int  # the next session's number in its set, 1..4

    @property
    def name(self) -> str:
        return STAGE_NAMES[self.stage]


def garden(finished: int, focusing: bool = False) -> Garden:
    """Work out the plant from the number of finished Focus sessions.

    `focusing` is True while a session is running: a bloom from the last set has
    been "picked" by then, so the pot shows a fresh seed.
    """
    finished = max(0, finished)
    in_set = finished % SET_SIZE
    bloom = finished > 0 and in_set == 0 and not focusing
    return Garden(stage=SET_SIZE if bloom else in_set, grown=finished // SET_SIZE, session=in_set + 1)
