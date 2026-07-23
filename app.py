from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import streamlit as st

APP_NAME = "Storyprint"
DATA_DIR = Path(__file__).parent / "data"
STARTER_FILE = DATA_DIR / "starter_collection.json"

st.set_page_config(
    page_title="Storyprint",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
.block-container {max-width: 1080px; padding-top: 2rem; padding-bottom: 4rem;}
.hero {
    padding: 2.2rem 2.4rem;
    border-radius: 22px;
    background: linear-gradient(135deg, #171717 0%, #313131 100%);
    color: white;
    margin-bottom: 1.5rem;
}
.hero h1 {font-size: 3rem; margin: 0 0 .35rem 0;}
.hero p {font-size: 1.1rem; opacity: .85; max-width: 760px;}
.film-card {
    border: 1px solid rgba(120,120,120,.28);
    border-radius: 18px;
    padding: 1.1rem 1.2rem;
    margin-bottom: .7rem;
}
.rank {
    font-size: 1.45rem;
    font-weight: 750;
    min-width: 3rem;
}
.muted {opacity: .68;}
.profile-card {
    border-left: 5px solid #666;
    background: rgba(127,127,127,.08);
    border-radius: 10px;
    padding: 1rem 1.2rem;
    margin: .75rem 0;
}
.smallcaps {letter-spacing: .12em; text-transform: uppercase; font-size: .75rem; opacity: .65;}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def load_starter() -> dict[str, Any]:
    return json.loads(STARTER_FILE.read_text(encoding="utf-8"))


def initialize_state() -> None:
    starter = load_starter()
    defaults = {
        "collection": starter["top_20"],
        "honorable_mentions": starter["honorable_mentions"],
        "outside": starter["just_outside"],
        "candidate": "",
        "candidate_note": "",
        "low": 0,
        "high": 0,
        "placing": False,
        "comparison_count": 0,
        "reasons": [],
        "last_result": "",
        "profile_name": "Your",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_placement() -> None:
    st.session_state.placing = False
    st.session_state.candidate = ""
    st.session_state.candidate_note = ""
    st.session_state.low = 0
    st.session_state.high = 0
    st.session_state.comparison_count = 0


def begin_placement(candidate: str, note: str) -> None:
    candidate = candidate.strip()
    if not candidate:
        st.warning("Enter a film or grouped film first.")
        return
    if candidate.lower() in {x["title"].lower() for x in st.session_state.collection}:
        st.warning("That entry is already in the ranked collection.")
        return
    st.session_state.candidate = candidate
    st.session_state.candidate_note = note.strip()
    st.session_state.low = 0
    st.session_state.high = len(st.session_state.collection)
    st.session_state.comparison_count = 0
    st.session_state.placing = True
    st.session_state.last_result = ""
    st.rerun()


def current_midpoint() -> int:
    return (st.session_state.low + st.session_state.high) // 2


def record_reason(winner: str, loser: str, reason: str) -> None:
    if reason.strip():
        st.session_state.reasons.append(
            {"winner": winner, "loser": loser, "reason": reason.strip()}
        )


def resolve_comparison(candidate_wins: bool, reason: str) -> None:
    mid = current_midpoint()
    incumbent = st.session_state.collection[mid]["title"]
    candidate = st.session_state.candidate

    if candidate_wins:
        record_reason(candidate, incumbent, reason)
        st.session_state.high = mid
    else:
        record_reason(incumbent, candidate, reason)
        st.session_state.low = mid + 1

    st.session_state.comparison_count += 1

    if st.session_state.low >= st.session_state.high:
        position = st.session_state.low
        st.session_state.collection.insert(
            position,
            {
                "title": candidate,
                "note": st.session_state.candidate_note,
            },
        )
        st.session_state.last_result = (
            f"Placed **{candidate}** at #{position + 1} "
            f"after {st.session_state.comparison_count} comparison"
            f"{'s' if st.session_state.comparison_count != 1 else ''}."
        )
        reset_placement()
    st.rerun()


def move_entry(index: int, direction: int) -> None:
    new_index = index + direction
    if 0 <= new_index < len(st.session_state.collection):
        items = st.session_state.collection
        items[index], items[new_index] = items[new_index], items[index]
        st.rerun()


def remove_entry(index: int) -> None:
    removed = st.session_state.collection.pop(index)
    st.session_state.honorable_mentions.append(removed["title"])
    st.rerun()


def profile_metrics() -> dict[str, int]:
    categories = {
        "Hope & resilience": ["hope", "resilience", "persever", "surviv", "redemption"],
        "Love & connection": ["love", "romance", "relationship", "heart", "human"],
        "Leadership & duty": ["leadership", "duty", "sacrifice", "team", "competence"],
        "Character & growth": ["character", "arc", "coming-of-age", "growth", "identity"],
        "Craft & achievement": ["cinematic", "storytelling", "performance", "world-building", "brilliant"],
    }
    scores = {k: 0 for k in categories}
    corpus = " ".join(x.get("reason", "") for x in st.session_state.reasons).lower()
    corpus += " " + " ".join(x.get("note", "") for x in st.session_state.collection).lower()
    for category, keywords in categories.items():
        scores[category] = sum(corpus.count(keyword) for keyword in keywords)
    if not any(scores.values()):
        scores = {
            "Hope & resilience": 5,
            "Love & connection": 4,
            "Leadership & duty": 5,
            "Character & growth": 4,
            "Craft & achievement": 3,
        }
    return scores


def profile_narrative() -> str:
    scores = profile_metrics()
    ordered = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    primary, secondary = ordered[0][0], ordered[1][0]

    openings = {
        "Hope & resilience": "You return to stories that insist hope remains meaningful under pressure.",
        "Love & connection": "You respond most strongly when love changes the direction of a life.",
        "Leadership & duty": "You admire characters who accept responsibility and lead through service.",
        "Character & growth": "You value transformation: people becoming more fully themselves through adversity.",
        "Craft & achievement": "You are moved by filmmaking in which ambition, execution, and emotional purpose align.",
    }
    secondaries = {
        "Hope & resilience": "You also prize endurance, redemption, and the refusal to surrender one's inner life.",
        "Love & connection": "Relationships matter because they reveal character rather than merely decorate the plot.",
        "Leadership & duty": "Competence, teamwork, sacrifice, and moral courage repeatedly earn your respect.",
        "Character & growth": "Clear arcs and earned endings matter more to you than novelty alone.",
        "Craft & achievement": "Scale earns a place only when it serves story and emotional resonance.",
    }
    return f"{openings[primary]} {secondaries[secondary]} Your collection suggests that character matters, choices carry moral weight, and meaningful endings do not have to be easy or conventionally happy."


def export_payload() -> str:
    payload = {
        "app": APP_NAME,
        "profile_name": st.session_state.profile_name,
        "ranked_collection": st.session_state.collection,
        "just_outside": st.session_state.outside,
        "honorable_mentions": st.session_state.honorable_mentions,
        "comparison_reasons": st.session_state.reasons,
        "profile": profile_narrative(),
        "profile_metrics": profile_metrics(),
    }
    return json.dumps(payload, indent=2)


initialize_state()

with st.sidebar:
    st.markdown("## 🎬 Storyprint")
    page = st.radio(
        "Navigate",
        ["Home", "Rank a film", "Collection", "Profile", "Export"],
        label_visibility="collapsed",
    )
    st.divider()
    st.session_state.profile_name = st.text_input(
        "Collection owner",
        value=st.session_state.profile_name,
        help="Used in the profile heading.",
    )
    if st.button("Restore Donald's starter list", use_container_width=True):
        starter = load_starter()
        st.session_state.collection = starter["top_20"]
        st.session_state.honorable_mentions = starter["honorable_mentions"]
        st.session_state.outside = starter["just_outside"]
        st.session_state.reasons = []
        reset_placement()
        st.rerun()

if page == "Home":
    st.markdown(
        """
        <div class="hero">
          <div class="smallcaps">Your stories. Your values. Your storyprint.</div>
          <h1>Discover yourself through the films you love.</h1>
          <p>Build a definitive collection with simple head-to-head choices.
          Storyprint turns the reasons behind those choices into a portrait of
          the values, emotions, and kinds of stories that move you.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Ranked entries", len(st.session_state.collection))
    c2.metric("Honorable mentions", len(st.session_state.honorable_mentions))
    c3.metric("Recorded reasons", len(st.session_state.reasons))

    st.markdown("### How it works")
    st.write(
        "**1. Add a challenger.** Enter a film—or a meaningful group of films.  \n"
        "**2. Choose head-to-head.** The app finds its position with a small number of comparisons.  \n"
        "**3. Explain the edge.** Optional reflections become the raw material for your profile.  \n"
        "**4. Reveal your Storyprint.** See the themes that unite your personal canon."
    )
    st.info("Start on **Rank a film** to challenge the current collection.")

elif page == "Rank a film":
    st.title("Rank a film")

    if st.session_state.last_result:
        st.success(st.session_state.last_result)

    if not st.session_state.placing:
        with st.form("candidate_form"):
            candidate = st.text_input(
                "Film or grouped entry",
                placeholder="Example: Dune: Part One / Part Two",
            )
            note = st.text_area(
                "Why might it belong? (optional)",
                placeholder="Scale, emotional resonance, performances, love story…",
                height=90,
            )
            submitted = st.form_submit_button("Begin ranking", use_container_width=True)
        if submitted:
            begin_placement(candidate, note)
    else:
        mid = current_midpoint()
        incumbent = st.session_state.collection[mid]["title"]
        candidate = st.session_state.candidate

        st.caption(
            f"Comparison {st.session_state.comparison_count + 1} · "
            f"searching positions {st.session_state.low + 1}–{st.session_state.high + 1}"
        )
        st.subheader("Which belongs higher in your collection?")
        left, right = st.columns(2)
        with left:
            st.markdown(f'<div class="film-card"><h3>{candidate}</h3><p class="muted">Challenger</p></div>', unsafe_allow_html=True)
        with right:
            st.markdown(f'<div class="film-card"><h3>{incumbent}</h3><p class="muted">Current #{mid + 1}</p></div>', unsafe_allow_html=True)

        reason = st.text_area(
            "What gives the winner the edge? (optional)",
            key=f"reason_{st.session_state.comparison_count}_{mid}",
            placeholder="More emotionally resonant, clearer character arc, greater cinematic achievement…",
            height=90,
        )
        b1, b2 = st.columns(2)
        if b1.button(f"Choose {candidate}", use_container_width=True, type="primary"):
            resolve_comparison(True, reason)
        if b2.button(f"Choose {incumbent}", use_container_width=True):
            resolve_comparison(False, reason)
        if st.button("Cancel ranking"):
            reset_placement()
            st.rerun()

elif page == "Collection":
    st.title(f"{st.session_state.profile_name} Definitive Film Collection")
    st.caption("Use the arrows for fine adjustments. Removing an entry sends it to honorable mentions.")

    for i, item in enumerate(st.session_state.collection):
        cols = st.columns([0.65, 6.2, 0.55, 0.55, 0.65])
        cols[0].markdown(f"### {i + 1}")
        title = item["title"]
        note = item.get("note", "")
        cols[1].markdown(f"**{title}**")
        if note:
            cols[1].caption(note)
        cols[2].button("↑", key=f"up_{i}", disabled=i == 0, on_click=move_entry, args=(i, -1))
        cols[3].button("↓", key=f"down_{i}", disabled=i == len(st.session_state.collection)-1, on_click=move_entry, args=(i, 1))
        cols[4].button("×", key=f"remove_{i}", on_click=remove_entry, args=(i,))

    st.divider()
    st.subheader("Just outside")
    outside = st.text_input("Entry", value=st.session_state.outside, label_visibility="collapsed")
    st.session_state.outside = outside

    st.subheader("Honorable mentions")
    mentions_text = st.text_area(
        "One per line",
        value="\n".join(st.session_state.honorable_mentions),
        height=170,
        label_visibility="collapsed",
    )
    st.session_state.honorable_mentions = [
        x.strip() for x in mentions_text.splitlines() if x.strip()
    ]

elif page == "Profile":
    st.title(f"{st.session_state.profile_name} Storyprint")
    st.markdown(f'<div class="profile-card">{profile_narrative()}</div>', unsafe_allow_html=True)

    scores = profile_metrics()
    max_score = max(scores.values()) or 1
    st.subheader("Dominant themes")
    for label, value in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        st.write(f"**{label}**")
        st.progress(value / max_score)

    st.subheader("What the collection suggests")
    st.write(
        "- You prefer meaning over cynicism.\n"
        "- Emotional payoff must feel earned.\n"
        "- Competence and leadership are most compelling when joined to humility or sacrifice.\n"
        "- Love matters most when it transforms character.\n"
        "- Spectacle earns its place when it serves a human story."
    )

    if st.session_state.reasons:
        st.subheader("Your own language")
        for item in st.session_state.reasons[-8:]:
            st.markdown(
                f'> **{item["winner"]}** over *{item["loser"]}*: {item["reason"]}'
            )
    else:
        st.info("Add and rank films with explanations to personalize this profile further.")

elif page == "Export":
    st.title("Export your Storyprint")
    st.write("Download a portable JSON file containing the ranked collection, reflections, and generated profile.")
    data = export_payload()
    st.download_button(
        "Download collection JSON",
        data=data,
        file_name="storyprint_collection.json",
        mime="application/json",
        use_container_width=True,
        type="primary",
    )
    st.code(data, language="json")
