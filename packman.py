
#!/usr/bin/env python3

import os
import sys
import time
import random
import select
import termios
import tty
from collections import deque

# =====================================================
#             ISH PAC-MAN: NEON ARCADE
# =====================================================

RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
BLUE = "\033[94m"
YELLOW = "\033[93m"
RED = "\033[91m"
PINK = "\033[95m"
GREEN = "\033[92m"
WHITE = "\033[97m"
GOLD = "\033[38;5;220m"

# Each maze position is exactly one logical tile.
MAP = [
"###################",
"#........#........#",
"#.###.##.#.##.###.#",
"#o###.##.#.##.###o#",
"#.................#",
"#.###.#.#####.#.###",
"#.....#...#...#...#",
"#####.###.#.###.###",
"#.....#.......#...#",
"#.###.#.#####.#.###",
"#.................#",
"#.###.#.#####.#.###",
"#...#.#.......#...#",
"###.#.###.#.###.###",
"#.................#",
"#.###.##.#.##.###.#",
"#o..#.........#..o#",
"#.###.#.###.#.###.#",
"###################"
]

HEIGHT = len(MAP)
WIDTH = len(MAP[0])

assert all(len(row) == WIDTH for row in MAP)

maze = [list(row) for row in MAP]

# =====================================================
#                  GAME SETTINGS
# =====================================================

PLAYER_SPAWN = [1, 1]

GHOST_SPAWNS = [
    [8, 10],
    [9, 10],
    [10, 10],
    [11, 10]
]

GHOST_COLORS = [
    RED, PINK, CYAN, WHITE
]

GHOST_EMOJI = "👻"
PLAYER_EMOJI = "🌕"

score = 0
lives = 3
level = 1
power_until = 0
invincible_until = 0

player = PLAYER_SPAWN[:]
ghosts = []

last_ghost_move = 0
ghost_interval = 0.42

# =====================================================
#                  HIGH SCORE
# =====================================================

HIGH_SCORE_FILE = os.path.expanduser(
    "~/.ish_pacman_highscore"
)

def load_high_score():
    try:
        with open(HIGH_SCORE_FILE, "r") as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


high_score = load_high_score()


def save_high_score():
    try:
        with open(HIGH_SCORE_FILE, "w") as f:
            f.write(str(high_score))
    except OSError:
        pass


# =====================================================
#                  TERMINAL DISPLAY
# =====================================================

def terminal_start():
    sys.stdout.write("\033[?1049h")
    sys.stdout.write("\033[?25l")
    sys.stdout.write("\033[2J")
    sys.stdout.flush()


def terminal_end():
    sys.stdout.write(RESET)
    sys.stdout.write("\033[?25h")
    sys.stdout.write("\033[?1049l")
    sys.stdout.flush()


def wall(x, y):
    # Alternating electric-blue wall shades
    if (x + y) % 3 == 0:
        color = "\033[38;5;33m"
    elif (x + y) % 3 == 1:
        color = "\033[38;5;39m"
    else:
        color = "\033[38;5;45m"

    return color + BOLD + "██" + RESET


# =====================================================
#                    MAZE LOGIC
# =====================================================

def valid(x, y):
    return (
        0 <= x < WIDTH
        and 0 <= y < HEIGHT
        and maze[y][x] != "#"
    )


def remaining_pellets():
    return sum(
        cell in (".", "o")
        for row in maze
        for cell in row
    )


def reset_positions():
    global player, ghosts

    player = PLAYER_SPAWN[:]
    ghosts = []

    for i, pos in enumerate(GHOST_SPAWNS):
        ghosts.append({
            "pos": pos[:],
            "home": pos[:],
            "color": GHOST_COLORS[i],
            "name": ["Blinky", "Pinky", "Inky", "Clyde"][i]
        })


def reset_level():
    global maze, power_until, invincible_until

    maze = [list(row) for row in MAP]
    power_until = 0
    invincible_until = 0

    reset_positions()


# =====================================================
#                   GHOST AI
# =====================================================

def find_path(start, target):
    queue = deque([(tuple(start), [])])
    visited = {tuple(start)}

    while queue:
        current, path = queue.popleft()

        if current == tuple(target):
            return path

        directions = [
            (0, -1),
            (0, 1),
            (-1, 0),
            (1, 0)
        ]

        for dx, dy in directions:
            nx = current[0] + dx
            ny = current[1] + dy
            point = (nx, ny)

            if valid(nx, ny) and point not in visited:
                visited.add(point)
                queue.append((
                    point,
                    path + [[nx, ny]]
                ))

    return []


def move_ghosts():
    global score, lives, invincible_until

    frightened = time.monotonic() < power_until

    for ghost in ghosts:

        current = ghost["pos"]

        options = []

        for dx, dy in [
            (0, -1), (0, 1), (-1, 0), (1, 0)
        ]:
            nx = current[0] + dx
            ny = current[1] + dy

            if valid(nx, ny):
                options.append([nx, ny])

        if not options:
            continue

        if frightened:
            # Ghosts run away while powered up
            ghost["pos"] = max(
                options,
                key=lambda p:
                    abs(p[0] - player[0]) +
                    abs(p[1] - player[1])
            )
        else:
            # Shortest-path pursuit
            best = None
            best_distance = float("inf")

            for option in options:
                path = find_path(option, player)

                if path and len(path) < best_distance:
                    best_distance = len(path)
                    best = option

            if best:
                ghost["pos"] = best
            else:
                ghost["pos"] = random.choice(options)

        if ghost["pos"] == player:

            if frightened:
                score += 200
                ghost["pos"] = ghost["home"][:]

            elif time.monotonic() >= invincible_until:
                lives -= 1
                reset_positions()
                invincible_until = time.monotonic() + 1.5
                return


# =====================================================
#                     INPUT
# =====================================================

def read_key():
    ready, _, _ = select.select(
        [sys.stdin], [], [], 0
    )

    if not ready:
        return ""

    key = sys.stdin.read(1)

    if key == "\x1b":
        if select.select([sys.stdin], [], [], 0.02)[0]:
            sys.stdin.read(1)

            if select.select([sys.stdin], [], [], 0.02)[0]:
                arrow = sys.stdin.read(1)

                return {
                    "A": "w",
                    "B": "s",
                    "C": "d",
                    "D": "a"
                }.get(arrow, "")

        return ""

    return key.lower()


# =====================================================
#                 ARCADE GRAPHICS
# =====================================================

def draw():
    global high_score

    high_score = max(high_score, score)

    frame = []

    frame.append(
        CYAN + BOLD +
        "╔══════════════════════════════════╗" +
        RESET
    )

    frame.append(
        CYAN + BOLD +
        "║       🌕 ISH PAC-MAN ARCADE       ║" +
        RESET
    )

    frame.append(
        CYAN + BOLD +
        "╚══════════════════════════════════╝" +
        RESET
    )

    frame.append(
        GOLD + f" SCORE: {score:<7}" + RESET +
        RED + f" LIVES: {lives} " + RESET +
        WHITE + f" LEVEL: {level}" + RESET
    )

    frame.append(
        GREEN + f" BEST: {high_score}" + RESET
    )

    frame.append("")

    frightened = time.monotonic() < power_until

    for y in range(HEIGHT):

        line = ""

        for x in range(WIDTH):

            if player == [x, y]:
                line += YELLOW + BOLD + PLAYER_EMOJI + RESET

            elif any(
                g["pos"] == [x, y] for g in ghosts
            ):
                ghost = next(
                    g for g in ghosts
                    if g["pos"] == [x, y]
                )

                if frightened:
                    line += BLUE + GHOST_EMOJI + RESET
                else:
                    line += ghost["color"] + GHOST_EMOJI + RESET

            elif maze[y][x] == "#":
                line += wall(x, y)

            elif maze[y][x] == ".":
                line += WHITE + "· " + RESET

            elif maze[y][x] == "o":
                line += PINK + "💎" + RESET

            else:
                line += "  "

        frame.append(line)

    frame.append("")
    frame.append(
        CYAN + " WASD / ARROWS: MOVE" + RESET
    )

    frame.append(
        RED + " Q: QUIT" + RESET
    )

    if frightened:
        frame.append(
            BLUE + BOLD + " POWER MODE ACTIVE!" + RESET
        )

    # No full-screen clearing every frame.
    # Reposition cursor and redraw in place.
    sys.stdout.write("\033[H")
    sys.stdout.write("\n".join(frame))
    sys.stdout.write("\033[J")
    sys.stdout.flush()


# =====================================================
#                   START SCREEN
# =====================================================

def start_screen():
    os.system("clear")

    print(CYAN + BOLD)
    print("  ╔════════════════════════════╗")
    print("  ║      🌕 ISH PAC-MAN       ║")
    print("  ║       NEON ARCADE          ║")
    print("  ╚════════════════════════════╝")
    print(RESET)

    print(YELLOW + "         READY PLAYER ONE" + RESET)
    print()
    print("         🌕  PAC-MAN")
    print("         👻  GHOSTS")
    print("         💎  POWER PELLETS")
    print()
    print("         WASD / ARROWS")
    print("         Q TO QUIT")
    print()
    print(GREEN + "      PRESS ENTER TO PLAY" + RESET)

    while True:
        key = input()

        if key == "":
            break

        if key.lower() == "q":
            return False

    return True


# =====================================================
#                     MAIN GAME
# =====================================================

def main():
    global score, lives, level, power_until
    global last_ghost_move, ghost_interval

    if not start_screen():
        return

    old_settings = termios.tcgetattr(sys.stdin)

    terminal_start()

    try:
        tty.setcbreak(sys.stdin.fileno())

        reset_positions()
        draw()

        while lives > 0:

            key = read_key()

            if key == "q":
                break

            directions = {
                "w": (0, -1),
                "s": (0, 1),
                "a": (-1, 0),
                "d": (1, 0)
            }

            if key in directions:
                dx, dy = directions[key]

                nx = player[0] + dx
                ny = player[1] + dy

                if valid(nx, ny):
                    player[:] = [nx, ny]

                    if maze[ny][nx] == ".":
                        score += 10
                        maze[ny][nx] = " "

                    elif maze[ny][nx] == "o":
                        score += 50
                        power_until = time.monotonic() + 7

            now = time.monotonic()

            if now - last_ghost_move >= ghost_interval:
                move_ghosts()
                last_ghost_move = now

            if remaining_pellets() == 0:
                level += 1
                ghost_interval = max(
                    0.20, ghost_interval - 0.025
                )
                reset_level()

            draw()
            time.sleep(0.035)

    finally:
        termios.tcsetattr(
            sys.stdin,
            termios.TCSADRAIN,
            old_settings
        )

        save_high_score()
        terminal_end()

    print()
    print(YELLOW + BOLD + "     GAME OVER!" + RESET)
    print(GOLD + f"     FINAL SCORE: {score}" + RESET)
    print(GREEN + f"     HIGH SCORE: {high_score}" + RESET)
    print(CYAN + "     THANKS FOR PLAYING!" + RESET)


if __name__ == "__main__":
    main()
