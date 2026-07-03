"""
Equity Research Terminal — dashboard for the four analyst tools.

Run:
    streamlit run app.py

Expects this folder layout (dashboard is a sibling of the tools):

    analyst-toolkit/
        stock-screener/
        tear-sheet/
        filings-analyzer/
        portfolio-monitor/
        dashboard/          <- this app
"""

import subprocess
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
TOOLS = {
    "screener": ROOT / "stock-screener",
    "tearsheet": ROOT / "tear-sheet",
    "filings": ROOT / "filings-analyzer",
    "monitor": ROOT / "portfolio-monitor",
}

st.set_page_config(page_title="Equity Research Terminal",
                   page_icon="📈", layout="wide")


# ------------------------------------------------------------- helpers ----
def run_tool(folder: Path, args: list[str], timeout: int = 600):
    """Run a tool script in its own folder; return (ok, combined_output)."""
    try:
        proc = subprocess.run(
            [sys.executable] + args,
            cwd=folder, capture_output=True, text=True, timeout=timeout)
        out = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
        return proc.returncode == 0, out.strip()
    except subprocess.TimeoutExpired:
        return False, "Timed out."
    except Exception as e:
        return False, str(e)


def missing_tools():
    return [name for name, p in TOOLS.items() if not p.exists()]


def show_markdown_file(path: Path):
    if path.exists():
        st.markdown(path.read_text())
        st.download_button("Download this report (.md)", path.read_text(),
                           file_name=path.name)
    else:
        st.info("No report generated yet.")


# -------------------------------------------------------------- layout ----
st.sidebar.title("📈 Research Terminal")
page = st.sidebar.radio("Workflow stage", [
    "1 · Screener",
    "2 · Tear Sheet",
    "3 · Filings Analyzer",
    "4 · Portfolio Monitor",
    "About",
])
st.sidebar.markdown("---")
st.sidebar.caption("Screen → Triage → Diligence → Monitor. "
                   "Built by Ahmed Eldemerdash.")

miss = missing_tools()
if miss:
    st.error(f"Tool folders not found next to dashboard/: {', '.join(miss)}. "
             "Check the folder layout in the README.")
    st.stop()


# ------------------------------------------------------------ screener ----
if page.startswith("1"):
    st.title("Multi-Factor Screener")
    st.caption("Ranks the universe on Value · Quality · Growth · Momentum "
               "(percentile-rank composite). Edit universe & weights in "
               "stock-screener/config.py")

    if st.button("Run screener", type="primary"):
        with st.spinner("Fetching data and scoring (first run ~1 min)..."):
            ok, log = run_tool(TOOLS["screener"], ["screener.py"])
        if not ok:
            st.error("Screener failed"); st.code(log); st.stop()
        st.session_state["screener_ran"] = True

    xlsx = TOOLS["screener"] / "screener_output.xlsx"
    if xlsx.exists():
        df = pd.read_excel(xlsx, index_col=0)
        c1, c2, c3 = st.columns(3)
        c1.metric("Names ranked", len(df))
        c2.metric("Top name", df.index[0])
        c3.metric("Top composite", f"{df['composite_score'].iloc[0]:.1f}")

        st.subheader("Ranked universe")
        st.dataframe(
            df.style.background_gradient(subset=["composite_score"],
                                         cmap="RdYlGn"),
            use_container_width=True, height=420)

        st.subheader("Factor profile — top 10")
        top = df.head(10)[["score_value", "score_quality",
                           "score_growth", "score_momentum"]]
        top.columns = ["Value", "Quality", "Growth", "Momentum"]
        st.bar_chart(top)

        st.info("Reading the chart: disagreement between factors is where "
                "ideas live — high Value + low Momentum = contrarian "
                "candidate → run its Tear Sheet next.")
    else:
        st.info("No output yet — hit Run screener.")


# ----------------------------------------------------------- tearsheet ----
elif page.startswith("2"):
    st.title("AI Tear Sheet")
    st.caption("One-page triage: profile, trends, peers, AI bull/bear. "
               "The one-pager that decides if an idea deserves a deep dive.")

    c1, c2 = st.columns([1, 2])
    ticker = c1.text_input("Ticker", "ADBE").upper().strip()
    peers = c2.text_input("Peers (optional, comma-separated)",
                          placeholder="CRM,MSFT,ORCL,INTU")

    if st.button("Generate tear sheet", type="primary") and ticker:
        args = ["tearsheet.py", ticker]
        if peers.strip():
            args += ["--peers", peers.strip()]
        with st.spinner(f"Building {ticker} tear sheet..."):
            ok, log = run_tool(TOOLS["tearsheet"], args)
        if not ok:
            st.error("Failed"); st.code(log)
        with st.expander("Run log"):
            st.code(log)

    show_markdown_file(TOOLS["tearsheet"] / f"{ticker}_tearsheet.md")


# ------------------------------------------------------------- filings ----
elif page.startswith("3"):
    st.title("SEC Filings Analyzer")
    st.caption("Reads Risk Factors & MD&A from EDGAR. Red-flag scan of the "
               "latest filing, or diff of risk language across two filings. "
               "US-listed names only.")

    c1, c2, c3 = st.columns(3)
    ticker = c1.text_input("Ticker", "ADBE").upper().strip()
    form = c2.selectbox("Form", ["10-K", "10-Q"])
    mode = c3.selectbox("Mode", ["Red-flag scan", "Risk-factor diff"])

    if st.button("Analyze filing", type="primary") and ticker:
        args = ["filings.py", ticker, "--form", form]
        if mode == "Risk-factor diff":
            args.append("--diff")
        with st.spinner("Downloading from EDGAR and analyzing (1-2 min)..."):
            ok, log = run_tool(TOOLS["filings"], args)
        if not ok:
            st.error("Failed"); st.code(log)
        with st.expander("Run log"):
            st.code(log)

    suffix = "riskdiff" if mode == "Risk-factor diff" else "analysis"
    show_markdown_file(TOOLS["filings"] / f"{ticker}_{form}_{suffix}.md")


# ------------------------------------------------------------- monitor ----
elif page.startswith("4"):
    st.title("Portfolio Monitor — Morning Brief")
    st.caption("Checks every watchlist name against its WRITTEN thesis: "
               "price action, new SEC filings, headlines, AI triage. "
               "Edit portfolio-monitor/watchlist.py to change names/theses.")

    if st.button("Run morning brief", type="primary"):
        with st.spinner("Collecting and triaging..."):
            ok, log = run_tool(TOOLS["monitor"], ["monitor.py"])
        if not ok:
            st.error("Failed"); st.code(log)
        with st.expander("Run log"):
            st.code(log)

    show_markdown_file(TOOLS["monitor"] / "morning_brief.md")


# --------------------------------------------------------------- about ----
else:
    st.title("About this terminal")
    st.markdown("""
This app fronts four tools that replicate a fund analyst's workflow:

| Stage | Tool | What it answers |
|---|---|---|
| **Screen** | Multi-factor screener | *Which names deserve a look?* |
| **Triage** | AI tear sheet | *Is this idea worth a deep dive?* |
| **Diligence** | SEC filings analyzer | *What is management actually disclosing?* |
| **Monitor** | Portfolio monitor | *Did anything happen that bears on my thesis?* |

Each tool also runs standalone from the terminal — this dashboard just
orchestrates them. Data: Yahoo Finance + SEC EDGAR. Analysis layer:
Claude API, prompted to cite specific numbers and flag its own limits.

**Design principle:** tools direct attention; the human makes the call.
Every AI output is labeled, grounded in retrieved data, and ends in
questions a diligent analyst still has to answer.

Built by **Ahmed Eldemerdash** — [ahmedhassan808x@gmail.com](mailto:ahmedhassan808x@gmail.com)
""")
