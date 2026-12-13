---
name: astra-cut
description: Edit and compare Astra UGC Factory variants, set trim points, mix speech and music, export MP4 and SRT, and compare observed campaign results.
---

# Astra Cut Review

Use GPT-6.3 Astra with the adjacent client in astra-ugc/scripts/campaign.py. Read the current project with get KEY. Preserve approvals and the untouched versions. Check natural breathing room, cut on completed motion and measure quiet edges before changing start and seconds. Do not chop a word to meet a target duration.

Use style paper, ink, clean, sun or off and position upper, center or lower. Use music for a background track ID and bed for gain between 0 and 100. A voice track replaces the camera audio and must fit the full edit within 0.35 seconds. Verify that every caption matches the actual take and any disclosure stays legible.

    python3 .agents/skills/astra-ugc/scripts/campaign.py render KEY A1 B1 --width 1080
    python3 .agents/skills/astra-ugc/scripts/campaign.py compare KEY FIRST_ID SECOND_ID

Read each report. Look at the first, last and neighboring cut frames. Compare faces, hands, copy, label orientation and the first audible syllable. Review the five-frame proof and decoded video. Show differences in timing, shot selection, caption settings and sampled luminance separately. A null mean means the samples did not align. Pixel similarity alone cannot establish that ads convey the same message.

Return the local file paths. Log only observed counts for a specific export. State the denominator and audience. Do not infer a winner from a small sample, mismatched traffic or invented metrics.
