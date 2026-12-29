"""Generate two local seamless sound loops. No sound files or networks required."""

import wave

import numpy as np
from panda3d.core import Filename

from .mesh import ROOT


def loops():
    rate = 24000
    t = np.arange(rate * 4) / rate
    frequencies = np.fft.rfftfreq(len(t), 1 / rate)
    rng = np.random.default_rng(737)
    for name, cutoff in (("turbine", 660), ("wind", 1400)):
        path = ROOT / ".local" / (name + ".wav")
        if not path.is_file():
            spectrum = np.fft.rfft(rng.normal(size=len(t)))
            spectrum *= np.minimum(1, frequencies / 50) / (1 + (frequencies / cutoff) ** 2)
            samples = np.fft.irfft(spectrum)
            if name == "turbine":
                for hz, strength in [
                    (62, 0.16),
                    (64, 0.06),
                    (124, 0.04),
                    (247, 0.035),
                    (495, 0.022),
                    (993, 0.024),
                ]:
                    samples += strength * np.sin(2 * np.pi * t * hz)
            samples *= 0.78 / np.max(np.abs(samples))
            with wave.open(str(path), "wb") as stream:
                stream.setparams((1, 2, rate, 0, "NONE", ""))
                stream.writeframes((samples * 32767).astype("<i2").tobytes())
        yield Filename.fromOsSpecific(str(path))


class Sounds:
    def __init__(self, game):
        self.sounds = []
        self.muted = False
        if game.sfxManagerList and game.sfxManagerList[0].isValid():
            for path in loops():
                sound = game.loader.loadSfx(path)
                sound.setLoop(True)
                sound.setVolume(0)
                sound.play()
                self.sounds.append(sound)

    def update(self, f, cockpit, quiet):
        if self.sounds:
            motor, wind = self.sounds
            volume = 0 if self.muted or quiet else (0.32 if cockpit else 0.65)
            motor.setPlayRate(0.64 + f.power * 1.56)
            motor.setVolume((0.18 + 0.55 * f.power) * volume)
            wind.setVolume(min(0.52, f.v / 245) * volume)
