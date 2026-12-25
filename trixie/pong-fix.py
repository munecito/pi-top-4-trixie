# pi-top's Pong can lose the ball: after a paddle hit it may reverse the ball again in the next frame, or a fast ball may jump
# past the paddle, and then no point is counted and no new ball comes. This bounces only a ball that moves towards a paddle or a
# wall, counts a ball that has passed a paddle, and limits the speed.
import sys
p = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/demo_projects/pi_top_4/pong_game/pong.py"
s = open(p).read()
for old, new in [
    ("        return abs(self.x_pos - paddle.x_pos) <= BALL_RADIUS + PADDLE_SIZE[0] // 2\n",
     "        reach = BALL_RADIUS + PADDLE_SIZE[0] // 2\n"
     "        if paddle.x_pos < miniscreen.width // 2:\n"
     "            return self.vel[0] < 0 and self.x_pos <= paddle.x_pos + reach\n"
     "        return self.vel[0] > 0 and self.x_pos >= paddle.x_pos - reach\n"),
    ("            self.y_pos <= BALL_RADIUS\n            or self.y_pos >= miniscreen.height + 1 - BALL_RADIUS\n",
     "            (self.y_pos <= BALL_RADIUS and self.vel[1] < 0)\n"
     "            or (self.y_pos >= miniscreen.height + 1 - BALL_RADIUS and self.vel[1] > 0)\n"),
    ("        self.vel[1] = speed_factor * y_vel\n",
     "        self.vel[1] = speed_factor * y_vel\n"
     "        self.vel = [max(-6, min(6, v)) for v in self.vel]\n"),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
open(p, "w").write(s)
