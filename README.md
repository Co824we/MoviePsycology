# Storyprint — Guided Streamlit MVP

Storyprint is a guided self-discovery app built around the films that matter most to a user.

## What changed from the first prototype

This version treats ranking as the mechanism rather than the product.

The user experience is:

1. Choose 8–15 personally meaningful films.
2. Rank them through a small number of head-to-head comparisons.
3. Optionally explain what gives each winner the edge.
4. Receive an early Storyprint insight after five comparisons.
5. Complete the ranking and receive a psychological narrative, theme profile, and export.

Donald's Top 20 is included only as a finished example.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy to Streamlit Community Cloud

1. Create a GitHub repository.
2. Upload the contents of this folder to the repository root.
3. In Streamlit Community Cloud, create an app from that repository.
4. Use `app.py` as the entrypoint.
5. Deploy.

## MVP limitations

- Session-state persistence only
- No user accounts
- No external movie database
- Profile generation is rules-based rather than model-generated
- Export is JSON only

## Best next build

Add persistent accounts, film autocomplete, richer narrative generation, shareable public profiles, and PDF/social-card export.
