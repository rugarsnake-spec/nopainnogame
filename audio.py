import math
import random
import struct
import pygame

class RetroAudioEngine:

    def __init__(self):
        self.enabled = True
        self.music_enabled = True
        self.sample_rate = 22050
        self.sounds = {}
        self.bgm_channel = None
        self.bgm_sound = None

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(
                    frequency=self.sample_rate, size=-16, channels=1, buffer=512
                )
            pygame.mixer.set_num_channels(16)
            self.bgm_channel = pygame.mixer.Channel(0)
            self._build_sounds()
            self._build_bgm()
            self.start_bgm()
        except Exception as e:
            print(f"Аудио отключено: {e}")
            self.enabled = False

    def _make_sound(self, samples):
        raw = bytearray()
        for s in samples:
            val = max(-32767, min(32767, int(s * 32767)))
            raw.extend(struct.pack("<h", val))
        return pygame.mixer.Sound(buffer=bytes(raw))

    def _synth_sweep(
        self, f_start, f_end, duration, wave="square", volume=0.25, noise_mix=0.0
    ):
        n = int(self.sample_rate * duration)
        samples = []
        phase = 0.0
        for i in range(n):
            t = i / max(1, n - 1)
            freq = f_start + (f_end - f_start) * t
            phase += freq / self.sample_rate
            frac = phase - int(phase)

            if wave == "square":
                sig = 1.0 if frac < 0.5 else -1.0
            elif wave == "triangle":
                sig = 4.0 * abs(frac - 0.5) - 1.0
            else:
                sig = math.sin(2.0 * math.pi * frac)

            if noise_mix > 0:
                sig = sig * (1.0 - noise_mix) + random.uniform(-1.0, 1.0) * noise_mix

            env = (1.0 - t) ** 1.4
            samples.append(sig * volume * env)
        return self._make_sound(samples)

    def _build_sounds(self):
        self.sounds["step"] = self._synth_sweep(130, 55, 0.055, "triangle", 0.22, 0.25)
        self.sounds["whoosh"] = self._synth_sweep(520, 140, 0.09, "square", 0.14, 0.45)
        self.sounds["jump"] = self._synth_sweep(180, 460, 0.16, "square", 0.20, 0.1)
        self.sounds["hit_light"] = self._synth_sweep(260, 75, 0.09, "square", 0.28, 0.35)
        self.sounds["hit_heavy"] = self._synth_sweep(190, 40, 0.18, "square", 0.36, 0.45)
        self.sounds["slam"] = self._synth_sweep(120, 28, 0.30, "triangle", 0.48, 0.5)
        self.sounds["hurt"] = self._synth_sweep(340, 120, 0.14, "square", 0.24, 0.2)
        self.sounds["knockdown"] = self._synth_sweep(220, 35, 0.30, "square", 0.34, 0.4)
        self.sounds["super_ready"] = self._synth_sweep(440, 880, 0.22, "square", 0.22, 0.0)
        self.sounds["super_cast"] = self._synth_sweep(280, 960, 0.28, "square", 0.34, 0.25)
        self.sounds["win"] = self._synth_sweep(330, 660, 0.45, "square", 0.26, 0.0)
        self.sounds["lose"] = self._synth_sweep(240, 75, 0.55, "triangle", 0.30, 0.15)

    def _note_freq(self, midi_note):
        if midi_note <= 0:
            return 0.0
        return 440.0 * (2.0 ** ((midi_note - 69) / 12.0))

    def _build_bgm(self):
        bpm = 136
        step_dur = 60.0 / bpm / 4.0
        steps = 32

        lead_seq = [
            64, 0, 64, 67, 69, 0, 67, 64,
            62, 0, 62, 64, 67, 0, 64, 0,
            64, 0, 64, 67, 71, 0, 69, 67,
            69, 67, 64, 62, 64, 0, 0, 0,
        ]
        bass_seq = [
            40, 40, 52, 40, 40, 40, 52, 40,
            38, 38, 50, 38, 43, 43, 55, 43,
            40, 40, 52, 40, 40, 40, 52, 40,
            45, 45, 43, 43, 40, 40, 52, 40,
        ]
        drum_seq = [
            1, 3, 3, 3, 2, 3, 1, 3,
            1, 3, 1, 3, 2, 3, 3, 2,
            1, 3, 3, 3, 2, 3, 1, 3,
            1, 1, 2, 3, 2, 2, 3, 3,
        ]

        samples = []
        lead_phase = 0.0
        bass_phase = 0.0

        for step in range(steps):
            n_step = int(self.sample_rate * step_dur)
            f_lead = self._note_freq(lead_seq[step])
            f_bass = self._note_freq(bass_seq[step])
            drum = drum_seq[step]

            for i in range(n_step):
                t = i / max(1, n_step - 1)
                mix = 0.0

                if f_lead > 0:
                    lead_phase += f_lead / self.sample_rate
                    frac = lead_phase - int(lead_phase)
                    sq = 1.0 if frac < 0.25 else -1.0
                    mix += sq * 0.11 * (1.0 - 0.55 * t)

                if f_bass > 0:
                    bass_phase += f_bass / self.sample_rate
                    frac = bass_phase - int(bass_phase)
                    tri = 4.0 * abs(frac - 0.5) - 1.0
                    mix += tri * 0.17 * (1.0 - 0.35 * t)

                if drum == 1 and t < 0.45:
                    kt = t / 0.45
                    kf = 135.0 * (1.0 - 0.75 * kt)
                    mix += math.sin(2.0 * math.pi * kf * t) * 0.24 * (1.0 - kt)
                elif drum == 2 and t < 0.5:
                    st = t / 0.5
                    mix += random.uniform(-1.0, 1.0) * 0.17 * (1.0 - st)
                elif drum == 3 and t < 0.18:
                    ht = t / 0.18
                    mix += random.uniform(-1.0, 1.0) * 0.07 * (1.0 - ht)

                samples.append(mix)

        self.bgm_sound = self._make_sound(samples)

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def start_bgm(self):
        if self.enabled and self.music_enabled and self.bgm_sound and self.bgm_channel:
            if not self.bgm_channel.get_busy():
                self.bgm_channel.play(self.bgm_sound, loops=-1)

    def toggle_all(self):
        self.enabled = not self.enabled
        if not self.enabled and self.bgm_channel:
            self.bgm_channel.stop()
        elif self.enabled and self.music_enabled:
            self.start_bgm()

    def toggle_music(self):
        self.music_enabled = not self.music_enabled
        if not self.music_enabled and self.bgm_channel:
            self.bgm_channel.stop()
        elif self.enabled and self.music_enabled:
            self.start_bgm()
