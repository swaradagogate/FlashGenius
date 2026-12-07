"""
edu_dashboard.py - a cream + pastel "course cards" look for FlashGenius (inspired by modern
education dashboards: rounded cards in pink, peach, lavender and mint, dark pill buttons,
an activity panel on the right).

Two parts, both optional and independent of your other code:

1. apply_edu_theme()          - CSS only. Restyles the whole app. Remove the call to undo it.
2. show_edu_dashboard(...)    - a new first view for the Dashboard tab (topic cards + side panel).
                                Your old charts stay available under "More charts".

How to use (app.py):
    from edu_dashboard import apply_edu_theme, show_edu_dashboard
    st.set_page_config(...)
    apply_edu_theme()                       # right after set_page_config
    ...
    with tabs[0]:                           # inside show_results
        show_edu_dashboard(result, page_label)
        with st.expander("More charts"):
            show_dashboard(result)          # your existing dashboard
"""
import html
import streamlit as st

# ---------------------------------------------------------------- colours (change here)
INK = "#1E1B1A"
MUTED = "#7A716B"
CREAM = "#FBF8F4"
BEIGE = "#F1E9E3"
PAGE = "#C3EBDA"          # soft mint behind the cream window
CARDS = ["#F4B9B9", "#F9D9B2", "#CDC6F7", "#BDEBD3"]       # pink, peach, lavender, mint
SEGMENTS = ["#F4B9B9", "#F9D9B2", "#CDC6F7", "#BDEBD3", "#E9D5F5", "#FBE9A8"]

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');
:root {{ --ink:{INK}; --muted:{MUTED}; --cream:{CREAM}; --beige:{BEIGE}; }}

/* page: mint backdrop with a cream "window" */
.stApp, [data-testid="stAppViewContainer"] {{ background:{PAGE}; font-family:'DM Sans','Segoe UI',sans-serif; color:var(--ink); }}
[data-testid="stHeader"] {{ background:transparent; }}
[data-testid="stMainBlockContainer"] {{ background:var(--cream); border-radius:28px; margin-top:1rem; padding:2rem 2.2rem 2.5rem;
  box-shadow:0 18px 50px rgba(30,27,26,.10); max-width:1280px; }}
.stApp p, .stApp li, .stApp label, .stApp span, .stApp div, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{ font-family:'DM Sans','Segoe UI',sans-serif; }}
.stApp p, .stApp li, .stApp label {{ color:var(--ink); }}
h1, h2, h3, h4, h5 {{ color:var(--ink) !important; font-weight:600 !important; letter-spacing:-.02em; }}
[data-testid="stCaptionContainer"], .stCaption {{ color:var(--muted) !important; }}

/* sidebar: warm beige panel */
[data-testid="stSidebar"] {{ background:var(--beige); border-right:0; }}

/* buttons: dark pills */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {{
  background:var(--ink); color:#fff !important; border:0; border-radius:999px; padding:.55rem 1.4rem; font-weight:600;
  transition:transform .15s, box-shadow .15s; }}
.stButton > button p, .stDownloadButton > button p {{ color:#fff !important; }}
.stButton > button:hover, .stDownloadButton > button:hover {{ transform:translateY(-2px); box-shadow:0 8px 18px rgba(30,27,26,.25); color:#fff !important; }}

/* tabs: beige pills, selected one dark */
.stTabs [data-baseweb="tab-list"] {{ gap:8px; border-bottom:0; flex-wrap:wrap; }}
.stTabs [data-baseweb="tab"] {{ background:var(--beige); border-radius:999px; padding:.45rem 1.2rem; font-weight:600; }}
.stTabs [aria-selected="true"] {{ background:var(--ink); }}
.stTabs [aria-selected="true"] p, .stTabs [aria-selected="true"] span, .stTabs [aria-selected="true"] div {{ color:#fff !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display:none; }}

/* stat cards: pastel */
[data-testid="stMetric"] {{ border-radius:22px; padding:1rem 1.2rem; border:0; }}
[data-testid="stMetric"]:nth-of-type(4n+1) {{ background:{CARDS[0]}; }}
[data-testid="stMetric"]:nth-of-type(4n+2) {{ background:{CARDS[1]}; }}
[data-testid="stMetric"]:nth-of-type(4n+3) {{ background:{CARDS[2]}; }}
[data-testid="stMetric"]:nth-of-type(4n+4) {{ background:{CARDS[3]}; }}

/* expanders, alerts, forms */
[data-testid="stExpander"], [data-testid="stForm"] {{ background:#fff; border:1px solid #EFE6DF !important; border-radius:20px; }}
[data-testid="stAlert"] {{ border-radius:18px; }}

/* inputs */
.stTextInput input, .stNumberInput input, .stTextArea textarea, [data-baseweb="select"] > div {{
  background:#fff !important; border:1.5px solid #E7DDD5 !important; border-radius:14px !important; color:var(--ink) !important; }}
[data-baseweb="tag"] {{ background:{CARDS[2]} !important; border-radius:999px !important; color:var(--ink) !important; }}
[data-testid="stFileUploaderDropzone"] {{ background:#fff; border:2px dashed #D9CEC5; border-radius:22px; }}
.stProgress > div > div > div {{ background:var(--ink); }}
hr {{ border:0; height:1px; background:#EADFD7; }}

/* filter pills (st.radio, horizontal) */
[data-testid="stRadio"] [role="radiogroup"] {{ gap:8px; flex-wrap:wrap; }}
[data-testid="stRadio"] label {{ background:var(--beige); border-radius:999px; padding:.35rem 1rem; cursor:pointer; }}
[data-testid="stRadio"] label > div:first-child {{ display:none; }}
[data-testid="stRadio"] label:has(input:checked) {{ background:var(--ink); }}
[data-testid="stRadio"] label:has(input:checked) p {{ color:#fff !important; }}

/* ---------- dashboard blocks ---------- */
.eg-eyebrow {{ color:var(--muted); font-size:.85rem; font-weight:500; margin:.2rem 0 0; }}
.eg-title {{ font-size:2.6rem; line-height:1.08; font-weight:500; letter-spacing:-.03em; margin:.1rem 0 1rem; color:var(--ink); }}
.eg-grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; margin-top:.6rem; }}
.eg-card {{ border-radius:22px; padding:16px 18px 14px; min-height:150px; display:flex; flex-direction:column; justify-content:space-between; }}
.eg-top {{ display:flex; justify-content:space-between; align-items:center; gap:8px; }}
.eg-chip {{ background:rgba(255,255,255,.62); border-radius:999px; padding:3px 10px; font-size:.72rem; font-weight:600; color:var(--ink); white-space:nowrap; }}
.eg-name {{ font-size:1.22rem; font-weight:600; line-height:1.2; margin:16px 0 10px; color:var(--ink); }}
.eg-foot {{ display:flex; justify-content:space-between; align-items:center; font-size:.74rem; color:rgba(30,27,26,.75); gap:8px; }}
.eg-dots {{ display:flex; gap:3px; }}
.eg-dots i {{ width:14px; height:5px; border-radius:3px; background:rgba(255,255,255,.55); display:block; }}
.eg-dots i.on {{ background:var(--ink); }}
.eg-empty {{ background:var(--beige); border-radius:20px; padding:22px; color:var(--muted); }}

.eg-rail {{ background:var(--beige); border-radius:24px; padding:18px; }}
.eg-who {{ display:flex; align-items:center; gap:12px; margin-bottom:14px; }}
.eg-avatar {{ width:46px; height:46px; border-radius:50%; background:{CARDS[2]}; display:flex; align-items:center; justify-content:center; font-weight:700; color:var(--ink); }}
.eg-who b {{ font-size:1.02rem; color:var(--ink); }}
.eg-who span {{ display:block; font-size:.78rem; color:var(--muted); }}
.eg-box {{ background:#fff; border-radius:18px; padding:14px 16px; margin-bottom:12px; }}
.eg-boxhead {{ display:flex; justify-content:space-between; align-items:center; font-size:.78rem; color:var(--muted); }}
.eg-big {{ font-size:1.7rem; font-weight:600; color:var(--ink); margin:2px 0 8px; display:flex; align-items:center; gap:8px; }}
.eg-big small {{ font-size:.7rem; font-weight:600; background:{CARDS[3]}; border-radius:999px; padding:3px 10px; }}
.eg-bars {{ display:flex; align-items:flex-end; justify-content:space-between; gap:6px; height:112px; }}
.eg-col {{ flex:1; display:flex; flex-direction:column; align-items:center; justify-content:flex-end; height:100%; gap:4px; min-width:0; }}
.eg-bar {{ width:100%; display:flex; flex-direction:column-reverse; border-radius:9px; overflow:hidden; gap:2px; padding:2px; }}
.eg-bar.top {{ background:var(--ink); }}
.eg-bar i {{ display:block; flex:1; border-radius:6px; }}
.eg-lab {{ font-size:.62rem; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:100%; }}
.eg-mini {{ border-radius:18px; padding:12px 14px; margin-bottom:10px; }}
.eg-mini .eg-chip {{ font-size:.66rem; }}
.eg-mini .eg-name {{ font-size:1rem; margin:10px 0 4px; }}
.eg-mini .eg-foot {{ font-size:.7rem; }}
.eg-h {{ font-size:.82rem; color:var(--muted); margin:6px 2px 8px; }}
@media (max-width:900px) {{ .eg-grid {{ grid-template-columns:1fr; }} .eg-title {{ font-size:2rem; }} }}
</style>
"""


def apply_edu_theme():
    """Load the cream + pastel theme for the whole app (CSS only)."""
    st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------- html builders (no Streamlit inside)
def _e(text):
    return html.escape(str(text))


def _short(topic):
    """Label under a bar: the acronym if the name has several words, else the first 6 letters."""
    words = [w for w in topic.replace("-", " ").split() if w]
    if len(words) >= 2:
        return "".join(w[0] for w in words[:4]).upper()
    return topic[:6]


def cards_html(rows, n_sections):
    """rows: list of dicts(topic, count, defined, focus, covered, pages)."""
    if not rows:
        return "<div class='eg-empty'>No topics match this filter.</div>"
    out = ["<div class='eg-grid'>"]
    for i, r in enumerate(rows):
        colour = CARDS[i % len(CARDS)]
        status = "✓ Defined" if r["defined"] else "Needs review"
        badge = "⭐ Top pick" if r["focus"] else f"★ {r['count']}"
        dots = "".join("<i class='on'></i>" if k < r["covered"] else "<i></i>" for k in range(n_sections))
        pages = _e(r["pages"]) if r["pages"] else "no page found"
        out.append(
            f"<div class='eg-card' style='background:{colour}'>"
            f"<div class='eg-top'><span class='eg-chip'>{status}</span><span class='eg-chip'>{badge}</span></div>"
            f"<div class='eg-name'>{_e(r['topic'])}</div>"
            f"<div class='eg-foot'><span>📄 {pages}</span>"
            f"<span class='eg-dots' title='{r['covered']} of {n_sections} sections found'>{dots}</span></div></div>")
    out.append("</div>")
    return "".join(out)


def rail_html(rows, n_topics, n_pages, n_defined, n_sections, ranked_names):
    """Right-hand panel: session summary, a stacked 'coverage' bar chart and a short revision list."""
    share = round(100 * n_defined / n_topics) if n_topics else 0
    verdict = "Well defined" if share >= 60 else "Some gaps"
    bars = []
    for i, r in enumerate(rows[:7]):
        height = 14 + 86 * (r["covered"] / max(n_sections, 1))
        segs = "".join(f"<i style='background:{SEGMENTS[k % len(SEGMENTS)]}'></i>" for k in range(max(r["covered"], 1)))
        cls = "eg-bar top" if i == 0 else "eg-bar"
        bars.append(f"<div class='eg-col'><div class='{cls}' style='height:{height:.0f}px'>{segs}</div>"
                    f"<span class='eg-lab'>{_e(_short(r['topic']))}</span></div>")
    mini = []
    for i, r in enumerate(rows[:3]):
        why = "⭐ you marked it important" if r["focus"] else ("clearly defined" if r["defined"] else "mentioned often")
        mini.append(f"<div class='eg-mini' style='background:{CARDS[(i + 1) % len(CARDS)]}'>"
                    f"<span class='eg-chip'>#{i + 1} · {_e(why)}</span>"
                    f"<div class='eg-name'>{_e(r['topic'])}</div>"
                    f"<div class='eg-foot'><span>{r['count']} mentions</span><span>{r['covered']}/{n_sections} sections</span></div></div>")
    return (
        "<div class='eg-rail'>"
        "<div class='eg-who'><div class='eg-avatar'>FG</div>"
        f"<div><b>Your study session</b><span>{n_topics} topics · {n_pages} pages</span></div></div>"
        "<div class='eg-box'><div class='eg-boxhead'><span>Coverage by topic</span><span>sections found</span></div>"
        f"<div class='eg-big'>{share}%<small>{verdict}</small></div>"
        f"<div class='eg-bars'>{''.join(bars)}</div></div>"
        "<div class='eg-h'>Study these first</div>" + "".join(mini) + "</div>")


# ---------------------------------------------------------------- the Streamlit view
def show_edu_dashboard(result, page_label):
    """Topic cards on the left, session panel on the right. `result` is the dict app.py already builds."""
    from modules.analytics import priority_list, coverage_table, SECTIONS

    topics, contents, mentions = result["topics"], result["contents"], result["mentions"]
    table = coverage_table(topics, contents)
    ranked = priority_list(topics, contents, mentions, result["focus_hit"])     # (topic, count, defined, focus)
    n_sections = len(SECTIONS)

    rows = []
    for topic, count, defined, focus in ranked:
        pages = result["topic_pages"].get(topic, [])
        rows.append({"topic": topic, "count": count, "defined": bool(defined), "focus": bool(focus),
                     "covered": sum(1 for name, _ in SECTIONS if table[topic][name] == "✅"),
                     "pages": ", ".join(page_label(result, p) for p in pages[:3]) if pages else ""})

    main, side = st.columns([3, 1.25], gap="large")
    with main:
        st.markdown("<p class='eg-eyebrow'>Your dashboard</p><div class='eg-title'>Revise what<br>matters most</div>",
                    unsafe_allow_html=True)
        choice = st.radio("Show", ["All", "⭐ Important", "Defined", "Needs review"], horizontal=True,
                          label_visibility="collapsed", key="eg_filter")
        if choice == "⭐ Important":
            shown = [r for r in rows if r["focus"]]
        elif choice == "Defined":
            shown = [r for r in rows if r["defined"]]
        elif choice == "Needs review":
            shown = [r for r in rows if not r["defined"]]
        else:
            shown = rows
        st.markdown(cards_html(shown[:12], n_sections), unsafe_allow_html=True)
        st.caption("Sorted by: your important topics, then topics with a definition, then the most mentioned. "
                   "The dots on each card show how many of the note sections were found in your files.")
    with side:
        st.markdown(rail_html(rows, len(rows), result["pages"], sum(r["defined"] for r in rows), n_sections,
                              [r["topic"] for r in rows]), unsafe_allow_html=True)