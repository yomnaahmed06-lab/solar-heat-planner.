# app.py - the class project as a real website (streamlit)
#
# How it works: this file opens the class notebook (.ipynb), finds the
# section cells by their banner comments, and runs the SAME cells in the
# notebook's order - with the owner's answers from the form below placed
# into the panel variables. No project code is copied into this file:
# the website literally runs the notebook, so the two can never disagree.
#
# Cells the website does NOT run: 0b (asks typed questions), 3 + 3b
# (the mirror-dust screen stays in the notebook), 6 (the AI study),
# 7 (the map). The website shows the core chain:
# weather -> sizing + simulation -> economics -> materials with reasons.
#
# Install once (Anaconda Prompt):  pip install streamlit --default-timeout=100 --retries 10
# Run (Anaconda Prompt, in the folder that holds app.py and the notebook):
#                                  streamlit run app.py

import contextlib
import glob
import io
import json
import math
import os

import matplotlib
matplotlib.use("Agg")          # charts go to files/streamlit, never pop up
import streamlit as st

# the section cells to run, in the notebook's order: (banner text, label)
SECTIONS = [
    ("SECTION 0 -", "1. panel answers"),
    ("SECTION 1 -", "2. weather download (NASA POWER)"),
    ("SECTION 1b",  "3. site climate (25-year averages)"),
    ("SECTION 4a",  "4. materials file, part 1"),
    ("SECTION 4b",  "   materials file, part 2"),
    ("SECTION 4c",  "   materials file, part 3"),
    ("SECTION 4d",  "   materials file, part 4"),
    ("SECTION 4e",  "   materials file, part 5"),
    ("SECTION 4f",  "   materials file, part 6"),
    ("SECTION 4g",  "5. material checks and picks (with the numbers)"),
    ("SECTION 4h",  "6. extra design studies"),
    ("SECTION 2 -", "7. sizing + hour-by-hour year simulation"),
    ("SECTION 5a",  "8. economics engine (loads quietly)"),
    ("SECTION 5b",  "9. economics results"),
]

HERE = os.path.dirname(os.path.abspath(__file__))


def load_notebook_cells(path):
    with open(path, encoding="utf-8") as f:
        nb = json.load(f)
    return ["".join(c.get("source", []))
            for c in nb.get("cells", []) if c.get("cell_type") == "code"]


def find_cell(cells, marker):
    for src in cells:
        head = "\n".join(src.split("\n")[:6])   # banners sit at the top
        if marker in head:
            return src
    return None


def panel_defaults(path):
    # runs ONLY the panel cell to prefill the form with the same values
    try:
        ns = {}
        src = find_cell(load_notebook_cells(path), "SECTION 0 -")
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(src, "panel", "exec"), ns)
        return ns
    except Exception:
        return {}


def run_project(notebook_path, answers):
    # runs the section cells in order; after the panel cell, the owner's
    # form answers replace the panel's example values
    ns = {"__name__": "__main__", "display": lambda *a, **k: None}
    outputs = []
    cells = load_notebook_cells(notebook_path)
    for marker, label in SECTIONS:
        src = find_cell(cells, marker)
        if src is None:
            outputs.append((label, "(this cell was not found in the notebook - skipped)"))
            continue
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile(src, marker, "exec"), ns)
            if marker == "SECTION 0 -":
                ns.update(answers)     # the form overrides the example values
        outputs.append((label, buf.getvalue()))
    return ns, outputs


# ------------------------- the web page -------------------------
st.set_page_config(page_title="Solar heat planner", layout="centered")
st.title("Solar heat planner for factories")
st.write("A factory owner answers the questions below, presses the button, "
         "and the whole class project runs with those answers: live weather, "
         "solar field + storage sizing, economics, and material picks with "
         "the number behind each one.")

candidates = sorted(glob.glob(os.path.join(HERE, "*.ipynb")),
                    key=os.path.getmtime, reverse=True)
default_nb = candidates[0] if candidates else ""
notebook_path = st.text_input("notebook file (same folder as app.py):",
                              value=default_nb)
if not notebook_path or not os.path.exists(notebook_path):
    st.warning("Put app.py in the same folder as the project notebook "
               "(or paste the notebook's full path above).")
    st.stop()

defaults = panel_defaults(notebook_path)


def d(name, fallback):
    return float(defaults.get(name, fallback))


demand = st.number_input("heat demand (MW)", value=d("factory_demand_mw", 10.0))
temp = st.number_input("required temperature (C)",
                       value=d("required_temperature_c", 600.0))
hours = st.number_input("working hours per day", min_value=1.0,
                        max_value=24.0, value=d("daily_operating_hours", 8.0))
start = st.number_input("work starts at hour (0-23)", min_value=0.0,
                        max_value=23.0, value=d("day_start_hour", 8.0))
storage = st.number_input("heat storage (hours)", min_value=0.0,
                          value=d("storage_hours", 8.0))
lat = st.number_input("latitude", value=d("plant_latitude", 30.04),
                      format="%.4f")
lon = st.number_input("longitude", value=d("plant_longitude", 31.23),
                      format="%.4f")
corrosion = st.selectbox("air at the site", ["normal", "coastal", "chemical"],
                         index=["normal", "coastal", "chemical"].index(
                             str(defaults.get("corrosion_level", "normal"))))
budget = st.selectbox("budget", ["low", "medium", "high"],
                      index=["low", "medium", "high"].index(
                          str(defaults.get("budget_level", "medium"))))
st.caption("weather year, solar multiple and system efficiency stay as set "
           "in the panel cell of the notebook.")

if st.button(">> run the whole project", type="primary"):
    answers = dict(factory_demand_mw=demand, required_temperature_c=temp,
                   daily_operating_hours=hours, day_start_hour=start,
                   storage_hours=storage, plant_latitude=lat,
                   plant_longitude=lon, corrosion_level=corrosion,
                   budget_level=budget)
    with st.spinner("Running the whole project - the weather download "
                    "takes a moment ..."):
        try:
            ns, outputs = run_project(notebook_path, answers)
        except Exception as problem:
            st.error("The run failed: " + str(problem))
            st.stop()

    st.success("Done - results below.")
    c1, c2, c3 = st.columns(3)
    c1.metric("mirror area", "{:,.0f} m2".format(ns.get("mirror_area_m2", 0)))
    c2.metric("heat storage", "{:,.0f} MWh".format(ns.get("tes_capacity_mwh", 0)))
    c3.metric("solar fraction", "{:.1f} %".format(ns.get("solar_fraction_pct", 0)))
    res = ns.get("results")
    if isinstance(res, dict) and "lcoh_per_kWh" in res:
        c4, c5, c6 = st.columns(3)
        c4.metric("heat cost (LCOH)",
                  "{:.2f} cents/kWh".format(res["lcoh_per_kWh"] * 100))
        c5.metric("NPV", "{:,.0f} USD".format(res.get("npv", 0)))
        pb = res.get("payback_years")
        if isinstance(pb, (int, float)) and math.isfinite(pb):
            c6.metric("payback", "{:.1f} years".format(pb))
        else:
            c6.metric("payback", "> project lifetime")

    for label, text in outputs:
        show = label.startswith(("5.", "9."))     # picks + economics open
        with st.expander(label, expanded=show):
            st.text(text.strip() if text.strip() else "(printed nothing)")

    # the economics cell also saved two charts and a table next to app.py
    for png, caption in [("tornado.png", "what moves the result most"),
                         ("cashflow.png", "cash flow over the project life")]:
        p = os.path.join(HERE, png)
        if os.path.exists(p):
            st.image(p, caption=caption)
    csv_path = os.path.join(HERE, "results.csv")
    if os.path.exists(csv_path):
        with open(csv_path, "rb") as f:
            st.download_button("download the results table (CSV)",
                               data=f.read(), file_name="results.csv")

    st.info("The mirror-dust (soiling) study and the supplier map stay in "
            "the notebook (cells 3/3b and 7) - the dust screen already "
            "knows the same area, demand and storage values.")
