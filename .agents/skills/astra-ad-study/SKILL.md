---
name: astra-ad-study
description: Study a permitted ad clip or reference board for hook timing, framing, product proof, silence and cut rhythm. Use when analyzing inspiration before writing a new vertical ad.
---

# Astra Ad Study

Use GPT-6.3 Astra and the client shipped beside this skill in astra-ugc/scripts/campaign.py. Start the studio first. Pass --reference on every study upload.

    python3 .agents/skills/astra-ugc/scripts/campaign.py upload KEY clip.mp4 --reference

Read the returned asset ID and review .appdata/KEY/media/ID-study.jpg. Inspect the actual frames around reported peaks. The six-frame sheet samples at most 60 seconds. Motion peaks are changes in brightness at 4 samples per second. They can be a flash or a pan. Quiet intervals can be intentional. Listen when possible or use an authorized transcript. Mark unavailable speech as unknown.

Write a short record of the first image, the viewer's question, time to product, time to proof and the final action. For each observation give a timestamp, the physical change and what remains in the frame. Separate direct evidence from your explanation. Ask what a different product could show with the same rhythm. Offer three original shots using different staging. Avoid borrowing likeness, dialogue and branding.

Save notes under References. For a JSON patch, retrieve the current references list first and preserve all entries. Only links and notes are stored for a pasted URL. Do not claim to have watched a URL without accessible media or infer conversions from view counts.
