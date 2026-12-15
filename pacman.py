
#!/usr/bin/env python3

import os
import sys
import time
import random
import select
import termios
import tty

# PAC-MAN TERMINAL EDITION

MAZE = [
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
"#o..#...........#..o#",
"#.###.#.#####.#.###.#",
"###################"
]

# Normalize maze dimensions safely
WIDTH = max(len(row) for row in MAZE)
MAZE = [list(row.ljust(WIDTH, "#")) for row in MAZE]
HEIGHT = len(MAZE)

# Ensure solid outer borders
for x in range(WIDTH):
    MAZE[0][x] = "#"
    MAZE[HEIGHT - 1][x] = "#"

for y in range(HEIGHT):
    MAZE[y][0] = "#"
    MAZE[y][WIDTH - 1] = "#"

maze = [row[:] for row in MAZE]

# Colors
RESET = "\033[0m"
BLUE = "\033[94m"
YELLOW = "\033[93m"
RED = "\033[91m"
CYAN = "\033[96m"
GREEN = "\033[92m"
PURPLE = "\033[95m"
BOLD = "\033[1m"

score = 0
lives = 3
power = 0
tick = 0

# Find safe starting positions
open_cells = [
    (x, y)
    for y in range(HEIGHT)
    for x in range(WIDTH)
    if maze[y][x] != "#"
]

player = list(open_cells[0])

# Choose ghost locations away from Pac-Man
ghosts = [
    list(open_cells[-1]),
    list(open_cells[len(open_cells) // 3]),
    list(open_cells[len(open_cells) // 2]),
    list(open_cells[(len(open_cells) * 2) // 3])
]

direction = (0, 0)


def clear():
    print("\033[2J\033[H", end="")


def valid(x, y):
    return (
        0 <= x < WIDTH
        and 0 <= y < HEIGHT
        and maze[y][x] != "#"
    )


def get_key():
    ready, _, _ = select.select([sys.stdin], [], [], 0)
    if ready:
        key = sys.stdin.read(1)

        if key == "\x1b":
            if select.select([sys.stdin], [], [], 0.01)[0]:
                sys.stdin.read(1)
                if select.select([sys.stdin], [], [], 0.01)[0]:
                    arrow = sys.stdin.read(1)
                    return {
                        "A": "w",
                        "B": "s",
                        "C": "d",
                        "D": "a"
                    }.get(arrow, "")

        return key.lower()

    return ""


def draw():
    clear()

    print(GREEN + BOLD)
    print("       PAC-MAN ARCADE")
    print(RESET)

    print(
        YELLOW + f"SCORE: {score}   " +
        RED + f"LIVES: {lives}" +
        RESET
    )

    print()

    for y in range(HEIGHT):
        line = ""

        for x in range(WIDTH):

            if player == [x, y]:
                line += YELLOW + "C" + RESET

            elif any(g == [x, y] for g in ghosts):
                if power > 0:
                    line += CYAN + "G" + RESET
                else:
                    line += RED + "G" + RESET

            elif maze[y][x] == "#":
                line += BLUE + "#" + RESET

            elif maze[y][x] == ".":
                line += GREEN + "." + RESET

            elif maze[y][x] == "o":
                line += PURPLE + "O" + RESET

            else:
                line += " "

        print(line)

    print()
    print(CYAN + "WASD / ARROWS = MOVE" + RESET)
    print(CYAN + "Q = QUIT" + RESET)


def move_ghosts():
    global score, lives

    for i, ghost in enumerate(ghosts):

        options = [
            (0, 1),
            (0, -1),
            (1, 0),
            (-1, 0)
        ]

        random.shuffle(options)

        for dx, dy in options:

            nx = ghost[0] + dx
            ny = ghost[1] + dy

            if valid(nx, ny):
                ghosts[i] = [nx, ny]
                break

        if ghosts[i] == player:

            if power > 0:
                score += 200

                available = [
                    cell for cell in open_cells
                    if cell != player
                ]

                ghosts[i] = list(random.choice(available))

            else:
                lives -= 1
                player[:] = list(open_cells[0])

                if lives <= 0:
                    return

                time.sleep(0.6)
                break


def main():
    global score, lives, power, tick, direction

    old_settings = termios.tcgetattr(sys.stdin)

    try:
        tty.setcbreak(sys.stdin.fileno())

        draw()

        while lives > 0:

            key = get_key()

            if key == "q":
                break

            if key == "w":
                direction = (0, -1)
            elif key == "s":
                direction = (0, 1)
            elif key == "a":
                direction = (-1, 0)
            elif key == "d":
                direction = (1, 0)

            nx = player[0] + direction[0]
            ny = player[1] + direction[1]

            if valid(nx, ny):
                player[:] = [nx, ny]

                if maze[ny][nx] == ".":
                    score += 10
                    maze[ny][nx] = " "

                elif maze[ny][nx] == "o":
                    score += 50
                    power = 40
                    maze[ny][nx] = " "

            tick += 1

            if tick % 3 == 0:
                move_ghosts()

            if power > 0:
                power -= 1

            if lives <= 0:
                break

            if not any(
                cell in (".", "o")
                for row in maze
                for cell in row
            ):
                draw()
                print(GREEN + BOLD + "\nYOU CLEARED THE MAZE!" + RESET)
                break

            draw()
            time.sleep(0.08)

    finally:
        termios.tcsetattr(
            sys.stdin,
            termios.TCSADRAIN,
            old_settings
        )

    clear()

    print(YELLOW + BOLD)
    print("   GAME OVER!")
    print(RESET)

    print("FINAL SCORE:", score)
    print("THANKS FOR PLAYING!")

    print()


if __name__ == "__main__":
    main()
