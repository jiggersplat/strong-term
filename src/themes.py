"""Computer theme definitions and Strong Bad email quotes for StrongTerm."""

COMPUTERS = {
    "compy386": {
        "model_style": "compy386",
        "name": "Compy 386",
        "badge_sub": "386 DX / TURBO",
        "bezel_outer": (0.85, 0.82, 0.73),
        "bezel_inner": (0.72, 0.69, 0.60),
        "bezel_border": (0.35, 0.33, 0.28),
        "screen_bg": "#050a05",
        "screen_fg": "#33ff33",
        "cursor_color": "#66ff66",
        "glow_rgb": (0.2, 1.0, 0.2),
        "led_color": (0.1, 0.95, 0.2),
        "palette": [
            "#050a05", "#cc3333", "#33ff33", "#cccc33",
            "#3399cc", "#cc33cc", "#33cccc", "#aaffaa",
            "#1a331a", "#ff5555", "#66ff66", "#ffff55",
            "#55bbff", "#ff55ff", "#55ffff", "#ffffff",
        ],
        "intro": [
            "\r\n\033[1;32m========================================================\033[0m\r\n",
            "\033[1;32m  COMPY 386(tm) -- STRONG BAD EMAIL TERMINAL v3.86\033[0m\r\n",
            "\033[0;32m  C:\\> run_sbemail.exe --gloves=boxing\033[0m\r\n",
            "\033[0;32m  \"Dear Strong Bad, how do you type with boxing gloves on?\"\033[0m\r\n",
            "\033[1;32m  Tip: Type 'sbemail' or 'trogdor' | F2: Switch Computer\033[0m\r\n",
            "\033[1;32m========================================================\033[0m\r\n\r\n",
        ],
    },
    "tandy400": {
        "model_style": "tandy400",
        "name": "Tandy 400",
        "badge_sub": "400 PERSONAL COMPUTER",
        "bezel_outer": (0.78, 0.74, 0.64),
        "bezel_inner": (0.17, 0.15, 0.13),
        "bezel_border": (0.18, 0.16, 0.13),
        "screen_bg": "#0c0802",
        "screen_fg": "#ffb000",
        "cursor_color": "#ffcc33",
        "glow_rgb": (1.0, 0.68, 0.0),
        "led_color": (1.0, 0.35, 0.1),
        "palette": [
            "#0c0802", "#dd4422", "#ffb000", "#ffd044",
            "#cc8800", "#dd6633", "#ffaa22", "#ffdd99",
            "#332205", "#ff6644", "#ffc433", "#ffee66",
            "#ee9922", "#ff8855", "#ffcc55", "#fff4dd",
        ],
        "intro": [
            "\r\n\033[1;33m********************************************************\033[0m\r\n",
            "\033[1;33m  TANDY 400 (R) -- RADISH OS 1986 (64K RAM OK)\033[0m\r\n",
            "\033[0;33m  > 10 PRINT \"STRONG BAD EMAIL\"\033[0m\r\n",
            "\033[0;33m  > 20 GOTO 10\033[0m\r\n",
            "\033[1;33m  Tip: Type 'sbemail' or 'trogdor' | F2: Switch Computer\033[0m\r\n",
            "\033[1;33m********************************************************\033[0m\r\n\r\n",
        ],
    },
    "lappy486": {
        "model_style": "lappy486",
        "name": "Lappy 486",
        "badge_sub": "PORTABLE WORKSTATION // 28 LBS",
        "bezel_outer": (0.28, 0.30, 0.35),
        "bezel_inner": (0.20, 0.22, 0.26),
        "bezel_border": (0.12, 0.13, 0.16),
        "screen_bg": "#040c18",
        "screen_fg": "#66e0ff",
        "cursor_color": "#ffffff",
        "glow_rgb": (0.4, 0.88, 1.0),
        "led_color": (0.2, 0.85, 1.0),
        "palette": [
            "#040c18", "#ff5577", "#55ff99", "#ffee66",
            "#44aaff", "#cc77ff", "#66e0ff", "#d8f4ff",
            "#122844", "#ff7799", "#88ffbb", "#ffff88",
            "#77ccff", "#dd99ff", "#99eeff", "#ffffff",
        ],
        "intro": [
            "\r\n\033[1;36m+------------------------------------------------------+\033[0m\r\n",
            "\033[1;36m|  LAPPY 486(tm) -- HALF-TON PORTABLE EMAIL MACHINE    |\033[0m\r\n",
            "\033[0;36m|  BATTERY LIFE: 12 MINUTES (ALREADY AT 4%)            |\033[0m\r\n",
            "\033[1;36m|  Tip: Type 'sbemail' or 'trogdor' | F2: Switch Model |\033[0m\r\n",
            "\033[1;36m+------------------------------------------------------+\033[0m\r\n\r\n",
        ],
    },
}

COMPUTER_ORDER = ["compy386", "tandy400", "lappy486"]

SBEMAIL_QUOTES = [
    (
        "sbemail #58: dragon",
        "Dear Strong Bad,\nCan you draw a dragon? I want to see your skills.\nYour friend, Trogdor-fan\n\n"
        "STRONG BAD: Oh, I'll draw you a dragon alright. First, draw an 'S'. Then a more different 'S'...\n"
        "CONSUMMATE V's! CONSUMMATE! And then... TROGDOR THE BURNINATOR!",
    ),
    (
        "sbemail #45: techno",
        "Dear Strong Bad,\nDo you like techno music? If so, can you make a rave song?\n-- Caleb\n\n"
        "STRONG BAD: The system... is down. The system... is down.\n"
        "DOO-DOO-DOO-DOO-DOO! The Cheat, is that lightswitch installed so you can turn the lights on and off,\n"
        "or is it for throwing lightswitch raves?!",
    ),
    (
        "sbemail #92: japanese cartoon",
        "Dear Strong Bad,\nWhat would you look like if you were a Japanese cartoon?\n-- Stinkoman 20X6\n\n"
        "STRONG BAD: Gotta have blue hair! YOU GOTTA HAVE BLUE HAIR!\n"
        "ARE YOU ASKING FOR A CHALLENGE?!",
    ),
    (
        "sbemail #36: guitar",
        "Dear Strong Bad,\nCan you play the guitar with your boxing gloves on?\n-- Matt\n\n"
        "STRONG BAD: Scroll buttons, scroll buttons, one two, one two, and if you come to me I'll teach you how to scroll:\n"
        "MEEDLY MEEDLY MEEDLY MEEEEEEE!",
    ),
    (
        "sbemail #89: ghosts",
        "Dear Strong Bad,\nDo you believe in ghosts?\n-- Marshie\n\n"
        "STRONG BAD: DELETED! Wait no, UNDELETED! Look at my sweet Compy 386.\n"
        "If any ghost tries to haunt my prompt, I'll hit 'em with a `kill -9`!",
    ),
]
