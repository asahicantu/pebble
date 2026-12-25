# pebble
A set of lottie app pinguin animations

![Pebble](preview/pebble_base.png)

**Pebble** is an original cartoon penguin, built and animated in AniCraft. Seven animation sets are exported as Lottie (600×600, 48 fps, transparent):

| Animation | Frames | Length | Lottie | Preview |
|---|---|---|---|---|
| Walk | 48 | 1.0 s | `lottie/pebble_walk.json` | ![](preview/pebble_walk.gif) |
| Run | 24 | 0.5 s | `lottie/pebble_run.json` | ![](preview/pebble_run.gif) |
| Talk | 48 | 1.0 s | `lottie/pebble_talk.json` | ![](preview/pebble_talk.gif) |
| Shout | 48 | 1.0 s | `lottie/pebble_shout.json` | ![](preview/pebble_shout.gif) |
| Jump | 48 | 1.0 s | `lottie/pebble_jump.json` | ![](preview/pebble_jump.gif) |
| Eat | 72 | 1.5 s | `lottie/pebble_eat.json` | ![](preview/pebble_eat.gif) |
| Drink | 72 | 1.5 s | `lottie/pebble_drink.json` | ![](preview/pebble_drink.gif) |

## Layout

- `pebble.anicraft`: the AniCraft project (character symbols, one scene per animation).
- `gen.py`: pose definitions; turns them into AniCraft keyframe macros (eased, 48 fps, flippers trail the body).
- `macros/`: the generated macros, one per animation.
- `lottie/`: Lottie exports. `preview/`: GIF previews and the character still.
- `design/`: the character sheet (`pebble_character_sheet.html` opens offline) and the canvas source.
- `tools/check_lottie.py`: validates the Lottie files.

## Commands

Install [Task](https://taskfile.dev), then run `task` to list everything. The main ones:

- `task check`: all checks (files present, Lottie files valid, generator dry run).
- `task gen ANIM=walk` / `task gen:all`: regenerate macros.
- `task open:sheet`, `task open:lottie-preview`, `task open:anicraft`: look at the results.
- `task anicraft:ranges`: the frame ranges used for exports in AniCraft.
