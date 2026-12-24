"""How our own pets behave, and what they say. The user can change all of it."""
from petapp.engine.nature import Nature

LONGEST, MOST = 60, 20          # letters in one line, lines for one pet
ANYONE = ("Nice window.", "What are we making?", "I like it here.")

# number: (energy, curiosity, chattiness, clinginess, mischief), lines
OURS = {
    1: ((65, 55, 30, 75, 40), ("Is it walk time?", "I guarded the taskbar.", "You came back.")),
    2: ((45, 60, 20, 70, 35), ("This window is warm.", "I saw the pointer move.", "Your lap is a desktop.")),
    3: ((60, 70, 30, 55, 60), ("I only singed one corner.", "Is that gold? The yellow one.", "My wings are mostly for show.")),
    4: ((30, 30, 15, 50, 30), ("Blob.", "I have no knees.", "I slid here.")),
    5: ((75, 80, 10, 35, 60), ("You didn't see me.", "I practised the quiet walk.", "Up is also a direction.")),
    6: ((55, 70, 25, 50, 30), ("All systems fine.", "Gravity is strong today.", "Small step, big window.")),
    7: ((60, 65, 40, 60, 50), ("I have a gadget for that.", "It worked in the workshop.", "Which spine did I put it in?")),
    8: ((55, 45, 20, 45, 30), ("I'm charging.", "Breathe in for four.", "The sky feels busy.")),
    9: ((75, 75, 40, 55, 75), ("I pressed something.", "Guess what I am today.", "The lantern did it.")),
    10: ((40, 60, 20, 45, 40), ("I climbed the tall one.", "Do you have bamboo?", "Two naps, then plans.")),
    11: ((45, 35, 25, 65, 25), ("Nice and cool up here.", "I waddled the long way.", "Is there a fish folder?")),
    12: ((50, 40, 20, 40, 35), ("Ribbit, as they say.", "I'm waiting for a fly.", "Good rain today, somewhere.")),
    13: ((60, 65, 35, 55, 90), ("I didn't eat it.", "These crumbs were here already.", "Is that your biscuit?")),
    14: ((55, 60, 25, 50, 15), ("That bolt was loose.", "I tightened the corner.", "Never trust a wobbly window.")),
    15: ((85, 45, 40, 40, 65), ("Did you hear that?", "That was me.", "Small storm, nothing serious.")),
    16: ((50, 65, 15, 60, 20), ("Your screen is lovely and bright.", "I came for the glow.", "Dusty in here. I like dust.")),
    17: ((15, 25, 10, 35, 10), ("I've been here a while.", "Moss takes its time.", "No hurry.")),
    18: ((50, 60, 35, 55, 50), ("I wished for a quiet afternoon.", "That wasn't a spell. Probably.", "Stars are out, behind the clouds.")),
    19: ((65, 55, 30, 70, 20), ("The realm is safe.", "I checked every corner.", "My shield squeaks.")),
    20: ((25, 20, 15, 60, 85), ("I'm an ordinary box.", "Put your hand here.", "Nothing inside. Look closer.")),
    21: ((50, 55, 30, 65, 15), ("Beep.", "I counted the icons twice.", "Battery fine, mood fine.")),
    22: ((65, 80, 35, 40, 70), ("I can see the edge of the map.", "This window will do as a ship.", "Wind from the left monitor.")),
    23: ((35, 55, 10, 15, 15), ("Oh. Hello.", "Is it all right if I stand here?", "Your planet is loud.")),
    24: ((40, 50, 20, 50, 55), ("Boo, quietly.", "I went through the wall once.", "One more round?")),
    25: ((90, 85, 40, 35, 90), ("I jumped the whole screen once.", "Hold my staff.", "The peaches were unguarded.")),
    26: ((35, 60, 30, 25, 85), ("We're all a little odd here.", "I left. Then I didn't.", "That way, or the other way.")),
    27: ((30, 45, 25, 30, 40), ("Is the sun gone yet?", "Lovely curtains.", "I never drink coffee.")),
    28: ((45, 90, 35, 45, 25), ("You had toast this morning.", "The clue is in the corner.", "Someone moved this window.")),
    29: ((35, 50, 10, 65, 30), ("Leaf?", "I was drawn by hand.", "I bowed. Did you see?")),
    30: ((55, 50, 25, 55, 35), ("Sideways is faster.", "Snip.", "I checked it at compile time.")),
}


def nature(number: int) -> Nature:
    return Nature(*OURS[number][0]) if number in OURS else Nature()


def lines(number: int) -> tuple[str, ...]:
    return OURS[number][1] if number in OURS else ANYONE


def tidy_lines(saved: object, number: int) -> tuple[str, ...]:
    """The user's own lines, or the originals if they never changed them."""
    if not isinstance(saved, list):
        return lines(number)
    clean = (" ".join("".join(c if c.isprintable() else " " for c in x).split())[:LONGEST] for x in saved if isinstance(x, str))
    return tuple(x for x in clean if x)[:MOST]
