import streamlit as st
from compliance import RULES
from ui import highlight, chips

# Invented examples. Each pair is (claim with less proof, claim with more proof).
ROUNDS = [
    ("Our bottle is 100% eco-friendly.", "Our bottle body uses 50% recycled PET, verified by SGS in 2025."),
    ("We will be the greenest brand by 2040.", "We cut factory water use 18% between 2021 and 2024."),
    ("Certified sustainable by experts.", "The paper in this box is FSC certified."),
    ("A cleaner, greener choice for the planet.", "This pack uses 30% less plastic than our 2022 pack."),
]
st.title("Spot the greenwash")
s = st.session_state
s.setdefault("round", 0); s.setdefault("points", 0); s.setdefault("pick", None)

if s.round >= len(ROUNDS):
    st.metric("Your score", f"{s.points} / {len(ROUNDS)}")
    if st.button("Play again"):
        s.round, s.points = 0, 0
        st.rerun()
    st.stop()

weak, strong = ROUNDS[s.round]
options = [weak, strong] if s.round % 2 == 0 else [strong, weak]
st.progress(s.round / len(ROUNDS))
st.subheader("Which claim gives you less to check?")
for i, (col, text) in enumerate(zip(st.columns(2), options)):
    with col:
        if st.button(text, key=f"o{s.round}_{i}", disabled=s.pick is not None, use_container_width=True):
            s.pick = text
            s.points += text == weak
            st.rerun()

if s.pick:
    (st.success if s.pick == weak else st.error)("Correct" if s.pick == weak else "Not this time")
    fired = [r for r in RULES if r["test"](weak, weak.lower())]
    words = ["100%", "eco-friendly", "greenest", "sustainable", "greener", "cleaner", "certified"]
    st.html(f"<p>{highlight(weak, words)}</p>" + chips({r["title"]: False for r in fired}))
    if st.button("Next"):
        s.round, s.pick = s.round + 1, None
        st.rerun()
