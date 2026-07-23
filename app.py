from __future__ import annotations
import json
from pathlib import Path
from collections import Counter
from urllib.parse import quote
import requests
import streamlit as st

BASE = Path(__file__).parent
MOVIES = json.loads((BASE/"data"/"movies.json").read_text())
DONALD = json.loads((BASE/"data"/"donald_example.json").read_text())
MOVIE_MAP = {m["title"]: m for m in MOVIES}

st.set_page_config(page_title="Storyprint", page_icon="🎬", layout="wide")

st.markdown("""
<style>
.block-container{max-width:1050px;padding-top:2rem;padding-bottom:5rem}
.hero{padding:2.4rem;border-radius:24px;background:linear-gradient(135deg,#111,#343434);color:white;margin-bottom:1.4rem}
.hero h1{font-size:3.2rem;margin:.2rem 0}.hero p{font-size:1.14rem;opacity:.85;max-width:760px}
.kicker{text-transform:uppercase;letter-spacing:.16em;font-size:.72rem;opacity:.65}
.card{border:1px solid rgba(120,120,120,.25);padding:1.05rem 1.2rem;border-radius:16px;margin:.45rem 0}
.insight{padding:1.2rem 1.4rem;border-left:5px solid #555;background:rgba(120,120,120,.08);border-radius:12px}
.rank{font-size:1.35rem;font-weight:700}
.small{font-size:.86rem;opacity:.7}
</style>
""", unsafe_allow_html=True)

REASON_TAGS = [
    "More emotionally resonant","Stronger character arc","Better love story",
    "Greater cinematic achievement","More personally meaningful","Better ending",
    "More rewatchable","Stronger leadership story","More hopeful","More original"
]

def init():
    defaults = dict(
        stage="welcome",
        selected=[],
        custom=[],
        ranked=[],
        pending=[],
        current=None,
        low=0,
        high=0,
        comparisons=0,
        reflections=[],
        early_seen=False,
        target=10,
        name="",
        search_results=[],
    )
    for k,v in defaults.items():
        if k not in st.session_state:
            st.session_state[k]=v

def all_titles():
    return [m["title"] for m in MOVIES] + st.session_state.custom

@st.cache_data(ttl=3600, show_spinner=False)
def search_movie_library(query: str):
    """Search IMDb's public suggestion endpoint, then merge local matches."""
    query = query.strip()
    if len(query) < 2:
        return []
    results = []
    seen = set()
    try:
        first = quote(query[0].lower())
        url = f"https://v2.sg.media-imdb.com/suggestion/{first}/{quote(query)}.json"
        response = requests.get(url, timeout=6, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
        for item in response.json().get("d", []):
            if item.get("qid") not in {"movie", "tvMovie", "short", "video"}:
                continue
            title = item.get("l")
            if not title:
                continue
            year = item.get("y")
            label = f"{title} ({year})" if year else title
            key = label.lower()
            if key not in seen:
                results.append({"label": label, "title": title, "year": year})
                seen.add(key)
            if len(results) >= 12:
                break
    except requests.RequestException:
        pass

    for movie in MOVIES:
        if query.lower() in movie["title"].lower():
            label = f'{movie["title"]} ({movie["year"]})'
            if label.lower() not in seen:
                results.append({"label": label, "title": movie["title"], "year": movie["year"]})
                seen.add(label.lower())
    return results[:15]

def add_selected_title(title: str):
    title = title.strip()
    if title and title not in st.session_state.selected:
        st.session_state.selected.append(title)

def remove_selected_title(title: str):
    if title in st.session_state.selected:
        st.session_state.selected.remove(title)


def start_ranking():
    chosen = list(dict.fromkeys(st.session_state.selected + st.session_state.custom))
    if len(chosen) < 6:
        st.warning("Choose at least six films so the profile has enough signal.")
        return
    st.session_state.ranked=[chosen[0]]
    st.session_state.pending=chosen[1:]
    st.session_state.comparisons=0
    st.session_state.reflections=[]
    st.session_state.early_seen=False
    load_next()
    st.session_state.stage="rank"
    st.rerun()

def load_next():
    if not st.session_state.pending:
        st.session_state.current=None
        st.session_state.stage="result"
        return
    st.session_state.current=st.session_state.pending.pop(0)
    st.session_state.low=0
    st.session_state.high=len(st.session_state.ranked)

def midpoint():
    return (st.session_state.low+st.session_state.high)//2

def save_reflection(winner, loser, tags, note):
    st.session_state.reflections.append({
        "winner":winner,"loser":loser,"tags":tags,"note":note.strip()
    })

def choose(candidate_wins, tags, note):
    mid=midpoint()
    challenger=st.session_state.current
    incumbent=st.session_state.ranked[mid]
    if candidate_wins:
        save_reflection(challenger, incumbent, tags, note)
        st.session_state.high=mid
    else:
        save_reflection(incumbent, challenger, tags, note)
        st.session_state.low=mid+1
    st.session_state.comparisons+=1
    if st.session_state.low>=st.session_state.high:
        st.session_state.ranked.insert(st.session_state.low, challenger)
        load_next()
    st.rerun()

def theme_scores():
    scores=Counter()
    for title in st.session_state.ranked:
        for t in MOVIE_MAP.get(title,{}).get("themes",[]):
            scores[t]+=1
    for r in st.session_state.reflections:
        text=(" ".join(r["tags"])+" "+r["note"]).lower()
        mapping={
            "hope":["hope","hopeful"],"love":["love","romance","relationship"],
            "leadership":["leadership","duty","team"],"character":["character","arc","growth"],
            "craft":["cinematic","original","storytelling"],"meaning":["personal","meaningful","resonant"],
            "ending":["ending"],"rewatchability":["rewatchable"]
        }
        for label,keys in mapping.items():
            if any(k in text for k in keys): scores[label]+=2
    return scores

def insight(short=False):
    scores=theme_scores()
    top=[x for x,_ in scores.most_common(4)]
    lead=top[0] if top else "meaning"
    templates={
        "hope":"You are drawn to stories that protect hope without pretending suffering is easy.",
        "love":"You respond strongly when love transforms character rather than merely decorating the plot.",
        "leadership":"You admire people who carry responsibility, serve others, and remain competent under pressure.",
        "character":"You care most about who people become when circumstances strip away performance and comfort.",
        "craft":"You reward cinematic ambition when it serves emotional meaning.",
        "meaning":"You choose films by personal resonance more than prestige or consensus.",
        "sacrifice":"You repeatedly value sacrifice as the clearest proof of love, duty, or conviction.",
        "friendship":"Loyalty and friendship appear to be central emotional anchors in the stories you keep.",
    }
    first=templates.get(lead, templates["meaning"])
    if short:
        return first
    second=[]
    for t in top[1:4]:
        phrase=templates.get(t)
        if phrase and phrase not in second: second.append(phrase)
    close="Your Storyprint favors earned emotion, moral weight, and characters whose choices matter."
    return " ".join([first]+second+[close])

def reset():
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.rerun()

init()

with st.sidebar:
    st.markdown("## 🎬 Storyprint")
    progress={"welcome":0,"select":20,"rank":55,"result":100,"example":100}.get(st.session_state.stage,0)
    st.progress(progress/100)
    st.caption("A guided self-portrait through film.")
    if st.button("Start over", use_container_width=True):
        reset()

if st.session_state.stage=="welcome":
    st.markdown("""
    <div class="hero">
      <div class="kicker">Your stories. Your values. Your Storyprint.</div>
      <h1>Discover yourself through the films you love.</h1>
      <p>Choose the movies that matter to you. Make a few honest head-to-head decisions.
      Storyprint turns those choices—and the reasons behind them—into a personal cinematic profile.</p>
    </div>
    """, unsafe_allow_html=True)
    a,b=st.columns([1,1])
    with a:
        st.subheader("Build mine")
        st.write("Start with films you already love. No ratings. No reviews. Just meaningful choices.")
        if st.button("Begin my Storyprint", type="primary", use_container_width=True):
            st.session_state.stage="select"; st.rerun()
    with b:
        st.subheader("See an example")
        st.write("Explore Donald's finished Top 20 and the psychological themes it reveals.")
        if st.button("View Donald's Storyprint", use_container_width=True):
            st.session_state.stage="example"; st.rerun()

elif st.session_state.stage=="select":
    st.title("Start with films that matter to you")
    st.write("Choose **8–15 favorites**. They do not need to be the “best” films—only films you would genuinely miss.")
    query=st.text_input("Search the movie library", placeholder="Type at least two letters, then choose a result")
    results = search_movie_library(query) if query.strip() else []
    if query.strip() and not results:
        st.info("No live result found. Add the exact title below and keep going.")
    for i, item in enumerate(results):
        cols=st.columns([6,1])
        cols[0].markdown(f'**{item["label"]}**')
        already=item["title"] in st.session_state.selected
        if cols[1].button("Added" if already else "Add", key=f"add_search_{i}_{item['label']}", disabled=already, use_container_width=True):
            add_selected_title(item["title"]); st.rerun()

    st.markdown("#### Your starting films")
    if st.session_state.selected:
        for i,title in enumerate(st.session_state.selected):
            cols=st.columns([7,1])
            cols[0].markdown(f'<div class="card"><b>{title}</b></div>', unsafe_allow_html=True)
            if cols[1].button("Remove", key=f"remove_selected_{i}"):
                remove_selected_title(title); st.rerun()
    else:
        st.caption("No films added yet.")

    custom=st.text_input("Add an exact title or grouped entry", placeholder="Example: Roman Holiday / Sabrina")
    if st.button("Add exact title", use_container_width=True) and custom.strip():
        add_selected_title(custom.strip())
        if custom.strip() not in st.session_state.custom:
            st.session_state.custom.append(custom.strip())
        st.rerun()
    c1,c2=st.columns([1,1])
    with c1:
        if st.button("Back"):
            st.session_state.stage="welcome"; st.rerun()
    with c2:
        if st.button("Start comparisons", type="primary", use_container_width=True):
            start_ranking()

elif st.session_state.stage=="rank":
    total=len(st.session_state.ranked)+len(st.session_state.pending)+(1 if st.session_state.current else 0)
    done=len(st.session_state.ranked)
    st.caption(f"Building your collection · {done} of {total} placed")
    st.progress(done/total if total else 1)

    if st.session_state.comparisons>=5 and not st.session_state.early_seen:
        st.markdown("### Your first Storyprint signal")
        st.markdown(f'<div class="insight">{insight(short=True)}</div>', unsafe_allow_html=True)
        st.write("This is provisional. Keep going and the profile will sharpen.")
        if st.button("Continue ranking", type="primary"):
            st.session_state.early_seen=True; st.rerun()
        st.stop()

    mid=midpoint()
    incumbent=st.session_state.ranked[mid]
    challenger=st.session_state.current
    st.title("Which one would you miss more?")
    st.caption("Do not choose the more acclaimed film. Choose the one that matters more to you.")
    l,r=st.columns(2)
    with l:
        st.markdown(f'<div class="card"><div class="kicker">Challenger</div><h2>{challenger}</h2></div>', unsafe_allow_html=True)
    with r:
        st.markdown(f'<div class="card"><div class="kicker">Current collection</div><h2>{incumbent}</h2></div>', unsafe_allow_html=True)

    tags=st.multiselect("What gives the winner the edge? (optional)", REASON_TAGS, key=f"tags_{st.session_state.comparisons}_{mid}")
    note=st.text_area("Say it in your own words (optional)", placeholder="It feels more human... the ending stays with me... I admire the leadership...", key=f"note_{st.session_state.comparisons}_{mid}")
    b1,b2=st.columns(2)
    if b1.button(f"Choose {challenger}", type="primary", use_container_width=True):
        choose(True,tags,note)
    if b2.button(f"Choose {incumbent}", use_container_width=True):
        choose(False,tags,note)

elif st.session_state.stage=="result":
    st.markdown("""
    <div class="hero">
      <div class="kicker">Your first Storyprint</div>
      <h1>Your collection tells a story.</h1>
      <p>The ranking is the structure. The meaning comes from the pattern beneath it.</p>
    </div>
    """, unsafe_allow_html=True)
    st.markdown(f'<div class="insight">{insight()}</div>', unsafe_allow_html=True)
    left,right=st.columns([1.25,1])
    with left:
        st.subheader("Your ranked collection")
        for i,title in enumerate(st.session_state.ranked,1):
            st.markdown(f'<div class="card"><span class="rank">{i}.</span> &nbsp; <b>{title}</b></div>', unsafe_allow_html=True)
    with right:
        st.subheader("Themes showing up")
        scores=theme_scores()
        for t,v in scores.most_common(8):
            st.write(f"**{t.title()}**")
            st.progress(v/max(scores.values()) if scores else 0)
        st.subheader("Your own words")
        meaningful=[r for r in st.session_state.reflections if r["note"]]
        if meaningful:
            for r in meaningful[-5:]:
                st.markdown(f'> **{r["winner"]}** over *{r["loser"]}*: {r["note"]}')
        else:
            st.caption("Add written reflections during comparisons to make this section more personal.")
    payload={
        "ranked_collection":st.session_state.ranked,
        "reflections":st.session_state.reflections,
        "profile":insight(),
        "theme_scores":dict(theme_scores())
    }
    st.download_button("Download my Storyprint", json.dumps(payload,indent=2), "my_storyprint.json", "application/json", use_container_width=True)

elif st.session_state.stage=="example":
    st.title("Donald's Storyprint")
    st.markdown('<div class="insight">This collection favors hope over cynicism, competence under pressure, transformative love, sacrificial leadership, and endings that feel emotionally earned. Its heroes are rarely defined by power alone; they become meaningful through responsibility, loyalty, courage, and the refusal to surrender their inner lives.</div>', unsafe_allow_html=True)
    for i,title in enumerate(DONALD,1):
        st.markdown(f'<div class="card"><span class="rank">{i}.</span> &nbsp; <b>{title}</b></div>', unsafe_allow_html=True)
    if st.button("Build my own", type="primary", use_container_width=True):
        st.session_state.stage="select"; st.rerun()
