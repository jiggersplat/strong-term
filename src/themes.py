"""Computer theme definitions and Strong Bad email quotes for StrongTerm."""

COMPUTERS = {
    "compy386": {
        "model_style": "compy386",
        "name": "Compy 386",
        "badge_sub": "386 DX",
        "cursor_shape": "underline",
        "bezel_outer": (0.73, 0.70, 0.61),
        "bezel_inner": (0.78, 0.77, 0.78),
        "bezel_border": (0.08, 0.08, 0.06),
        "screen_bg": "#000000",
        "screen_fg": "#ffffff",
        "cursor_color": "#ffffff",
        "glow_rgb": (0.85, 0.90, 1.0),
        "led_color": (0.2, 0.95, 0.2),
        "palette": [
            "#000000", "#cc3333", "#33ff33", "#cccc33",
            "#3399cc", "#cc33cc", "#33cccc", "#cccccc",
            "#555555", "#ff5555", "#66ff66", "#ffff55",
            "#55bbff", "#ff55ff", "#55ffff", "#ffffff",
        ],
        "intro": [],
    },
    "tandy400": {
        "model_style": "tandy400",
        "name": "Tandy 400",
        "badge_sub": "64K RAM",
        "cursor_shape": "block",
        "bezel_outer": (0.82, 0.83, 0.75),
        "bezel_inner": (0.20, 0.20, 0.19),
        "bezel_border": (0.16, 0.17, 0.14),
        "screen_bg": "#000000",
        "screen_fg": "#00ff00",
        "cursor_color": "#00ff00",
        "glow_rgb": (0.0, 1.0, 0.0),
        "led_color": (0.0, 1.0, 0.0),
        "palette": [
            "#000000", "#008800", "#00ff00", "#66ff66",
            "#004400", "#00aa00", "#33cc33", "#aaffaa",
            "#002200", "#00bb00", "#44ff44", "#88ff88",
            "#116611", "#22dd22", "#55ff55", "#ffffff",
        ],
        "intro": [],
    },
    "lappy486": {
        "model_style": "lappy486",
        "name": "Lappy 486",
        "badge_sub": "42 LB / 1/2 OF 10 MIN BATTERY",
        "cursor_shape": "underline",
        "bezel_outer": (0.73, 0.74, 0.62),
        "bezel_inner": (0.68, 0.69, 0.56),
        "bezel_border": (0.35, 0.36, 0.28),
        "outer_trim": (0.05, 0.28, 0.45),
        "screen_bg": "#000000",
        "screen_fg": "#ffffff",
        "cursor_color": "#ffffff",
        "glow_rgb": (0.2, 0.85, 1.0),
        "led_color": (0.1, 0.95, 0.2),
        "palette": [
            "#000000", "#cc3333", "#33ff33", "#cccc33",
            "#3399cc", "#cc33cc", "#33cccc", "#cccccc",
            "#555555", "#ff5555", "#66ff66", "#ffff55",
            "#55bbff", "#ff55ff", "#55ffff", "#ffffff",
        ],
        "intro": [],
    },
}

COMPUTER_ORDER = ["compy386", "tandy400", "lappy486"]

SBEMAIL_QUOTES = [
    (
        "dragon",
        "Dear Strong Bad,\nCan you draw a dragon? I want to see your skills.\nYour friend, Trogdor-fan\n\n"
        "STRONG BAD: Oh, I'll draw you a dragon alright. First, draw an 'S'. Then a more different 'S'...\n"
        "CONSUMMATE V's! CONSUMMATE! And then... TROGDOR THE BURNINATOR!",
    ),
    (
        "techno",
        "Dear Strong Bad,\nDo you like techno music? If so, can you make a rave song?\n-- Caleb\n\n"
        "STRONG BAD: The system... is down. The system... is down.\n"
        "DOO-DOO-DOO-DOO-DOO! The Cheat, is that lightswitch installed so you can turn the lights on and off,\n"
        "or is it for throwing lightswitch raves?!",
    ),
    (
        "invisibility",
        "Dear Strong Bad,\nIf you could turn invisible what would you do?\nTotally,\nLukas.\n\n"
        "STRONG BAD: Hold on there, Lukas. Let me take a moment to marvel at the majesty of the Compy 386!",
    ),
    (
        "guitar",
        "Dear Strong Bad,\nCan you play the guitar with your boxing gloves on?\n-- Matt\n\n"
        "STRONG BAD: Scroll buttons, scroll buttons, one two, one two, and if you come to me I'll teach you how to scroll:\n"
        "MEEDLY MEEDLY MEEDLY MEEEEEEE!",
    ),
    (
        "spring cleaning",
        "Dear Strong Bad,\nHow do you type with boxing gloves on your hands?\nYour crouch,\nAndy\n\n"
        "STRONG BAD: DELETED!! Don't you people ever learn?!",
    ),
    (
        "spirit animal",
        "Hey Strong Bad,\nWait a minute! Is that a Lappy 486?\nWhat would you look like if you were an animal?\nCrapfully yours,\nB.ob\n\n"
        "STRONG BAD: Well B.ob, 42 pounds of unbridled portable computing power! Half of ten minutes battery life!",
    ),
    (
        "50 emails",
        "Dear Strong Bad,\nCongratulations on 50 emails!\n-- Mark\n\n"
        "HOMESTAR RUNNER: Let's see here... B-A-L-E-E-T-E-D! Baleeted! That's not a word!\n"
        "Delteated! Del Taco?! Delorted!",
    ),
    (
        "virus",
        "Dear Strong Bad,\nDid you get a virus on your computer?\n-- Edgar\n\n"
        "STRONG BAD: Look, my Compy 386 is built like a tank!\n"
        "Wait, what is this pop-up? 'Your computer has been virus. Would you like to play again?'\n"
        "VIRUS = VERY YES?! That's not a good prize!\n"
        "*** FLAGRANT SYSTEM ERROR *** Computer over. Virus = Very Yes.",
    ),
    (
        "gimmicks",
        "Dear Strong Bad,\nWhat kind of gimmicks do you have?\n-- John\n\n"
        "STRONG BAD: Gimmicks?! I don't need no stinkin' gimmicks!\n"
        "Wait, what is that smoke? What is that noise?!\n"
        "YOUR HEAD A SPLODE!",
    ),
    (
        "some kinda robot",
        "Dear Strong Bad,\nAre you some kind of robot? And if so, what kind of powers do you have?\n-- Abdi LaRue\n\n"
        "STRONG BAD: Look, Abdi, does this look like a robot to you?!\n"
        "These boxing gloves are my hands, and I am 100% pure awesome!",
    ),
    (
        "new paper",
        "Dear Strong Bad,\nWhy did you replace The Paper with New Paper?\n-- Silent J\n\n"
        "STRONG BAD: Look at that inkjet majesty! It's got a little '@' sign on it, and a wax seal,\n"
        "and it doesn't scream Preeeeow at me every time I finish an email!",
    ),
]
