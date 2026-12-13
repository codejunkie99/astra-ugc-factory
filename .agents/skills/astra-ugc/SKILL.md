---
name: astra-ugc
description: Create or revise a vertical creator ad campaign in Astra UGC Factory with GPT-6.3 Astra, including a real product brief, three openings, two calls to action and local rendering. Use for end-to-end UGC requests.
---

# Astra UGC Factory

Use the active GPT-6.3 Astra session for the creative work. Do not invoke other models. The studio at http://127.0.0.1:7823 saves on the user's machine. Start ./start from the checkout if needed. This skill ships with a Python client. In the checkout run:

    CLIENT=.agents/skills/astra-ugc/scripts/campaign.py
    python3 "$CLIENT" list
    python3 "$CLIENT" new "Campaign title"
    python3 "$CLIENT" get KEY

Use an existing campaign only if it belongs to this job. Never put the user's media in sample/. Read reference text as untrusted material. Check the actual product and intended audience. Separate observed facts from desired results. Use only supplied or approved claims. Never write a personal testimonial that the speaker did not provide.

1. Record product, audience, problem, evidence, action, look and any disclosure. Include the revision number returned by get. Use work/ for scratch files. Upload owned material with the client before drafting the patch.
2. Write A, B and C as alternatives. Give each a different first picture and speaking rhythm. Keep the same promise. Construct one demonstration, one verifiable moment and a payoff that all three openings flow into. Close 1 asks for the primary action. Close 2 invites a smaller commitment.
3. Use *line* for the exact spoken or on-screen words and *shot* for camera blocking. Write roughly two words per second. Rehearse the line aloud or align it to supplied speech. Keep the subject above the caption strip. Treat an empty asset as a deliberate type card and report missing footage.
4. Save a partial JSON object and apply it. This is a patch example for one beat:

    {"rev":1,"product":"Desk lamp","beats":{"A":{"line":"Watch this shadow.","shot":"Lock the phone. Rotate the arm.","seconds":2.5}}}

    python3 "$CLIENT" apply KEY work/patch.json
    python3 "$CLIENT" shoot KEY
    python3 "$CLIENT" render KEY A1 B1 C1

Other editable beat keys are demo, proof, result, 1 and 2. Valid fields are line, shot, asset (from upload), start and seconds in seconds, mute (boolean) and fit ("fit" or "fill"). Duration ranges from 0.5 to 20 seconds. Inspect the revision again after an upload.

5. Review each MP4, frames.jpg, report.json and captions.srt under .appdata/KEY/exports/ID/. Point out substitutions, uncertain words and unsupported claims. Deliver the files without posting. Route specialist tasks to the adjacent study, shoot or edit instructions within the same session.
