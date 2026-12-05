import base64
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="BB84 Qubit Simulation", layout="wide")

# All the Qiskit work happens in bb84_core.py, which this page runs as a
# separate program. This keeps the page itself light and stable.
CORE = str(Path(__file__).parent / "bb84_core.py")


def call_core(*args):
    result = subprocess.run(
        [sys.executable, CORE, *[str(a) for a in args]],
        capture_output=True, text=True, timeout=600,
    )
    if result.returncode != 0:
        st.error("The Qiskit script failed:\n\n" + result.stderr[-1500:])
        st.stop()
    return json.loads(result.stdout.strip().splitlines()[-1])


@st.cache_data(show_spinner=False)
def get_run(n, with_eve, trial):
    out = call_core("run", n, 1 if with_eve else 0)
    return out["kept"], out["mismatches"]


@st.cache_data(show_spinner=False)
def get_detection(n, trial):
    out = call_core("detect", n)
    return out["sizes"], out["detect"]


@st.cache_data(show_spinner=False)
def get_kept_vs_qubits(trial):
    out = call_core("kvq")
    return out["sizes"], out["fractions"]


@st.cache_data(show_spinner=False)
def get_circuit(bit, a_h, b_h, e_h):
    return base64.b64decode(call_core("circuit", bit, a_h, b_h, e_h)["png"])


# ---------------------------------------------------------------
# Page
# ---------------------------------------------------------------
if "trial" not in st.session_state:
    st.session_state.trial = 0

st.title("Quibit Simulation")


with st.sidebar:
    st.header("Experiment")
    n = st.slider("Qubits sent", 100, 2000, 1000, step=100)
    if st.button("Run a fresh experiment"):
        st.session_state.trial += 1

trial = st.session_state.trial

with st.spinner("Running qubits..."):
    k0, m0 = get_run(n, False, trial)
    k1, m1 = get_run(n, True, trial)

qber0 = m0 / k0 if k0 else 0
qber1 = m1 / k1 if k1 else 0

c1, c2, c3 = st.columns(3)
c1.metric("QBER without Eve", f"{qber0:.3f}")
c2.metric("QBER with Eve", f"{qber1:.3f}")
c3.metric("Kept bits (with Eve)", f"{k1} of {n}")

tabs = st.tabs([
    "Circuit", "QBER", "Kept fraction", "Detection",
    "Kept vs qubits", "Results table", "Code",
])

# ---- Circuit ----
with tabs[0]:
    st.subheader("One exchange as a quantum circuit")
    a, b, c, d = st.columns(4)
    bit = a.selectbox("Alice's bit", [0, 1], index=1)
    a_h = b.selectbox("Alice's basis (H gate)", [0, 1], index=1,
                      format_func=lambda x: "H" if x else "none")
    b_h = c.selectbox("Bob's basis (H gate)", [0, 1], index=1,
                      format_func=lambda x: "H" if x else "none")
    eve_on = d.checkbox("Eve intercepts", value=False)
    e_h = -1
    if eve_on:
        e_h = st.selectbox("Eve's basis (H gate)", [0, 1],
                           format_func=lambda x: "H" if x else "none")
    st.image(get_circuit(bit, a_h, b_h, e_h))
    st.caption(
        "X box = Alice sends a 1. H box = that side uses the H basis. "
        "Dashed lines separate Alice, Eve and Bob. "
        "If the bases do not match, Bob's result is random."
    )

# ---- QBER ----
with tabs[1]:
    df = pd.DataFrame({"Condition": ["Without Eve", "With Eve"], "QBER": [qber0, qber1]})
    st.bar_chart(df, x="Condition", y="QBER", x_label="Condition", y_label="QBER")
    st.caption("Without Eve the QBER is about 0. With Eve it is about 0.25.")

# ---- Kept fraction ----
with tabs[2]:
    df = pd.DataFrame({"Condition": ["Without Eve", "With Eve"],
                       "Fraction kept": [k0 / n, k1 / n]})
    st.bar_chart(df, x="Condition", y="Fraction kept",
                 x_label="Condition", y_label="Fraction of bits kept")
    st.caption("About half the bits are kept, because Alice and Bob pick matching bases half the time.")

# ---- Detection ----
with tabs[3]:
    with st.spinner("Simulating detection..."):
        sizes, detect = get_detection(min(n, 1000), trial)
    df = pd.DataFrame({"Bits compared": sizes, "Detection probability": detect})
    st.line_chart(df, x="Bits compared", y="Detection probability",
                  x_label="Number of bits compared", y_label="Detection probability")
    st.caption("Comparing about 10 to 20 bits is enough to catch Eve almost every time.")

# ---- Kept vs qubits ----
with tabs[4]:
    if st.button("Run this graph (sends about 1400 qubits)"):
        with st.spinner("Running qubits..."):
            st.session_state.kvq = get_kept_vs_qubits(trial)
    saved = st.session_state.get("kvq")
    if saved:
        df = pd.DataFrame({"Qubits sent": saved[0], "Fraction kept": saved[1]})
        st.line_chart(df, x="Qubits sent", y="Fraction kept",
                      x_label="Qubits transmitted", y_label="Fraction of bits kept")
        st.caption("Small runs wobble. Large runs settle near 0.5.")

# ---- Table ----
with tabs[5]:
    rows = []
    for name, kept, mism in [("Without Eve", k0, m0), ("With Eve", k1, m1)]:
        q = mism / kept if kept else 0
        rows.append({
            "Condition": name,
            "Qubits sent": n,
            "Kept bits": kept,
            "Mismatches": mism,
            "Kept fraction": round(kept / n, 3),
            "QBER": round(q, 3),
            "Detection (10 bits)": round(1 - (1 - q) ** 10, 3),
        })
    st.table(pd.DataFrame(rows).set_index("Condition"))
    st.markdown("""
**How these are calculated**
- QBER = mismatches / kept bits
- Kept fraction = kept bits / qubits sent
- Detection = 1 − (1 − QBER)^k, for k compared bits
""")

# ---- Code ----
with tabs[6]:
    st.subheader("The Qiskit code behind every qubit")
    source = Path(CORE).read_text(encoding="utf-8")
    st.code(source.split("# ---- END OF BB84 CORE ----")[0], language="python")
