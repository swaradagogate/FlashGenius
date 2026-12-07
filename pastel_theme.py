"""
pastel_theme.py - soft pastel "frosted glass" look for a Streamlit app (lavender, peach, mint).

Use (in app.py, right after st.set_page_config):
    from pastel_theme import apply_pastel_theme
    apply_pastel_theme()

It only adds CSS, so none of your existing code changes. Remove those two lines to undo.
Change the colours in the PALETTE block below.
"""
import streamlit as st

PALETTE = {
    "ink": "#2E2A47",        # text
    "muted": "#6B6788",      # captions
    "violet": "#8B7CF6",     # main accent
    "pink": "#F58CC0",       # gradient partner for buttons
    "mint": "#7DE0C4",
    "peach": "#FFC8B0",
    "lilac": "#E9E4FF",
    "line": "#DAD2FF",       # soft borders
}


def apply_pastel_theme():
    p = PALETTE
    css = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700&family=Poppins:wght@500;600;700&display=swap');

:root {{
  --ink: {p['ink']}; --muted: {p['muted']}; --violet: {p['violet']}; --pink: {p['pink']};
  --mint: {p['mint']}; --peach: {p['peach']}; --lilac: {p['lilac']}; --line: {p['line']};
  --glass: rgba(255,255,255,.66); --shadow: 0 10px 30px rgba(139,124,246,.18);
}}

/* page: soft lavender > peach > mint gradient */
[data-testid="stAppViewContainer"], .stApp {{
  background: linear-gradient(135deg, #EEE8FF 0%, #FFE9E1 55%, #E2FAF1 100%) fixed;
  color: var(--ink);
  font-family: 'Nunito', 'Segoe UI', sans-serif;
}}
[data-testid="stHeader"] {{ background: transparent; }}
.stApp, .stApp p, .stApp li, .stApp label, .stApp span, .stApp div {{ color: var(--ink); }}

/* headings */
h1, h2, h3, h4 {{ font-family: 'Poppins', sans-serif !important; font-weight: 600 !important; color: var(--ink) !important; letter-spacing: -.01em; }}
h1 {{ background: linear-gradient(90deg, #7A68F0, #F06FB0); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }}
h2 {{ position: relative; padding-bottom: .3em; }}
h2::after {{ content: ""; position: absolute; left: 0; bottom: 0; width: 56px; height: 4px; border-radius: 4px; background: linear-gradient(90deg, var(--violet), var(--mint)); }}
h3 {{ color: #6D5BE0 !important; }}

/* sidebar: frosted panel */
[data-testid="stSidebar"] {{
  background: rgba(255,255,255,.55); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  border-right: 1px solid rgba(255,255,255,.8);
}}

/* buttons: gradient pill with a soft glow */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {{
  background: linear-gradient(135deg, var(--violet), var(--pink)); color: #fff !important;
  font-family: 'Poppins', sans-serif; font-weight: 500; border: 0; border-radius: 999px;
  padding: .55rem 1.3rem; box-shadow: 0 8px 20px rgba(139,124,246,.35); transition: transform .15s, box-shadow .15s, filter .15s;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{ transform: translateY(-2px); box-shadow: 0 12px 26px rgba(139,124,246,.45); filter: brightness(1.04); color: #fff !important; }}
.stButton > button:active, .stDownloadButton > button:active {{ transform: translateY(0); }}
.stButton > button p, .stDownloadButton > button p {{ color: #fff !important; }}

/* tabs: soft pills */
.stTabs [data-baseweb="tab-list"] {{ gap: 8px; border-bottom: 0; flex-wrap: wrap; }}
.stTabs [data-baseweb="tab"] {{
  background: rgba(255,255,255,.6); border: 1px solid rgba(255,255,255,.9); border-radius: 999px;
  padding: .4rem 1.1rem; font-weight: 600; box-shadow: 0 4px 12px rgba(139,124,246,.10);
}}
.stTabs [aria-selected="true"] {{ background: linear-gradient(135deg, #DCD4FF, #FFD9E8); box-shadow: 0 6px 16px rgba(139,124,246,.22); }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}

/* cards: frosted glass */
[data-testid="stMetric"], [data-testid="stExpander"], [data-testid="stAlert"], [data-testid="stForm"],
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"]) {{
  background: var(--glass); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  border: 1px solid rgba(255,255,255,.95) !important; border-radius: 20px; box-shadow: var(--shadow);
}}
[data-testid="stMetric"] {{ padding: .9rem 1.1rem; }}
[data-testid="stMetric"]:nth-of-type(4n+1) {{ background: rgba(233,228,255,.75); }}
[data-testid="stMetric"]:nth-of-type(4n+2) {{ background: rgba(255,226,214,.75); }}
[data-testid="stMetric"]:nth-of-type(4n+3) {{ background: rgba(214,247,235,.75); }}
[data-testid="stMetricValue"] {{ font-family: 'Poppins', sans-serif; font-weight: 600; color: var(--ink) !important; }}
[data-testid="stExpander"] summary {{ font-weight: 700; }}
[data-testid="stAlert"] {{ background: rgba(214,247,235,.75); }}

/* inputs */
.stTextInput input, .stNumberInput input, .stTextArea textarea, [data-baseweb="select"] > div {{
  background: rgba(255,255,255,.9) !important; border: 1.5px solid var(--line) !important; border-radius: 14px !important; color: var(--ink) !important;
}}
.stTextInput input:focus, .stNumberInput input:focus, .stTextArea textarea:focus {{ border-color: var(--violet) !important; box-shadow: 0 0 0 3px rgba(139,124,246,.22) !important; }}
[data-baseweb="tag"] {{ background: var(--lilac) !important; border-radius: 999px !important; color: var(--ink) !important; }}
.stSlider [role="slider"] {{ background: var(--violet); box-shadow: 0 0 0 4px rgba(139,124,246,.25); }}

/* file uploader */
[data-testid="stFileUploaderDropzone"] {{ background: rgba(255,255,255,.7); border: 2px dashed #BFB3FF; border-radius: 22px; }}

/* progress, dividers, captions, code */
.stProgress > div > div > div {{ background: linear-gradient(90deg, var(--mint), var(--violet)); }}
hr {{ border: 0; height: 2px; background: linear-gradient(90deg, transparent, var(--line), transparent); }}
[data-testid="stCaptionContainer"], .stCaption {{ color: var(--muted) !important; }}
code {{ background: rgba(255,255,255,.85); border-radius: 8px; }}

/* gentle fade-in and thin scrollbar */
@keyframes fadeUp {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
[data-testid="stMainBlockContainer"] {{ animation: fadeUp .4s ease-out; }}
::-webkit-scrollbar {{ width: 10px; height: 10px; }}
::-webkit-scrollbar-thumb {{ background: #CFC6FF; border-radius: 10px; }}
</style>
"""
    st.markdown(css, unsafe_allow_html=True)