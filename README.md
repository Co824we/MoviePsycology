# Storyprint

**Discover who you are through the stories you love.**

Storyprint is a Streamlit MVP that creates a ranked personal film collection through head-to-head comparisons. Optional explanations are analyzed to generate a lightweight narrative profile of the values and storytelling qualities that resonate with the user.

## Features

- Binary-search insertion ranking
- Support for grouped films
- Editable ranked collection
- Honorable mentions and "just outside" entry
- Reflection capture after each comparison
- Theme-based personal Storyprint
- JSON export
- Donald's 2026 film collection included as starter data

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Create a new GitHub repository.
2. Upload the contents of this folder to the repository root.
3. Sign in to Streamlit Community Cloud.
4. Choose **Create app** and select the GitHub repository.
5. Set the entrypoint to `app.py`.
6. Deploy.

No secrets or external database are required for this MVP.

## Current persistence model

Collections live in Streamlit Session State and persist only during the user's active browser session. The Export page lets users download their work as JSON.

A production version should add authentication and durable storage, such as Supabase or PostgreSQL.

## Suggested next iterations

1. Import an exported collection
2. Durable accounts and saved collections
3. Film autocomplete via a licensed metadata API
4. Shareable public profile pages
5. PDF and social-card exports
6. More nuanced profile scoring
7. Friend/partner collection comparison
