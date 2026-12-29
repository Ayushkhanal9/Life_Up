"""Starter form notes for exercises (v2.6), shown until you write your own.

Plain data and one lookup, no database. Like STARTER_WEIGHTS, the first words found
in the exercise's name win, so specific moves come before general ones
("leg curl" before "curl"). One cue per line.
"""

STARTER_NOTES: tuple[tuple[str, str], ...] = (
    # Ayush's own cues
    (
        "db shoulder press",
        (
            "Bench not straight up, about 70°\n"
            "Butt right in the crease of the bench\n"
            "Lower the weights to eye level\n"
            "Press all the way up and bring them together"
        ),
    ),
    (
        "cable lateral raise",
        "Set the cable level below 8, 90° is better for the stretch\nFull range: come down past your hips",
    ),
    (
        "chest-supported",
        "Keep it simple and controlled, no big movements\nDon't rest a sore knee on the bench",
    ),
    ("cable chest fly", "Slight bend in the elbows, keep it there\nHug a big tree, squeeze in the middle"),
    # push
    ("incline db press", "Bench at about 30°\nLower to the upper chest\nPress up and slightly together"),
    (
        "bench press",
        "Shoulder blades back and down\nBar to mid chest, elbows about 45°\nFeet flat on the floor",
    ),
    (
        "chest press",
        "Bars line up with the middle of your chest\nPush through your palms and feel it in your pecs",
    ),
    ("arnold", "Start with palms facing you\nTurn them out as you press\nDon't arch your lower back"),
    ("shoulder press", "Ribs down, don't arch your lower back\nLower to about eye level"),
    ("lateral raise", "Slight bend in the elbows\nLift to shoulder height, no swinging\nLower slowly"),
    ("overhead cable triceps", "Elbows point forward and stay still\nFeel the stretch behind your head"),
    ("pushdown", "Elbows pinned to your sides\nStraighten all the way, come up slowly"),
    ("skull crusher", "Upper arms stay still\nLower next to your ears, slowly"),
    (
        "push-up",
        "Body in one straight line\nHands just wider than your shoulders\nToo hard? Hands on a bench",
    ),
    # pull
    ("straight-arm", "Arms almost straight\nPull with your lats, down to your thighs"),
    (
        "pulldown",
        "Chest up, lean back only a little\nPull elbows down to your ribs\nLet it stretch at the top",
    ),
    ("trx row", "Body in one straight line\nMore upright is easier\nPull your chest to the handles"),
    ("reverse cable fly", "Light weight\nArms wide, squeeze your shoulder blades"),
    ("face pull", "Rope to eye level\nPull it apart, elbows high\nLight and slow"),
    (
        "standing cable row",
        "Handle at belly height, both feet planted, knees soft\nStand tall and pull your elbows to your ribs\nNo twisting or leaning back",
    ),
    ("row", "Pull your elbow to your hip\nDon't twist or swing\nLet it stretch at the front"),
    # arms
    ("leg curl", "Knee lines up with the machine's pivot\nLower slowly\nStop if the knee hurts"),
    ("hammer curl", "Palms face each other\nElbows stay at your sides, no swinging"),
    ("curl", "Elbows stay still, no swinging\nAll the way down, lower slowly"),
    ("tricep", "Upper arms stay still\nStraighten all the way, come back slowly"),
    # core and cardio
    ("dead bug", "Lower back stays flat on the floor\nMove slowly, breathe out as you reach"),
    ("pallof", "Stand side-on to the cable\nPress straight out and don't let it turn you"),
    ("cable crunch", "Hips stay still\nCurl your ribs toward your hips"),
    ("plank", "Squeeze your glutes\nHips level with your shoulders\nKeep breathing"),
    ("interval", "Go hard for the timed part\nSpin easy in between until your breath settles"),
    ("bike", "Knee slightly bent at the bottom of the pedal\nEasy pace: you can still talk"),
    ("cardio", "Easy pace: you can still talk"),
    ("opener", "Sit tall, hands behind your head\nOpen your chest up and back, slowly"),
    ("stretch", "Ease in until you feel a gentle pull\nBreathe slowly, don't bounce"),
)


def starter_note(exercise: str) -> str:
    """The form note an exercise comes with, or "" if there isn't one."""
    name = exercise.lower()
    return next((note for words, note in STARTER_NOTES if words in name), "")
