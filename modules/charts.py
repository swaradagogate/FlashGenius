import altair as alt
import pandas as pd
from modules.styles import COLORS

# Altair draws the coloured charts. Each chart is: data + mark (bar) + encodings (x, y, colour).


def importance_chart(topics, mentions):
    """Horizontal bars: topics that are mentioned more get darker bars."""
    data = pd.DataFrame({"Topic": topics, "Mentions": mentions})
    return (alt.Chart(data)
            .mark_bar(cornerRadiusEnd=6)                                   # rounded bar ends
            .encode(x=alt.X("Mentions:Q", title=None),                     # bar length
                    y=alt.Y("Topic:N", sort="-x", title=None),             # longest bar on top
                    color=alt.Color("Mentions:Q", scale=alt.Scale(scheme="purples"), legend=None),
                    tooltip=["Topic", "Mentions"])
            .properties(height=max(180, 30 * len(data))))


def coverage_chart(counts, total_topics):
    """Vertical bars: how many topics have a definition, an example, and so on."""
    data = pd.DataFrame({"Section": list(counts.keys()), "Topics": list(counts.values())})
    return (alt.Chart(data)
            .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
            .encode(x=alt.X("Section:N", sort=None, title=None),
                    y=alt.Y("Topics:Q", title=f"Topics (of {total_topics})"),
                    color=alt.Color("Section:N", legend=None,
                                    scale=alt.Scale(range=COLORS[:5])),
                    tooltip=["Section", "Topics"])
            .properties(height=240))
