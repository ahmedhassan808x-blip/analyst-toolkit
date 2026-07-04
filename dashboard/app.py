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

import os
try:
    for _k in ("ANTHROPIC_API_KEY", "FMP_API_KEY"):
        if _k in st.secrets:
            os.environ[_k] = st.secrets[_k]
except Exception:
    pass  # no secrets file (local run) — tools fall back to .env files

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
    "5 · Valuation",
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
            st.warning("Live data fetch is rate-limited on cloud hosting "
                       "(Yahoo Finance blocks datacenter IPs). Showing the "
                       "latest cached run below — clone the repo to run live.")
            with st.expander("Run log"):
                st.code(log)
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
            width="stretch", height=420)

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


# ----------------------------------------------------------- valuation ----
elif page.startswith("5"):
    import sys as _sys
    _sys.path.insert(0, str(TOOLS_VAL := ROOT / "valuation-engine"))
    import compute as C

    st.title("Valuation — Live Analysis")
    st.caption("Trading comps + 5-yr DCF + football field for any US-listed "
               "non-financial company. Data: Financial Modeling Prep. "
               "Adjust assumptions below — everything recalculates.")

    c1, c2 = st.columns([1, 2])
    ticker = c1.text_input("Ticker", "ADBE").upper().strip()
    peers_in = c2.text_input("Peers (comma-separated)", "CRM,MSFT,ORCL,INTU")

    if st.button("Run valuation", type="primary") and ticker:
        try:
            from fmp_data import get_target_data_fmp, get_peer_data_fmp
            with st.spinner(f"Fetching {ticker} + peers from FMP..."):
                tgt = get_target_data_fmp(ticker)
                peers = get_peer_data_fmp(
                    [p.strip() for p in peers_in.split(",") if p.strip()])
            st.session_state["val_tgt"], st.session_state["val_peers"] = tgt, peers
        except Exception as e:
            st.error(f"Data fetch failed: {e}")
            st.info("Check the ticker is US-listed, peers are valid, and an "
                    "FMP_API_KEY is configured (free at financialmodelingprep.com).")

    if "val_tgt" in st.session_state:
        tgt, peers = st.session_state["val_tgt"], st.session_state["val_peers"]
        base = C.default_assumptions(tgt)

        with st.expander("Assumptions (defaults seeded from actuals — challenge them)"):
            a1, a2, a3 = st.columns(3)
            g1 = a1.slider("Rev growth Yr1", -0.10, 0.40, float(base.g_y1), 0.005, format="%.1%%")
            g5 = a1.slider("Rev growth Yr5 (fade to)", 0.00, 0.10, float(base.g_y5), 0.005, format="%.1%%")
            m1 = a2.slider("EBIT margin Yr1", 0.0, 0.6, float(base.margin_y1), 0.005, format="%.1%%")
            m5 = a2.slider("EBIT margin Yr5", 0.0, 0.6, float(base.margin_y5), 0.005, format="%.1%%")
            gt = a3.slider("Terminal growth", 0.00, 0.04, float(base.g_term), 0.0025, format="%.2%%")
            dw = a3.slider("Debt weight (WACC)", 0.0, 0.5, float(base.debt_w), 0.05, format="%.0%%")
        a = C.Assumptions(g_y1=g1, g_y5=g5, margin_y1=m1, margin_y5=m5,
                          tax=base.tax, dna_pct=base.dna_pct,
                          capex_pct=base.capex_pct, nwc_pct=base.nwc_pct,
                          rf=base.rf, erp=base.erp, kd=base.kd,
                          debt_w=dw, g_term=gt)

        d = C.dcf(tgt, a)
        sens = C.sensitivity(tgt, a)
        comps = C.comps_implied(tgt, peers)
        ff = C.football_field(tgt, d, sens, comps)

        st.subheader(f"{tgt['name']} ({tgt['ticker']})")
        m1c, m2c, m3c, m4c = st.columns(4)
        m1c.metric("Current price", f"${tgt['price']:,.2f}")
        m2c.metric("DCF value / share", f"${d['per_share']:,.2f}",
                   f"{d['upside']:+.1%} vs price")
        m3c.metric("WACC", f"{d['wacc']:.2%}")
        m4c.metric("Enterprise value", f"${d['ev']/1000:,.1f}bn")

        # Football field
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(9, 0.6 * len(ff) + 1))
        labels = [r["method"] for r in ff][::-1]
        lows = [r["low"] for r in ff][::-1]
        highs = [r["high"] for r in ff][::-1]
        ax.barh(labels, [h - l for l, h in zip(lows, highs)], left=lows,
                color="#1F3864", height=0.5)
        ax.axvline(tgt["price"], color="#C00000", lw=2, ls="--",
                   label=f"Price ${tgt['price']:,.0f}")
        ax.axvline(d["per_share"], color="#2E7D32", lw=2,
                   label=f"DCF ${d['per_share']:,.0f}")
        ax.set_xlabel("Implied value per share ($)")
        ax.legend(loc="lower right", fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        st.pyplot(fig)

        left, right = st.columns(2)
        with left:
            st.markdown("**Peer multiples**")
            st.dataframe(pd.DataFrame(peers).set_index("ticker")
                         [["name", "ev_ebitda", "ev_revenue", "pe_fwd"]]
                         .rename(columns={"name": "Company", "ev_ebitda": "EV/EBITDA",
                                          "ev_revenue": "EV/Rev", "pe_fwd": "P/E"})
                         .style.format({"EV/EBITDA": "{:.1f}x", "EV/Rev": "{:.1f}x",
                                        "P/E": "{:.1f}x"}, na_rep="n/a"),
                         width="stretch")
        with right:
            st.markdown("**Sensitivity — value/share (WACC × terminal g)**")
            sdf = pd.DataFrame(sens["grid"],
                               index=[f"{w:.1%}" for w in sens["wacc_axis"]],
                               columns=[f"{g:.2%}" for g in sens["g_axis"]])
            st.dataframe(sdf.style.background_gradient(cmap="RdYlGn", axis=None)
                         .format("${:,.0f}", na_rep="n/m"), width="stretch")

        st.markdown("**5-year FCFF build ($mm)**")
        rows = d["rows"]
        fdf = pd.DataFrame({"Revenue": rows["revenue"], "Growth": rows["growth"],
                            "EBIT": rows["ebit"], "Margin": rows["margin"],
                            "NOPAT": rows["nopat"], "D&A": rows["dna"],
                            "Capex": rows["capex"], "ΔNWC": rows["dnwc"],
                            "FCF": rows["fcf"]},
                           index=[f"Year {t}" for t in range(1, 6)]).T
        st.dataframe(fdf.style.format(lambda v: f"{v:.1%}" if abs(v) < 1
                                      else f"{v:,.0f}"), width="stretch")

        # Excel download — same inputs, full live-formula model
        from model_builder import build_model
        import tempfile, os as _os
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tf:
            build_model(tgt, [{"ticker": tgt["ticker"], "name": tgt["name"],
                               "mkt_cap": (tgt["shares"] or 0) * (tgt["price"] or 0),
                               "ev": None, "ev_ebitda": None, "ev_revenue": None,
                               "pe_fwd": None}] + peers, tf.name)
            data = open(tf.name, "rb").read()
            _os.unlink(tf.name)
        st.download_button("⬇ Download full Excel model (live formulas)",
                           data, file_name=f"{tgt['ticker']}_valuation.xlsx")
        st.caption("The Excel model uses the *default* assumptions from actuals; "
                   "yellow cells inside let you replicate any scenario above.")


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
