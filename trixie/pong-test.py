# Plays many Pong rallies without the screen and counts how often the ball leaves the screen and never comes back.
# Run on the pi-top: python3 pong-test.py [path to pong.py]
import random
import sys
import types

path = sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/python3/dist-packages/pt_miniscreen/demo_projects/pi_top_4/pong_game/pong.py"


class FakeScreen:
    width, height, mode, size = 128, 64, "1", (128, 64)

    def set_max_fps(self, fps):
        pass


fake = types.ModuleType("pitop.system.pitop")
fake.Pitop = lambda: types.SimpleNamespace(miniscreen=FakeScreen())
sys.modules["pitop.system.pitop"] = fake
game = {"__name__": "pong"}
exec(compile(open(path).read(), path, "exec"), game)

lost = stuck = finished = 0
for seed in range(2000):
    random.seed(seed)
    game["ball"] = ball = game["Ball"]()
    game["l_paddle"] = left = game["Paddle"]([0, 32])
    game["r_paddle"] = right = game["Paddle"]([126, 32])
    skill = random.random()
    for frame in range(5000):
        for paddle in (left, right):
            gap = ball.y_pos - paddle.y_pos
            paddle.vel = 0 if random.random() > skill or abs(gap) < 4 else (4 if gap > 0 else -4)
        game["update_positions"]()
        if game["match_finished"]():
            finished += 1
            break
        if not (-10 < ball.x_pos < 138 and -10 < ball.y_pos < 74):
            lost += 1
            break
    else:
        stuck += 1
print(f"matches finished {finished}, ball lost {lost}, never ended {stuck}")
