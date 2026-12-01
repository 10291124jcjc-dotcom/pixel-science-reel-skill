# Storyboard JSON Schema (`storyboard.json`)

Every project folder contains a `storyboard.json` that drives both `scripts/engine.py` and `scripts/audio_synth.py`.

## Full Example & Field Reference

```json
{
  "topic": "Mosquito Bite",
  "slug": "mosquito_bite",
  "mechanism": "puncture",
  "caption": "How Mosquito Bites Work #animation #science #medical #8bit #mosquito",
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "total_duration": 28.0,
  "audio": {
    "bgm_mood": "curious",
    "bgm_file": null,
    "bgm_volume": 0.72,
    "sfx_volume": 1.0
  },
  "assets": {
    "macro_clean": "frames/macro_clean.png",
    "micro_clean": "frames/micro_clean.png",
    "macro_clip": "clips/shot_01.mp4",
    "healed_clip": "clips/shot_06.mp4"
  },
  "macro_config": {
    "target_xy": [148, 294],
    "actor": "mosquito",
    "bump_color": [224, 72, 68],
    "bump_max_radius": 11,
    "zoom_target_norm": [0.58, 0.61]
  },
  "micro_config": {
    "capillary_y_base": 294.0,
    "epidermis_y": 142,
    "lymph_x": 233,
    "particle_color_outer": [116, 214, 34],
    "particle_color_inner": [198, 255, 86],
    "swell_amp": 22.0,
    "swell_redness": 1.0,
    "macrophage_count": 4,
    "nerve_xy": [48, 232]
  },
  "hud_events": [
    { "start": 1.4, "end": 4.0, "icon": "FF", "text": "5 MIN" },
    { "start": 4.2, "end": 9.4, "icon": "PLAY", "text": "SLOW" },
    { "start": 9.6, "end": 14.9, "icon": "FF", "text": "10 MIN" },
    { "start": 15.1, "end": 20.4, "icon": "FF", "text": "12 HR" },
    { "start": 20.6, "end": 24.4, "icon": "FF", "text": "DAY 2" }
  ],
  "callouts": [
    {
      "start": 4.5,
      "end": 6.9,
      "text": "PROBOSCIS PIERCES VESSEL",
      "anchor": [0.50, 0.42],
      "label_pos": [0.08, 0.16],
      "type_speed": 28
    }
  ],
  "sfx_events": [
    { "time": 0.2, "type": "buzz", "duration": 1.2 },
    { "time": 1.3, "type": "sting", "duration": 0.25 },
    { "time": 3.8, "type": "zoom_in", "duration": 0.45 },
    { "time": 5.2, "type": "pump", "duration": 2.4 },
    { "time": 9.6, "type": "swell", "duration": 1.8 },
    { "time": 15.2, "type": "chomp_seq", "duration": 4.2 },
    { "time": 20.7, "type": "drain", "duration": 3.0 },
    { "time": 24.1, "type": "zoom_out", "duration": 0.45 },
    { "time": 25.3, "type": "healed_chime", "duration": 1.5 }
  ]
}
```

## Supported Values
- **`mechanism`**:
  - `puncture`: Needle/proboscis/stinger/splinter plunges from top void, injects particles, retracts; swelling dome rises; macrophages chomp particles; lymph drains fluid.
  - `impact`: Blunt object compresses epidermis downward with impact flash, ruptures capillary releasing dark-red pooled blood cells (hematoma), dome bulges upward, macrophages clear pooled blood, lymph drains fluid.
  - `friction`: Horizontal rubbing bar slides across epidermis with friction sparks, shears epidermis upward into a translucent yellow fluid-filled blister dome, macrophages clear debris, fluid reabsorbs.
  - `internal`: Deep capillary/muscle spasm pulses with lactic/fluid buildup, swelling/tightness peaks, macrophages + fresh blood flow restore calm tissue.
- **`macro_config.actor`**: `mosquito` | `bee` | `mallet` | `splinter` | `shoe_rub` | `none`
- **`audio.bgm_mood`**: `curious` (C major 126 BPM playful lab) | `tense` (A minor 132 BPM urgent pulse) | `warm` (F major 116 BPM cozy retro)
- **`sfx_events[].type`**: `buzz`, `sting`, `bonk`, `scrape`, `zoom_in`, `zoom_out`, `typewriter`, `pump`, `swell`, `chomp_seq`, `drain`, `healed_chime`

## Callout Anti-Overlap Rule
Always **stagger callout time windows** (e.g. `4.5–6.9s` then `7.0–9.4s`) when two labels sit near the same horizontal region, and keep `label_pos[1]` inside the solid black top void (`0.14–0.18`) for micro shots so leader lines never cross over text!
