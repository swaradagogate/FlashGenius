# Colours used for topic chips, stat cards, the cloud and the concept map
COLORS = ["#5B54F0", "#E64980", "#12B886", "#F59F00", "#7950F2", "#1C7ED6", "#F76707"]

# Each notes section gets its own icon and colour
SECTION_STYLE = {
    "Definition": ("📘", "#4C6EF5"), "Explanation": ("💡", "#F59F00"),
    "Key Points": ("🔑", "#F59F00"), "Diagram": ("🖼️", "#12B886"),
    "Example": ("🧪", "#E64980"), "Applications": ("🚀", "#7950F2"),
    "Advantages": ("✅", "#40C057"), "Limitations": ("⚠️", "#FA5252"),
    "One-line answer": ("⚡", "#4C6EF5"), "Quick fact": ("⚡", "#4C6EF5"),
}

# The page's look (plain CSS). Each block below styles one part of the page.
CSS = """
<style>
.block-container {padding-top: 1.2rem; max-width: 1250px;}

/* ---------- animations ---------- */
@keyframes gradientMove {0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%}}
@keyframes floaty {0%,100%{transform:translateY(0)} 50%{transform:translateY(-6px)}}
@keyframes fadeUp {from{opacity:0; transform:translateY(10px)} to{opacity:1; transform:translateY(0)}}

/* ---------- banner at the top ---------- */
.hero {background: linear-gradient(120deg, #5B54F0, #8E6CFF, #FF7EB6, #FFB46B);
       background-size: 240% 240%; animation: gradientMove 10s ease infinite;
       padding: 2rem 2.2rem; border-radius: 22px; color: white; margin-bottom: 1rem;
       box-shadow: 0 12px 32px rgba(91, 84, 240, 0.30); position: relative; overflow: hidden;}
.hero h1 {margin: 0; font-size: 2.6rem; color: white; letter-spacing: -0.5px;}
.hero p {margin: .4rem 0 0 0; font-size: 1.1rem; opacity: .95;}
.hero .emoji {position: absolute; right: 2rem; top: 1rem; font-size: 4.2rem;
              animation: floaty 3.5s ease-in-out infinite; opacity: .9;}

/* ---------- step tracker ---------- */
.steps {display: flex; gap: .5rem; margin: .2rem 0 1.2rem 0; flex-wrap: wrap;}
.step {flex: 1; min-width: 140px; text-align: center; padding: .55rem .6rem; border-radius: 12px;
       background: rgba(128,128,128,.10); border: 1px solid rgba(128,128,128,.25);
       font-weight: 600; font-size: .92rem; opacity: .65;}
.step.active {background: linear-gradient(120deg,#6C63FF,#8E6CFF); color: white;
              border-color: transparent; opacity: 1; box-shadow: 0 4px 14px rgba(108,99,255,.35);}
.step.done {opacity: 1; border-color: #40C057; color: #2f9e44;}

/* ---------- coloured number cards ---------- */
.stats {display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .8rem; margin: .4rem 0 1rem 0;}
.stat {border-radius: 16px; padding: 1rem 1.1rem; color: white;
       box-shadow: 0 6px 18px rgba(0,0,0,.12); animation: fadeUp .5s ease both;}
.stat .n {font-size: 1.9rem; font-weight: 800; line-height: 1.1;}
.stat .l {font-size: .9rem; opacity: .92;}

/* ---------- topic chips and landing-page feature cards ---------- */
.chip {display: inline-block; padding: .35rem .95rem; margin: .22rem .28rem .22rem 0;
       border-radius: 999px; font-size: .9rem; font-weight: 600; color: white;
       box-shadow: 0 2px 8px rgba(0,0,0,.12);}
.feature {border-radius: 18px; padding: 1.3rem 1.2rem; border: 1px solid rgba(128,128,128,.25);
          background: rgba(128,128,128,.07); height: 100%; transition: transform .2s, box-shadow .2s;}
.feature:hover {transform: translateY(-4px); box-shadow: 0 10px 24px rgba(108,99,255,.2);}
.feature .ic {font-size: 2.2rem;}
.feature h4 {margin: .4rem 0 .3rem 0;}

/* ---------- notes section cards ---------- */
.sec {border-left: 5px solid #6C63FF; padding: .5rem .9rem; margin: .55rem 0; border-radius: 8px;
      background: rgba(128,128,128,.07); animation: fadeUp .4s ease both;}
.sec-h {font-weight: 700; font-size: .98rem; margin-bottom: .15rem;}
.sec p {margin: .1rem 0;}
.sec ul {margin: .2rem 0 .1rem 1.1rem; padding: 0;}
.sec li {margin: .15rem 0;}

/* ---------- question cards and tags ---------- */
.qcard {border: 1px solid rgba(128,128,128,.28); border-left: 5px solid #6C63FF; border-radius: 14px;
        padding: .85rem 1.1rem; margin: .9rem 0 .3rem 0; background: rgba(128,128,128,.06); font-weight: 600;}
.qtag {display: inline-block; font-size: .72rem; font-weight: 800; padding: .12rem .6rem;
       border-radius: 7px; background: #6C63FF; color: white; margin-right: .5rem; vertical-align: middle;}

/* ---------- big flashcard ---------- */
.bigcard {border-radius: 22px; padding: 2.6rem 2rem; text-align: center; min-height: 210px;
          display: flex; flex-direction: column; justify-content: center; align-items: center;
          color: white; box-shadow: 0 12px 30px rgba(0,0,0,.18); animation: fadeUp .35s ease both;}
.bigcard.front {background: linear-gradient(135deg, #5B54F0, #8E6CFF);}
.bigcard.back {background: linear-gradient(135deg, #12B886, #38D9A9);}
.bigcard .tag {font-size: .8rem; letter-spacing: 2px; opacity: .85; margin-bottom: .8rem; font-weight: 700;}
.bigcard .txt {font-size: 1.35rem; font-weight: 600; line-height: 1.5;}

/* ---------- quiz score card ---------- */
.scorecard {border-radius: 16px; padding: 1rem 1.3rem; color: white; margin-bottom: .6rem;
            background: linear-gradient(120deg, #FF7EB6, #8E6CFF);
            display: flex; justify-content: space-between; align-items: center;}
.scorecard .big {font-size: 2rem; font-weight: 800;}

/* ---------- word cloud and dashboard panel titles ---------- */
.cloud {border: 1px solid rgba(128,128,128,.25); border-radius: 16px; padding: 1.1rem 1rem;
        text-align: center; background: rgba(128,128,128,.05); line-height: 1.35;}
.cloud span {display: inline-block; margin: .12rem .45rem; font-weight: 700; transition: transform .2s;}
.cloud span:hover {transform: scale(1.18);}
.panel-title {font-weight: 800; font-size: 1.05rem; margin: .2rem 0 .4rem 0;}

.stTabs [data-baseweb="tab"] {font-size: 1.08rem; font-weight: 700; padding: .6rem 1.1rem;}
section[data-testid="stSidebar"] {border-right: 1px solid rgba(128,128,128,.2);}
</style>
"""
