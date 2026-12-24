"""Getting about: walking along edges, climbing the sides of windows, hanging and hopping off."""
from dataclasses import dataclass

from petapp.engine.body import Body
from petapp.engine.brain import WALK, Brain
from petapp.engine.clips import Player
from petapp.engine.world import Ledge, Wall, World

CLIMB = 52.0                  # points per second
HANDS = 0.4                   # how far up its body the wall must reach
HOP = 0.3                     # seconds to get over a corner
GRIP = 2.0                    # hands overlap the edge, so there is no gap
CATCH = 28.0                  # how close to a side or the top you can let go and have it hold on
FLICK = 700.0                 # moving away faster than this is a throw, not putting it down
JUMP = 200.0                  # how high it can jump to catch the bottom of a window
ENDINGS = ("hang", "hang", "leap", "leap", "down")   # what it does up the side of the screen
LEAVE = {"Still": 0.0, "Calm": 0.35, "Playful": 0.6}  # chance of getting off at the end of a window


@dataclass
class Hop:
    """A short move round a corner."""
    start: tuple[float, float]
    end: tuple[float, float]
    then: str                 # stand, up, down or hang
    done: float = 0.0


class Travel:
    """The moving half of a pet. Pet adds everything else."""
    world: World
    body: Body
    brain: Brain
    player: Player
    flip: bool
    tall: float               # feet to top of head
    reach: float              # middle to fingertips when climbing
    hang_length: float        # feet to fingertips when hanging

    def __init__(self) -> None:
        self.target: Wall | None = None
        self.hop: Hop | None = None
        self.side, self.way, self.left = -1, -1, 0.0   # which wall, up or down, seconds left hanging
        self.ending, self.goal = "hang", 0.0           # up the side of the screen: what then, and how high

    def let_go(self, vx: float = 0.0, vy: float = 0.0) -> None:
        self.target = self.hop = None
        self.body.fall(vx, vy)
        self.player.play("fall")

    # put somewhere by a person
    def hold_on(self) -> bool:
        """Let go beside something it can climb, or at the top of the screen, it holds on."""
        b, screen = self.body, self.world.screen_at(self.body.x, self.body.y - self.tall / 2)
        above = any(s is not screen and s.x <= b.x <= s.right and s.y < screen.y <= s.bottom + 1 for s in self.world.screens)
        if b.y - self.hang_length <= screen.y + CATCH and b.vy < FLICK and not above:
            x = min(max(b.x, screen.x + b.half), screen.right - b.half)
            b.host, b.state = -1 - self.world.screens.index(screen), "hop"
            self.hop = Hop((b.x, b.y), (x, screen.y + self.hang_length - GRIP), "hang")
            self.player.play("hang")
            return True
        hands = b.y - self.tall * HANDS
        def gap(w: Wall) -> float:
            past = (b.x - self.beside(w)) * w.side            # below 0, it is over the edge
            return abs(past) if w.win >= 0 else max(0.0, past)
        near = [w for w in (*self.world.walls, *self.world.sides) if gap(w) <= CATCH and w.y0 <= hands <= w.y1
                and b.vx * w.side < FLICK and (w.win < 0 or self.top_of(w))]
        if not near:
            return False
        self.take(min(near, key=gap))
        return True

    def take(self, w: Wall) -> None:
        """Get a grip on this side and start climbing."""
        b = self.body
        self.brain.do("climb", 5.0)
        self.side, self.flip, self.ending, self.goal = w.side, w.side > 0, "hang", w.y0 + self.tall * 1.05
        b.host, b.state, self.hop = w.win, "hop", Hop((b.x, b.y), (self.beside(w), b.y), "up")
        self.player.play("climb")

    def catch_side(self) -> bool:
        """Thrown at the side of the screen, it catches on."""
        b = self.body
        hands = b.y - self.tall * HANDS
        side = next((w for w in self.world.sides if w.side == b.bumped and w.y0 <= hands <= w.y1
                     and abs(w.x - b.x) <= b.half + 1), None)
        if side is None or b.y > side.y1 - self.tall / 2:
            return False
        self.take(side)
        return True

    # on the flat
    def walk(self, dt: float) -> None:
        b, plan = self.body, self.brain.plan
        edge = self.world.ledge_under(b.x, b.y, b.host)
        if edge is None:
            self.let_go()
            return
        b.host = edge.win
        lo, hi = self.world.walkable(b.x, edge)
        lo, hi = lo + b.half, hi - b.half
        if plan.act == "climb":
            if self.target is None and not self.find_wall(edge, lo, hi):
                plan.act = "walk"
            elif self.walk_to_wall(dt, lo, hi):
                return
        b.x += plan.way * WALK * plan.pace * dt
        if lo >= hi:
            b.x = (lo + hi) / 2
            plan.act = "idle"
        elif b.x <= lo or b.x >= hi:
            end = -1 if b.x <= lo else 1
            b.x = lo if end < 0 else hi
            if plan.act == "walk" and plan.way == end and self.leave(end):
                return
            plan.way = -end
        self.flip = plan.way < 0

    def leave(self, end: int) -> bool:
        """At the end of a window: sometimes climb down or hop off, otherwise turn round."""
        b = self.body
        if b.host is None or self.brain.rng.random() >= min(0.95, LEAVE[self.brain.level] * self.brain.nature.jumps):
            return False
        corner, wall = self.world.corner(b.host, end), self.world.wall(b.host, end, b.y)
        if corner is None or abs(b.x + end * b.half - (corner.x0 if end < 0 else corner.x1)) > 1:
            return False                          # that end is behind another window
        if wall and wall.y1 - wall.y0 > self.tall and self.brain.rng.random() < 0.6:
            self.side, b.state = end, "hop"
            self.hop = Hop((b.x, b.y), (self.beside(wall), wall.y0 + self.tall * 0.45), "down")
            self.player.play("climb")
            self.flip = end > 0
        else:
            self.let_go(end * 170, -420)
        return True

    # finding something to climb
    def beside(self, wall: Wall) -> float:
        return wall.x + wall.side * (self.reach - GRIP)

    def find_wall(self, edge: Ledge, lo: float, hi: float) -> bool:
        """The nearest window side it can walk to and get to the top of."""
        def good(w: Wall) -> bool:
            return (w.win != edge.win and lo <= self.beside(w) <= hi and w.y1 >= edge.y - JUMP
                    and w.y0 <= edge.y - self.tall and self.top_of(w) is not None)
        def near(w: Wall) -> float:
            return abs(self.beside(w) - self.body.x)
        windows = [w for w in self.world.walls if good(w)]
        sides = [w for w in self.world.sides if w.y0 <= edge.y - 2 * self.tall and w.y1 >= edge.y - JUMP
                 and lo - self.reach <= self.beside(w) <= hi + self.reach]
        choice = windows if windows and (not sides or self.brain.rng.random() < 0.65) else sides
        self.target = min(choice, key=near, default=None)
        if self.target:                           # long enough to get there
            self.brain.plan.left = max(self.brain.plan.left, near(self.target) / (WALK * self.brain.plan.pace) + 1)
        return self.target is not None

    def top_of(self, w: Wall) -> Ledge | None:
        box, corner = self.world.window(w.win), self.world.corner(w.win, w.side)
        return corner if box and corner and abs(box.y - w.y0) < 1 else None

    def walk_to_wall(self, dt: float, lo: float, hi: float) -> bool:
        """True once it has started to climb."""
        b, plan = self.body, self.brain.plan
        gap = min(max(self.beside(self.target), lo), hi) - b.x
        if abs(gap) > WALK * plan.pace * dt:
            plan.way = 1 if gap > 0 else -1
            return False
        w, self.target = self.target, None
        b.x, b.host, b.state = self.beside(w), w.win, "wall"
        self.side, self.way, self.flip = w.side, -1, w.side > 0
        if w.win < 0:
            self.ending = "hang" if self.brain.next or self.brain.level == "Still" else self.brain.rng.choice(ENDINGS)
            top = w.y0 + self.tall * 1.05
            self.goal = top if self.ending == "hang" else self.brain.rng.uniform(top, max(top, w.y1 - 2 * self.tall))
        catch = w.y1 + self.tall * HANDS - 6
        if catch < b.y:                           # the window stops short of the floor
            self.hop, b.state = Hop((b.x, b.y), (b.x, catch), "up"), "hop"
        self.player.play("climb", plan.pace)
        return True

    # on the side of a window, or of the screen
    def climb(self, dt: float) -> None:
        b, box = self.body, self.world.window(self.body.host)
        wall = self.world.wall(b.host, self.side, b.y - self.tall * HANDS)
        if wall is None or (box is None and wall.win >= 0):
            self.off_the_end(box)
            return
        y0 = b.y
        b.x, b.y = self.beside(wall), b.y + self.way * CLIMB * self.brain.plan.pace * dt
        if self.way < 0 and box is None:
            if b.y <= self.goal:
                self.enough(wall)
        elif self.way < 0 and b.y <= box.y + self.tall * 0.45:
            top = self.top_of(wall)
            if top is None:
                self.let_go()
                return
            x = min(max(box.x + b.half if self.side < 0 else box.right - b.half, top.x0), top.x1)
            self.hop, b.state = Hop((b.x, b.y), (x, box.y), "stand"), "hop"
        elif self.way > 0 and (edge := self.world.landing(b.x, y0 + 0.01, b.y)):
            b.stand(edge)
            self.settle()

    def enough(self, side: Wall) -> None:
        """High enough up the side of the screen."""
        b = self.body
        if self.ending == "down":
            self.way = 1
        elif self.ending == "hang" and b.y - side.y0 < self.tall * 1.1:
            x = side.x + side.side * max(b.half * 1.3, self.reach)
            self.hop, b.state = Hop((b.x, b.y), (x, side.y0 + self.hang_length - GRIP), "hang"), "hop"
        else:
            self.let_go(side.side * self.brain.rng.uniform(160, 420), -420)

    def off_the_end(self, box) -> None:
        """Ran out of window on the way down. Hang from the bottom if there's room, or drop."""
        b = self.body
        if box and self.way > 0 and b.y - self.tall * HANDS >= box.bottom - 2:
            x = box.x + b.half * 1.3 if self.side < 0 else box.right - b.half * 1.3
            bottom = self.world.bottom_seen(b.host, x)
            floor = self.world.screen_at(x, box.bottom).bottom
            if bottom is not None and floor - bottom > self.hang_length + 20:
                self.hop, b.state = Hop((b.x, b.y), (x, bottom + self.hang_length - GRIP), "hang"), "hop"
                return
        self.let_go()

    def round_the_corner(self, dt: float) -> None:
        h, b = self.hop, self.body
        h.done = min(1.0, h.done + dt / HOP)
        out, late = 1 - (1 - h.done) ** 2, h.done ** 2
        if h.then in ("down", "hang"):                   # out sideways first, then down
            out, late = late, out
        b.x = h.start[0] + (h.end[0] - h.start[0]) * late
        b.y = h.start[1] + (h.end[1] - h.start[1]) * out
        if h.done < 1:
            return
        self.hop = None
        if h.then in ("up", "down"):
            b.state, self.way = "wall", 1 if h.then == "down" else -1
        elif h.then == "hang":
            b.state, self.left = "hang", self.brain.rng.uniform(3, 7)
            self.flip = False
            self.player.play("hang")
        elif edge := self.world.ledge_under(b.x, b.y, b.host):
            b.stand(edge)
            self.settle()
        else:
            self.let_go()

    def hang(self, dt: float) -> None:
        self.left -= dt
        if self.left <= 0:
            self.let_go()

    def settle(self) -> None:
        self.brain.do("idle", 1.2)
        self.player.play("idle")

    # when windows move
    def ride(self, old: World, new: World) -> None:
        """Keep its place on the window it's on, or fall if that place has gone."""
        b = self.body
        self.target = None                        # look again; it may have moved
        if b.state in ("air", "held"):
            return
        if b.host is not None and b.host < 0:
            if old.screens != new.screens:        # the side it was on may have moved
                self.let_go()
            return
        if b.host is not None:
            was, now = old.window(b.host), new.window(b.host)
            if now is None:
                self.let_go()
                return
            if was and was != now:
                self.shift(was, now)
        if b.state == "ground" and new.ledge_under(b.x, b.y, b.host) is None:
            self.let_go()
        elif b.state == "wall" and new.wall(b.host, self.side, b.y - self.tall * HANDS) is None and self.way < 0:
            self.let_go()
        elif b.state == "hang" and new.bottom_seen(b.host, b.x) is None:
            self.let_go()

    def shift(self, was, now) -> None:
        b = self.body
        if b.state in ("wall", "hop"):            # these belong to one side
            dx = now.x - was.x if self.side < 0 else now.right - was.right
        else:                                     # resizing moves one side; the pet stays put
            dx = now.x - was.x if abs(now.w - was.w) < 1 else 0.0
        dy = now.bottom - was.bottom if b.state == "hang" else now.y - was.y
        b.x, b.y = b.x + dx, b.y + dy
        if b.state in ("ground", "hang") and now.w > 2 * b.half:
            b.x = min(max(b.x, now.x + b.half), now.right - b.half)
        if self.hop:
            (x0, y0), (x1, y1) = self.hop.start, self.hop.end
            self.hop.start, self.hop.end = (x0 + dx, y0 + dy), (x1 + dx, y1 + dy)
