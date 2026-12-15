
import os
import random
import time
import sys
import tty
import termios
import select

MAZE = [
"#####################",
"#.........#.........#",
"#.###.###.#.###.###.#",
"#o###.###.#.###.###o#",
"#...................#",
"#.###.#.#####.#.###.#",
"#.....#...#...#.....#",
"#####.###.#.###.#####",
"    #.#.......#.#    ",
"#####.#.#####.#.#####",
"#......... ........#",
"#####.#.#####.#.#####",
"    #.#.......#.#    ",
"#####.#.#####.#.#####",
"#.........#.........#",
"#.###.###.#.###.###.#",
"#o..#...........#..o#",
"###.#.#.#####.#.#.###",
"#.....#...#...#.....#",
"#.########.########.#",
"#...................#",
"#####################"
]

maze = [list(row) for row in MAZE]
H = len(maze)
W = len(maze[0])

player = [10, 10]
ghosts = [[9, 10], [11, 10], [10, 9], [10, 11]]

score = 0
lives = 3
power = 0
direction = (0, 0)

def clear():
    print("\033[2J\033[H", end="")

def valid(x, y):
    return 0 <= y < H and 0 <= x < W and maze[y][x] != "#"

def draw():
    clear()
    print("========== PAC-MAN ==========")
    print(f"SCORE: {score}    LIVES: {lives}")
    print()

    for y in range(H):
        line = ""
        for x in range(W):
            if [x, y] == player:
                line += "😃"
            elif [x, y] in ghosts:
                line += "👻" if power == 0 else "🔵"
            elif maze[y][x] == "#":
                line += "🟦"
            elif maze[y][x] == ".":
                line += " ·"
            elif maze[y][x] == "o":
                line += "🟣"
            else:
                line += "  "
        print(line)

    print("\nWASD MOVE | Q QUIT")

def move_ghosts():
    global lives

    for i, ghost in enumerate(ghosts):
        moves = [(0,1),(0,-1),(1,0),(-1,0)]
        random.shuffle(moves)

        for dx, dy in moves:
            nx = ghost[0] + dx
            ny = ghost[1] + dy

            if valid(nx, ny):
                ghost[:] = [nx, ny]
                break

        if ghost == player:
            if power > 0:
                ghosts[i] = [10, 10]
            else:
                lives -= 1
                player[:] = [10, 10]
                time.sleep(0.5)

def main():
    global score, power, direction

    old = termios.tcgetattr(sys.stdin)
    tty.setcbreak(sys.stdin.fileno())

    try:
        while lives > 0:
            ready, _, _ = select.select([sys.stdin], [], [], 0)

            if ready:
                key = sys.stdin.read(1).lower()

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

            move_ghosts()

            if power > 0:
                power -= 1

            draw()

            if not any("." in row or "o" in row for row in maze):
                print("YOU WIN!")
                break

            time.sleep(0.15)

    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old)

    clear()
    print("GAME OVER")
    print("FINAL SCORE:", score)

if __name__ == "__main__":
    main()
