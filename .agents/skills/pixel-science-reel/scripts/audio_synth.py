"""
5-Channel NES/SNES Chiptune BGM + External BGM Ducking + 8-bit Foley SFX Synthesizer.
Supports 3 built-in chiptune moods ('curious', 'tense', 'warm') OR any external BGM file
(.mp3/.wav) specified via storyboard.json -> audio.bgm_file.
"""
import argparse
import json
import subprocess
import wave
from pathlib import Path
import numpy as np

SR = 44100


def midi_to_hz(note: float) -> float:
    return 440.0 * (2.0 ** ((note - 69.0) / 12.0))


def pulse_wave(freq: np.ndarray, duty: float = 0.25) -> np.ndarray:
    phase = np.cumsum(freq / SR) % 1.0
    return np.where(phase < duty, 1.0, -1.0)


def triangle_wave(freq: np.ndarray) -> np.ndarray:
    phase = np.cumsum(freq / SR) % 1.0
    return 4.0 * np.abs(phase - 0.5) - 1.0


def soft_lowpass(sig: np.ndarray, alpha: float = 0.35) -> np.ndarray:
    if len(sig) < 3:
        return sig
    out = sig.copy()
    out[1:-1] = (1.0 - alpha) * sig[1:-1] + (alpha * 0.5) * (sig[:-2] + sig[2:])
    return out


def adsr_env(n: int, a: float = 0.01, d: float = 0.08, s: float = 0.65, r: float = 0.06) -> np.ndarray:
    dur = n / SR
    env = np.ones(n) * s
    a_n = max(1, int(min(a, dur * 0.3) * SR))
    d_n = max(1, int(min(d, dur * 0.4) * SR))
    r_n = max(1, int(min(r, dur * 0.4) * SR))
    env[:a_n] = np.linspace(0.0, 1.0, a_n)
    d_end = min(n, a_n + d_n)
    if d_end > a_n:
        env[a_n:d_end] = np.linspace(1.0, s, d_end - a_n)
    r_start = max(0, n - r_n)
    env[r_start:] *= np.linspace(1.0, 0.0, n - r_start)
    return env


MOOD_PRESETS = {
    "curious": {
        "bpm": 126.0,
        "chords_main": [([60, 64, 67], 48), ([55, 59, 62], 43), ([57, 60, 64], 45), ([53, 57, 60], 41)],
        "chords_mid": [([57, 60, 64], 45), ([53, 57, 60], 41), ([50, 53, 57], 38), ([55, 59, 62], 43)],
        "melody_a": [
            72, None, 76, None, 79, None, 76, 74,  72, None, 67, None, 72, None, None, None,
            74, None, 79, None, 83, None, 79, 76,  74, None, 71, None, 74, None, None, None,
            76, None, 79, None, 81, None, 79, 76,  72, None, 74, None, 76, None, None, None,
            77, None, 76, None, 74, None, 72, 74,  76, None, 72, None, None, None, None, None,
        ],
        "melody_b": [
            79, None, 76, 79, 84, None, 81, None,  79, None, 76, None, 72, None, 74, None,
            76, None, 79, 81, 83, None, 79, None,  74, None, 76, None, 79, None, None, None,
            81, None, 79, 76, 79, None, 76, 72,    74, None, 76, None, 79, None, None, None,
            77, None, 79, 81, 79, None, 76, 74,    72, None, None, None, 72, None, None, None,
        ],
    },
    "tense": {
        "bpm": 134.0,
        "chords_main": [([57, 60, 64], 45), ([52, 55, 59], 40), ([53, 57, 60], 41), ([55, 59, 62], 43)],
        "chords_mid": [([57, 60, 64], 45), ([50, 53, 57], 38), ([52, 56, 59], 40), ([57, 60, 64], 45)],
        "melody_a": [
            69, None, 72, 76, 74, None, 72, None,  69, None, 67, None, 69, None, None, None,
            71, None, 74, 76, 79, None, 76, None,  74, None, 71, None, 74, None, None, None,
            72, None, 76, 79, 77, None, 76, 72,    74, None, 72, None, 69, None, None, None,
            74, None, 76, 79, 76, None, 74, 71,    72, None, 69, None, None, None, None, None,
        ],
        "melody_b": [
            76, None, 79, 81, 84, None, 81, 79,    76, None, 72, None, 76, None, None, None,
            79, None, 81, 83, 86, None, 83, 79,    76, None, 74, None, 79, None, None, None,
            81, None, 79, 76, 77, None, 76, 72,    74, None, 76, None, 79, None, None, None,
            81, None, 79, 76, 74, None, 72, 74,    76, None, None, None, 72, None, None, None,
        ],
    },
    "warm": {
        "bpm": 116.0,
        "chords_main": [([53, 57, 60], 41), ([60, 64, 67], 48), ([50, 53, 57], 38), ([58, 62, 65], 46)],
        "chords_mid": [([50, 53, 57], 38), ([58, 62, 65], 46), ([55, 58, 62], 43), ([60, 64, 67], 48)],
        "melody_a": [
            65, None, 69, None, 72, None, 74, None,  72, None, 69, None, 65, None, None, None,
            67, None, 72, None, 76, None, 74, 72,    72, None, 67, None, 72, None, None, None,
            69, None, 72, None, 74, None, 77, 74,    72, None, 69, None, 67, None, None, None,
            70, None, 69, None, 67, None, 65, 67,    69, None, 65, None, None, None, None, None,
        ],
        "melody_b": [
            72, None, 74, 77, 81, None, 77, None,    74, None, 72, None, 69, None, None, None,
            74, None, 76, 79, 81, None, 79, 76,      74, None, 72, None, 76, None, None, None,
            77, None, 74, 72, 74, None, 72, 69,      70, None, 72, None, 74, None, None, None,
            76, None, 74, 72, 70, None, 69, 67,      65, None, None, None, 65, None, None, None,
        ],
    },
}


def load_external_bgm(bgm_path: Path, total_dur: float) -> np.ndarray:
    """Decode any external audio file (.mp3/.wav/.ogg) via FFmpeg, loop/trim to total_dur."""
    n_total = int(total_dur * SR)
    cmd = [
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(bgm_path),
        "-t", f"{total_dur:.3f}",
        "-ac", "1", "-ar", str(SR),
        "-f", "f32le", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    arr = np.frombuffer(proc.stdout, dtype=np.float32).astype(np.float64)
    if len(arr) < n_total:
        arr = np.pad(arr, (0, n_total - len(arr)))
    else:
        arr = arr[:n_total]
    fade = int(0.8 * SR)
    arr[-fade:] *= np.linspace(1.0, 0.0, fade)
    return arr


def synth_bgm(total_dur: float, mood: str = "curious") -> np.ndarray:
    preset = MOOD_PRESETS.get(mood, MOOD_PRESETS["curious"])
    n_total = int(total_dur * SR)
    bgm = np.zeros(n_total, dtype=np.float64)

    bpm = preset["bpm"]
    step_dur = 60.0 / bpm / 4.0
    num_steps = int(total_dur / step_dur) + 1
    rng = np.random.default_rng(7)

    for step in range(num_steps):
        t0 = step * step_dur
        if t0 >= total_dur - 0.15:
            break
        start_i = int(t0 * SR)
        bar = (step // 16) % 4
        in_bar = step % 16
        cycle_step = step % 64

        in_mid = (9.5 <= t0 < 15.0)
        in_heroic = (15.0 <= t0 < 24.5)
        in_outro = (t0 >= total_dur - 3.0)

        chord_notes, bass_root = (preset["chords_mid"] if in_mid else preset["chords_main"])[bar]
        mel_seq = preset["melody_b"] if in_heroic else preset["melody_a"]

        # Ch1: Lead Melody
        note = mel_seq[cycle_step]
        if note is not None and not in_outro:
            dur = step_dur * (2.6 if mel_seq[(cycle_step + 1) % 64] is None else 0.95)
            n = min(n_total - start_i, int(dur * SR))
            if n > 10:
                tt = np.linspace(0, n / SR, n, endpoint=False)
                base_f = midi_to_hz(note)
                vib = base_f * (1.0 + 0.004 * np.sin(2 * np.pi * 5.5 * tt))
                bgm[start_i : start_i + n] += pulse_wave(vib, 0.25) * adsr_env(n, 0.008, 0.06, 0.55, 0.04) * 0.15

        # Ch2: 16th-note Chord Arpeggio
        if not in_outro:
            arp_note = chord_notes[step % 3] + (12 if (in_heroic and step % 6 >= 3) else 0)
            n_arp = min(n_total - start_i, int(step_dur * 0.85 * SR))
            if n_arp > 10:
                f_arp = np.full(n_arp, midi_to_hz(arp_note))
                bgm[start_i : start_i + n_arp] += pulse_wave(f_arp, 0.125) * adsr_env(n_arp, 0.004, 0.04, 0.35, 0.03) * (0.09 if in_heroic else 0.07)

        # Ch3: Warm Triangle Bass
        if in_bar in (0, 3, 6, 8, 10, 14) and not in_outro:
            b_note = bass_root + (12 if in_bar in (6, 14) else (7 if in_bar == 10 else 0))
            n_b = min(n_total - start_i, int(step_dur * 1.75 * SR))
            if n_b > 10:
                f_b = np.full(n_b, midi_to_hz(b_note))
                bgm[start_i : start_i + n_b] += triangle_wave(f_b) * adsr_env(n_b, 0.005, 0.05, 0.80, 0.05) * 0.24

        # Ch4: Retro Percussion
        if not in_outro:
            if in_bar in (0, 8) or (in_heroic and in_bar == 10):
                n_k = min(n_total - start_i, int(0.095 * SR))
                tk = np.linspace(0, n_k / SR, n_k, endpoint=False)
                fk = 155.0 * np.exp(-tk * 26.0) + 42.0
                bgm[start_i : start_i + n_k] += triangle_wave(fk) * np.exp(-tk * 22.0) * 0.30
            if in_bar in (4, 12):
                n_s = min(n_total - start_i, int(0.085 * SR))
                ts = np.linspace(0, n_s / SR, n_s, endpoint=False)
                bgm[start_i : start_i + n_s] += soft_lowpass(rng.uniform(-1.0, 1.0, n_s), 0.5) * np.exp(-ts * 32.0) * 0.14
            if in_bar % 2 == 0:
                n_h = min(n_total - start_i, int(0.032 * SR))
                th = np.linspace(0, n_h / SR, n_h, endpoint=False)
                bgm[start_i : start_i + n_h] += rng.uniform(-1.0, 1.0, n_h) * np.exp(-th * 95.0) * 0.055

    fade_len = int(0.6 * SR)
    bgm[-fade_len:] *= np.linspace(1.0, 0.0, fade_len)
    return soft_lowpass(bgm, 0.35)


def make_sfx(kind: str, duration: float) -> np.ndarray:
    n = max(1, int(duration * SR))
    t = np.linspace(0.0, duration, n, endpoint=False)
    rng = np.random.default_rng(13)

    if kind == "buzz":
        freq = 520.0 + 40.0 * np.sin(2 * np.pi * 18.0 * t)
        env = np.minimum(1.0, t / 0.15) * np.minimum(1.0, (duration - t) / 0.15)
        return soft_lowpass(pulse_wave(freq, 0.25) * 0.14 * env, 0.45)

    if kind == "sting":
        freq = np.linspace(1250.0, 240.0, n)
        return soft_lowpass(pulse_wave(freq, 0.25) * 0.30 * np.exp(-t * 14.0), 0.4)

    if kind == "bonk":
        # Cartoonish retro wooden mallet / impact thud
        freq = 340.0 * np.exp(-t * 14.0) + 55.0
        sig = triangle_wave(freq) * 0.48 * np.exp(-t * 11.0)
        sig += rng.uniform(-1.0, 1.0, n) * np.exp(-t * 40.0) * 0.18
        return soft_lowpass(sig, 0.45)

    if kind == "scrape":
        # Rhythmic friction rubbing / shearing noise
        mod = 0.5 + 0.5 * np.sin(2 * np.pi * 4.5 * t)
        sig = soft_lowpass(rng.uniform(-1.0, 1.0, n), 0.6) * mod * 0.16
        return sig * np.minimum(1.0, t / 0.1) * np.minimum(1.0, (duration - t) / 0.1)

    if kind == "zoom_in":
        freq = np.linspace(260.0, 1040.0, n)
        return soft_lowpass((triangle_wave(freq) * 0.28 + pulse_wave(freq * 0.5, 0.25) * 0.08) * np.sin(np.pi * t / duration), 0.4)

    if kind == "zoom_out":
        freq = np.linspace(980.0, 260.0, n)
        return soft_lowpass((triangle_wave(freq) * 0.28 + pulse_wave(freq * 0.5, 0.25) * 0.08) * np.sin(np.pi * t / duration), 0.4)

    if kind == "typewriter":
        sig = np.zeros(n)
        step, blip_len = int(0.055 * SR), int(0.020 * SR)
        for idx in range(0, n - blip_len, step):
            bt = np.linspace(0, blip_len / SR, blip_len, endpoint=False)
            bf = np.full(blip_len, 1040.0 + ((idx // step) % 3) * 60.0)
            sig[idx : idx + blip_len] += pulse_wave(bf, 0.25) * np.exp(-bt * 95.0) * 0.11
        return soft_lowpass(sig, 0.4)

    if kind == "pump":
        sig = np.zeros(n)
        pulses = max(2, int(duration / 0.34))
        pulse_len = int(0.20 * SR)
        for i in range(pulses):
            start = int(i * (duration / pulses) * SR)
            if start + pulse_len > n:
                break
            pt = np.linspace(0, pulse_len / SR, pulse_len, endpoint=False)
            freq = 330.0 + 460.0 * (pt / (pulse_len / SR)) ** 0.7
            sig[start : start + pulse_len] += triangle_wave(freq) * np.sin(np.pi * pt / (pulse_len / SR)) * 0.26
        return soft_lowpass(sig, 0.35)

    if kind == "swell":
        freq = np.linspace(150.0, 390.0, n) + 14.0 * np.sin(2 * np.pi * 8.0 * t)
        env = np.minimum(1.0, t / 0.25) * np.minimum(1.0, (duration - t) / 0.35)
        return soft_lowpass(triangle_wave(freq) * 0.24 * env, 0.4)

    if kind == "chomp_seq":
        sig = np.zeros(n)
        step, chomp_len = int(0.26 * SR), int(0.13 * SR)
        for i, idx in enumerate(range(0, n - chomp_len, step)):
            ct = np.linspace(0, chomp_len / SR, chomp_len, endpoint=False)
            freq = np.linspace(320.0, 740.0, chomp_len) if i % 2 == 0 else np.linspace(680.0, 280.0, chomp_len)
            sig[idx : idx + chomp_len] += pulse_wave(freq, 0.5) * np.sin(np.pi * ct / (chomp_len / SR)) * 0.18
        return soft_lowpass(sig, 0.45)

    if kind == "drain":
        sig = np.zeros(n)
        step, drop_len = int(0.23 * SR), int(0.14 * SR)
        for i, idx in enumerate(range(0, n - drop_len, step)):
            dt = np.linspace(0, drop_len / SR, drop_len, endpoint=False)
            base = 840.0 - (i % 4) * 55.0
            freq = np.linspace(base, base * 0.48, drop_len)
            sig[idx : idx + drop_len] += triangle_wave(freq) * np.exp(-dt * 12.0) * 0.24
        return soft_lowpass(sig, 0.35)

    if kind == "healed_chime":
        notes = [523.25, 659.25, 783.99, 1046.50]
        sig = np.zeros(n)
        note_dur = min(0.16, duration / (len(notes) + 1.5))
        for i, f in enumerate(notes):
            start = int(i * note_dur * SR)
            length = int((note_dur * (3.6 if i == len(notes) - 1 else 1.3)) * SR)
            end = min(n, start + length)
            nt = np.linspace(0, (end - start) / SR, end - start, endpoint=False)
            freq = np.full(len(nt), f)
            tone = (
                pulse_wave(freq, 0.25) * 0.22
                + triangle_wave(freq * 0.5) * 0.20
                + pulse_wave(freq * 0.75, 0.125) * 0.08
            ) * np.exp(-nt * (2.6 if i == len(notes) - 1 else 6.5))
            sig[start:end] += tone
        return soft_lowpass(sig, 0.4)

    return np.zeros(n)


def synthesize_track(project_dir: Path, output_wav: Path) -> Path:
    sb_path = project_dir / "storyboard.json"
    data = json.loads(sb_path.read_text(encoding="utf-8"))
    total_dur = float(data["total_duration"])
    audio_cfg = data.get("audio", {})
    bgm_mood = audio_cfg.get("bgm_mood", "curious")
    bgm_file = audio_cfg.get("bgm_file")
    bgm_vol = float(audio_cfg.get("bgm_volume", 0.85))
    sfx_vol = float(audio_cfg.get("sfx_volume", 1.0))

    if bgm_file and (project_dir / bgm_file).exists():
        print(f"[AUDIO] Loading external BGM: {bgm_file}")
        bgm = load_external_bgm(project_dir / bgm_file, total_dur) * bgm_vol
    else:
        print(f"[AUDIO] Synthesizing 5-channel 8-bit BGM (mood={bgm_mood})")
        bgm = synth_bgm(total_dur, mood=bgm_mood) * bgm_vol

    sfx_bus = np.zeros_like(bgm)
    for ev in data.get("sfx_events", []):
        start_idx = int(float(ev["time"]) * SR)
        sfx = make_sfx(ev["type"], float(ev["duration"])) * sfx_vol
        end_idx = min(len(sfx_bus), start_idx + len(sfx))
        if start_idx < len(sfx_bus):
            sfx_bus[start_idx:end_idx] += sfx[: end_idx - start_idx]

    # Subtle auto-ducking of BGM whenever SFX energy is active
    sfx_env = np.minimum(1.0, np.abs(sfx_bus) * 3.0)
    duck = 1.0 - 0.22 * sfx_env
    mix = bgm * duck + sfx_bus

    mix = np.tanh(mix * 1.12)
    peak = np.max(np.abs(mix))
    if peak > 0.90:
        mix = mix / peak * 0.90

    pcm = (mix * 32767.0).astype(np.int16)
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return output_wav


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True, help="Path to project directory containing storyboard.json")
    args = parser.parse_args()
    proj = Path(args.project).resolve()
    out = synthesize_track(proj, proj / "build" / "sfx.wav")
    print(f"Wrote audio track: {out}")
