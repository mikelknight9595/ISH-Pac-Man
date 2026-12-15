
#!/usr/bin/env python3
import os, sys, time, random, shutil, select, termios, tty
from collections import deque

# PAC-MAN ARCADE - DIAMOND EDITION

MAZE = [
"###############",
"#.....#.......#",
"#.###.#.#####.#",
"#o#...#.....#o#",
"#.###.###.#.#.#",
"#.....#...#...#",
"###.#.#.###.###",
"#...#...#...#.#",
"#.###.#####.#.#",
"#...#.....#...#",
"#.#####.#.###.#",
"#.....#.#.....#",
"#.###.#.#####.#",
"#o....#.......#",
"###############"
]

H, W = len(MAZE), len(MAZE[0])

RESET = "\033[0m"
CYAN = "\033[96m"
BLUE = "\033[94m"
YELLOW = "\033[93m"
RED = "\033[91m"
PINK = "\033[95m"
GREEN = "\033[92m"
WHITE = "\033[97m"
ORANGE = "\033[38;5;208m"

WALL = BLUE + "██" + RESET
PELLET = CYAN + "💎" + RESET
POWER = WHITE + "💠" + RESET
PAC = YELLOW + "🌕" + RESET
EMPTY = "  "

GHOST_COLORS = [RED, PINK, CYAN, ORANGE]
FRIGHT = BLUE + "👻" + RESET

DIRS = {
    "w": (-1, 0), "s": (1, 0),
    "a": (0, -1), "d": (0, 1)
}

ARROWS = {
    "\x1b[A": "w", "\x1b[B": "s",
    "\x1b[D": "a", "\x1b[C": "d"
}

def valid(r, c):
    return 0 <= r < H and 0 <= c < W and MAZE[r][c] != "#"

def neighbors(pos):
    r, c = pos
    for dr, dc in DIRS.values():
        p = (r + dr, c + dc)
        if valid(*p):
            yield p

def next_step(start, target):
    queue = deque([(start, None)])
    seen = {start}

    while queue:
        pos, first = queue.popleft()
        if pos == target:
            return first

        for nxt in neighbors(pos):
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, nxt if first is None else first))
    return None

class Ghost:
    def __init__(self, r, c, number):
        self.pos = (r, c)
        self.home = (r, c)
        self.number = number
        self.delay = number * 2

    def move(self, player, frightened):
        if self.delay:
            self.delay -= 1
            return

        self.delay = random.randint(2, 4)
        options = list(neighbors(self.pos))

        if not options:
            return

        if frightened:
            self.pos = random.choice(options)
            return

        target = player

        if self.number == 1:
            target = (
                max(1, min(H - 2, player[0] - 2)),
                player[1]
            )
        elif self.number == 2 and random.random() < 0.3:
            target = random.choice(options)

        if random.random() < 0.85:
            scored = []
            for p in options:
                step = next_step(p, target)
                if step is not None:
                    distance = abs(p[0] - target[0]) + abs(p[1] - target[1])
                    scored.append((distance, p))
            if scored:
                self.pos = min(scored)[1]
                return

        self.pos = random.choice(options)

class Game:
    def __init__(self):
        self.score = 0
        self.high = 0
        self.lives = 3
        self.level = 1
        self.reset()

    def reset(self):
        self.board = [list(row) for row in MAZE]
        self.player = (1, 1)
        self.direction = (0, 1)
        self.wanted = (0, 1)
        self.ghosts = [
            Ghost(7, 7, 0),
            Ghost(7, 8, 1),
            Ghost(7, 6, 2),
            Ghost(7, 9, 3)
        ]
        self.power_until = 0
        self.dots = sum(row.count(".") + row.count("o") for row in self.board)

    def player_move(self):
        r, c = self.player

        dr, dc = self.wanted
        if valid(r + dr, c + dc):
            self.direction = self.wanted

        dr, dc = self.direction
        nr, nc = r + dr, c + dc

        if valid(nr, nc):
            self.player = (nr, nc)

        r, c = self.player
        tile = self.board[r][c]

        if tile == ".":
            self.score += 10
            self.board[r][c] = " "
            self.dots -= 1

        elif tile == "o":
            self.score += 50
            self.board[r][c] = " "
            self.dots -= 1
            self.power_until = time.time() + 8

        if self.dots == 0:
            self.score += 500
            self.level += 1
            self.reset()

    def ghost_move(self):
        frightened = time.time() < self.power_until
        for ghost in self.ghosts:
            ghost.move(self.player, frightened)

    def collisions(self):
        frightened = time.time() < self.power_until

        for ghost in self.ghosts:
            if ghost.pos == self.player:
                if frightened:
                    self.score += 200
                    ghost.pos = ghost.home
                    ghost.delay = 5
                else:
                    self.lives -= 1
                    if self.lives <= 0:
                        return False

                    self.player = (1, 1)
                    self.direction = (0, 1)
                    self.wanted = (0, 1)

                    for g in self.ghosts:
                        g.pos = g.home
                        g.delay = 5
                    break
        return True

    def render(self):
        board = [row[:] for row in self.board]

        for ghost in self.ghosts:
            r, c = ghost.pos
            board[r][c] = "G"

        r, c = self.player
        board[r][c] = "P"

        frightened = time.time() < self.power_until
        lines = [
            CYAN + "╔══════════════════════════════╗" + RESET,
            CYAN + "║       PAC-MAN ARCADE         ║" + RESET,
            CYAN + "╚══════════════════════════════╝" + RESET,
            f" SCORE: {self.score:<8} BEST: {self.high}",
            f" LEVEL: {self.level:<8} LIVES: {'❤️ ' * self.lives}",
            ""
        ]

        for r, row in enumerate(board):
            line = ""
            for c, tile in enumerate(row):
                if tile == "#":
                    line += WALL
                elif tile == ".":
                    line += PELLET
                elif tile == "o":
                    line += POWER
                elif tile == "P":
                    line += PAC
                elif tile == "G":
                    ghost = next(g for g in self.ghosts if g.pos == (r, c))
                    line += FRIGHT if frightened else GHOST_COLORS[ghost.number] + "👻" + RESET
                else:
                    line += EMPTY
            lines.append(line)

        lines += [
            "",
            YELLOW + "WASD / ARROWS: MOVE" + RESET,
            CYAN + "P: PAUSE    Q: QUIT" + RESET,
            GREEN + "POWER MODE!" + RESET if frightened else ""
        ]

        return lines

def read_keys():
    result = []
    while select.select([sys.stdin], [], [], 0)[0]:
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            seq = ch
            while select.select([sys.stdin], [], [], 0.005)[0]:
                seq += sys.stdin.read(1)
            result.append(ARROWS.get(seq, ""))
        else:
            result.append(ch.lower())
    return result

def draw(lines, previous):
    for i, line in enumerate(lines):
        if i >= len(previous) or line != previous[i]:
            sys.stdout.write(f"\033[{i+1};1H\033[2K{line}")
    sys.stdout.flush()

def main():
    game = Game()
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    previous = []
    paused = False

    try:
        tty.setcbreak(fd)
        sys.stdout.write("\033[2J\033[H\033[?25l")
        print(YELLOW + """
    ██████╗  █████╗  ██████╗
    ██╔══██╗██╔══██╗██╔════╝
    ██████╔╝███████║██║
    ██╔═══╝ ██╔══██║██║
    ██║     ██║  ██║╚██████╗
    ╚═╝     ╚═╝  ╚═╝ ╚═════╝
        """ + RESET)
        print(CYAN + "      DIAMOND ARCADE EDITION" + RESET)
        print("\n Collect diamonds. Escape the ghosts!")
        print("\n Press ENTER to play.")
        while True:
            if select.select([sys.stdin], [], [], 0.1)[0]:
                if sys.stdin.read(1) in ("\n", "\r"):
                    break

        sys.stdout.write("\033[2J\033[H")
        previous = []
        last = time.monotonic()
        tick = 0
        game_over = False

        while not game_over:
            now = time.monotonic()

            for key in read_keys():
                if key in DIRS:
                    game.wanted = DIRS[key]
                elif key == "q":
                    return
                elif key == "p":
                    paused = not paused
                    previous = []

            if not paused and now - last >= max(0.11, 0.18 - game.level * 0.008):
                last = now
                tick += 1

                game.player_move()

                if tick % 2 == 0:
                    game.ghost_move()

                if not game.collisions():
                    game_over = True

                game.high = max(game.high, game.score)

            if not paused or not previous:
                lines = game.render()
                if paused:
                    lines.append(YELLOW + "          PAUSED" + RESET)
                draw(lines, previous)
                previous = lines

            time.sleep(0.025)

        sys.stdout.write("\033[2J\033[H")
        print(RED + "       GAME OVER" + RESET)
        print(YELLOW + f"\n FINAL SCORE: {game.score}" + RESET)
        print(f"\n HIGH SCORE: {game.high}")
        print("\n Thanks for playing!")
        print("\n Press Q to exit.")

        while True:
            if select.select([sys.stdin], [], [], 0.1)[0]:
                if sys.stdin.read(1).lower() == "q":
                    break

    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        sys.stdout.write("\033[?25h\033[0m\n")
        sys.stdout.flush()

if __name__ == "__main__":
    main()
