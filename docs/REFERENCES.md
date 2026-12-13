# What we borrowed from five production workflows

This was a source review of the upstream repositories. I inspected their documentation, skill entries and selected implementation files. I ran the new studio and its own tests. I did not run a paid provider job or reproduce the upstream demos.

## Machina’s UGC Studio

The [studio overview](https://github.com/machina-exm/machinas-ugc-studio/tree/833432c482de050abb2893d619319767e9c3bbab) separates reference analysis, presenter direction, writing and editing. Its [research scoring](https://github.com/machina-exm/machinas-ugc-studio/blob/833432c482de050abb2893d619319767e9c3bbab/src/lib/studio/research/score.ts) combines engagement, reach and timing. An unusually popular post can be useful inspiration. It does not establish that anybody bought a product.

The [media provider](https://github.com/machina-exm/machinas-ugc-studio/blob/833432c482de050abb2893d619319767e9c3bbab/src/lib/studio/providers/vidlab.ts) quotes a job before creating it. Its [montage pipeline](https://github.com/machina-exm/machinas-ugc-studio/blob/833432c482de050abb2893d619319767e9c3bbab/src/lib/studio/montage/montage.py) aligns speech, cuts clips, adds browser overlays and encodes the result.

**Our decision** — Keep one campaign record, separate inspiration from shootable media and use explicit model calls. Astra drafts a proposed script. The operator approves edits and can replace each take. The timeline is timed by shot. The editor makes six combinations from three openings, three shared beats and two endings. It can use a camera, local clips, photos and type cards. It does not scrape platforms, clone a voice, create synthetic actors or charge a media API.

## The four visual computing references

| Source reviewed | Design worth keeping | What shipped here |
| --- | --- | --- |
| [Video to Physics](https://github.com/gokayfem/video-to-physics/blob/e2f78b7884a03116ff73a038ad6b87aaa382be50/skills/video-to-physics/SKILL.md) | Measure observable behavior and check a reconstruction with independent evidence. In a product shot, inspect the actual point of contact. | The shoot skill asks for contact, travel and release. An independent decode checks each export and a separate comparison measures picture differences. There is no physics solver. |
| [Video to Blender](https://github.com/gokayfem/video-to-blender/blob/bfeca3ff77d1468f3f9c6a801342cb6286e3f6b1/skills/procedural-blender-nodes/SKILL.md) | Keep the camera and scene editable when changing the output format. | The [portrait build](../tools/portrait.py) recomposes the original Astra Motion geometry around its moving center. It removes horizontal type and reserves a caption area. The studio exports a per-shot edit list. It does not make Blender projects. |
| [Shader Skills](https://github.com/gokayfem/shader-skills/blob/b57fd269565ac76c9a53acea7cf9fced1c74ba43/skills/shader-art-coding/SKILL.md) | Isolate the visual effect and check what it looks like at the delivery size. | The sample has a procedural ring study, editable caption treatments, proof frames and two poster palettes. Color swatches come from the encoded poster and can include caption colors. There is no GLSL runtime in this build. |
| [Video to Game](https://github.com/lovisdotio/video-to-game/blob/d1a24fd8a47576ec4b3c36388b30deda0631def9/skills/video-to-game/SKILL.md) | Turn reference frames into a specific plan, exercise the result and inspect the two recordings together. | A contact sheet, motion peaks and quiet intervals support the plan. Compare cuts puts two finished exports side by side for playback and reports measured change per beat. No game assets or generation service are required. |

These are design references. The application, campaign client and four skills were written for this project. No third-party shader packs, 3D models or game assets are bundled.

## A check you can reproduce

In the included campaign, choose **Exports → Compare cuts**. Select A1 and B1. The first two seconds should show two different ways of introducing the same rings. Both cuts then show the same demonstration, proof and payoff before the same close.

The comparison reads the exported shot decisions and separately decodes video at five samples a second. At each matching point it reduces the image to 36 × 64 luminance pixels and calculates the average absolute difference on a 0–255 scale. Unequal timing or a different sampling phase leaves the number blank.

| Beat | Mean difference for A1 and B1 on Linux with FFmpeg 5.1.9 |
| --- | ---: |
| Opening | 190.092 |
| Demonstration | 0.022 |
| Proof | 0.000 |
| Payoff | 0.000 |
| Close | 0.000 |

On macOS the same files produced 191.506 for the opening and 0.011 for the demonstration. Decoder and scaler differences can shift these numbers. The bright and dark opening backgrounds account for much of the difference. A small residual after the cut can come from compression. These are visual measurements. They tell us nothing about click-through, watch time or sales.

For an actual test, hold audience, delivery window, spend and attribution definitions steady. Record counts for each export separately. Avoid choosing a winner when exposure or samples do not support a conclusion.
