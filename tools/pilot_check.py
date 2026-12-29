"""Opt-in integration test with a running local model. No service management."""

import time

from src.flight import FT, KT
from src.game import Game


def main():
    g = Game(capture=True, size="1280x720")
    g.reset()
    g.toggle_pilot()
    start = time.monotonic()
    frames = 0
    next_print = 0
    pending_frames = 0
    active_steps = 0
    try:
        while time.monotonic() - start < 95:
            waiting = g.pilot.pending is not None
            old_y = g.f.y
            g.taskMgr.step()
            pending_frames += int(waiting)
            active_steps += int(waiting and old_y != g.f.y)
            frames += 1
            if time.monotonic() - start >= next_print:
                next_print += 4
                print(
                    round(time.monotonic() - start, 1),
                    frames,
                    round(g.t, 2),
                    round(g.f.v * KT),
                    round(g.f.z * FT),
                    g.coach.status,
                    g.pilot.status,
                    g.pilot.observations[-1:],
                    flush=True,
                )
            if g.f.success or g.f.end:
                break
            time.sleep(0.005)
        print("result", g.f.success, g.f.end, g.pilot.observations, flush=True)
        print(
            "Model in flight",
            pending_frames,
            "frames,",
            active_steps,
            "with position change",
            g.pilot.actions,
        )
        assert g.f.success and frames > 200 and active_steps > 0
        assert {k for k, source, _ in g.pilot.actions if source == "model"} == {"W", "G"}, (
            "Model did not drive both throttle and gear"
        )
    finally:
        g.coach.close()
        g.destroy()


if __name__ == "__main__":
    main()
