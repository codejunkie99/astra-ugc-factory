# Astra UGC Factory

Write a creator ad in Codex, record or import takes, then test three openings against two endings. The editor keeps the demonstration, proof and payoff together across six vertical cuts.

![Astra UGC Factory showing three selectable openings and a vertical film monitor](docs/dashboard.png)

[Download the studio and demo](https://github.com/codejunkie99/astra-ugc-factory/releases/latest) · [Mobile layout](docs/mobile.png) · [Five reference projects](docs/REFERENCES.md) · [Astra Motion Studio](https://github.com/codejunkie99/astra-motion-studio)

## Start locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and [FFmpeg](https://ffmpeg.org/download.html) including ffprobe, libx264 and AAC. On macOS with Homebrew, run `brew install uv ffmpeg`. The first launch uses uv to provision Python 3.12 and the locked dependencies.

```sh
git clone https://github.com/codejunkie99/astra-ugc-factory.git
cd astra-ugc-factory
./start --open
```

If you downloaded the release, extract it first and run `sh start --open` inside the folder. On Windows, use `uv run --frozen --python 3.12 python -m studio --open`. The studio listens at [127.0.0.1:7823](http://127.0.0.1:7823). Use `./start --port 7824` to pick another port. Stop with Ctrl+C.

## Try the example

**The circle trick** is a screen-based creator ad for Astra Motion. The animation was recomposed for portrait. It has an original instrumental score, burned captions and no spoken testimonial. Choose A, B or C to play a different finished cut. Click a thumbnail below the player to inspect an individual take. Click it again to return to the full export.

| Opening | Viewing copy | Frames |
| --- | --- | --- |
| A · This started as one circle. | [14.5s MP4](sample/exports/fadde68a9caea50f7b6a/ad.mp4) | [Contact sheet](sample/exports/fadde68a9caea50f7b6a/frames.jpg) |
| B · Guess how many rings. | [14.5s MP4](sample/exports/110bd62f59a04379233e/ad.mp4) | [Contact sheet](sample/exports/110bd62f59a04379233e/frames.jpg) |
| C · That twist is a tiny rotation. | [14.5s MP4](sample/exports/71e2fa1d46055597211d/ad.mp4) | [Contact sheet](sample/exports/71e2fa1d46055597211d/frames.jpg) |

Select **Export → All six combinations** to render the second ending too. In **Exports**, use **Compare cuts** to inspect both edits, their colors and the measured difference over time. Real campaign counts are entered manually for each export. No performance numbers are seeded.

## Make a campaign

1. Choose **New campaign**. Add a product, intended audience, a concrete fact you can show, an action, continuity notes and any disclosure. Save the brief.
2. Use **References** to study a permitted video or photo. A video gets a six-frame contact sheet, motion peaks and quiet intervals for up to the first minute. A pasted URL is a note. Reference media cannot be assigned as footage.
3. In **Script**, write eight modular beats or choose **Draft with Astra**. You can review the new lines and camera directions before replacing them. **Shot list** gives the creator a plain-text shooting plan.
4. In **Takes**, record with a consenting presenter or import original footage, photos, music and narration. Each file can be up to 256 MiB. Clips can be 0.5 seconds to 30 minutes. MP4 with H.264 and AAC is a good choice for in-browser playback. Camera permission is optional. Recording stops after 100 seconds.
5. Edit any shot. Set the in point, duration and framing. Trim quiet edges on clips with detected pauses. Keep a take’s sound or mute it. A missing take with a written line becomes an intentional type card. A completely empty beat blocks the requested cut.
6. In **Mix & captions**, set the caption position and style. A full voice track replaces production sound and must be within 0.35 seconds of the cut. Music loops under the edit. One caption is timed to each beat. Split speech across beats if necessary.
7. Export 720 × 1280 or 1080 × 1920 at 30 fps. The ZIP contains the MP4, SRT, edit decisions, shoot list, proof frames, poster and checks. Verify the actual words, permissions, product behavior and legibility before use. No posting is performed.

## Use with GPT-6.3 Astra

Manual editing and rendering work offline after setup. For automatic drafts, install and sign in to the [Codex CLI](https://developers.openai.com/codex/cli/) with access to `gpt-6.3-astra`. **Generate script** invokes [Codex in non-interactive mode](https://developers.openai.com/codex/noninteractive/) in a temporary read-only workspace. It sends the saved brief, shot lengths and up to eight reference notes with measurements. An unchecked opt-in allows up to three contact sheets. Codex usage applies. No fallback model is configured.

Alternatively, use **Copy brief**, paste it into an Astra session and return the JSON through **Review pasted draft**. To direct the workspace from the current Codex session, open this repository, select GPT-6.3 Astra and use one of the four project skills.

| Skill | Job |
| --- | --- |
| [`$astra-ugc`](.agents/skills/astra-ugc/SKILL.md) | Start a campaign, write variants and deliver local cuts. |
| [`$astra-ad-study`](.agents/skills/astra-ad-study/SKILL.md) | Inspect a source and separate observations from assumptions. |
| [`$astra-shoot`](.agents/skills/astra-shoot/SKILL.md) | Plan original camera direction, product continuity and recording. |
| [`$astra-cut`](.agents/skills/astra-cut/SKILL.md) | Trim, mix, render and compare. |

> $astra-ugc Create a campaign for the compact reading lamp in my two clips. Show how the hinge changes the light. Write three openings, hold the demonstration constant, and render A1 and B1. No invented endorsements.

The same local API is available from the included Python client. With the studio running, try the sample campaign.

```sh
CLIENT=.agents/skills/astra-ugc/scripts/campaign.py
python3 "$CLIENT" list
python3 "$CLIENT" shoot studio
python3 "$CLIENT" render studio A1 B1 C1 A2 B2 C2
python3 "$CLIENT" compare studio fadde68a9caea50f7b6a 110bd62f59a04379233e
```

## Files, checks and credits

Your local working copies, imported media and exports are under `.appdata/`. Back up that folder with the studio stopped. The untouched example in `sample/` is copied on first run. Keep this single-user development server on loopback. Do not expose it to a network. There is no sign-in wall, live ad scraper, remote media generator, automatic speech transcription or social publishing integration.

Run `uv run --frozen --python 3.12 python -m unittest discover -s tests -v` for the API and real FFmpeg tests. For the optional DOM tests, use Node 20+ and run `npm ci --ignore-scripts && npm test` in `tests/web`. The drafting test substitutes a CLI fixture. It cannot verify account access.

The sample uses the original Astra Motion starter and score. To recompose it from a sibling checkout, run these commands once with new output directories. This optional build requires Node 20+, npm, python3 and FFmpeg.

```sh
SRC=../astra-motion-studio/.agents/skills/astra-motion/assets/starter
uv run --frozen python tools/portrait.py "$SRC" work/portrait
uv run --frozen python -m tools.make_sample work/portrait/out/Astra-Motion/Astra-Motion.mp4 work/new-sample ../astra-motion-studio/films/Astra-Motion/Astra-Motion.mp4
```

[Manrope](studio/static/fonts/OFL-Manrope.txt) and [IBM Plex Mono](studio/static/fonts/OFL-PlexMono.txt) are bundled with their OFL notices. The implementation is independent of [Machina’s UGC Studio](https://github.com/machina-exm/machinas-ugc-studio). See the [research notes](docs/REFERENCES.md) for source links, what was adapted conceptually and the limits of the comparison.
