"""
Valuation Engine
Usage:
    python3 valuation.py ADBE --peers CRM,MSFT,ORCL,INTU

Output: TICKER_valuation.xlsx — a live Excel model:
  Assumptions (blue inputs) | Comps | DCF + sensitivity | Summary football field

Change any blue/yellow input on the Assumptions tab and the whole model
recalculates — that's the point. The Python builds the model; Excel runs it.
"""

import argparse

from data_layer import get_target_data, get_peer_data
from model_builder import build_model

DEFAULT_PEERS = {
    "ADBE": ["CRM", "MSFT", "ORCL", "INTU"],
    "NVDA": ["AMD", "AVGO", "QCOM", "INTC"],
    "JPM": ["BAC", "GS", "MS", "WFC"],
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ticker")
    p.add_argument("--peers", help="comma-separated peers, e.g. CRM,MSFT,ORCL")
    args = p.parse_args()
    ticker = args.ticker.upper()
    peers_list = (args.peers.split(",") if args.peers
                  else DEFAULT_PEERS.get(ticker))
    if not peers_list:
        print("No default peers for this ticker — pass --peers TICK1,TICK2,...")
        return

    print(f"Fetching {ticker} financials ...")
    tgt = get_target_data(ticker)
    if not tgt["revenue"]:
        print("Could not retrieve historical financials — aborting.")
        return
    print(f"  {len(tgt['years'])} years of history ✓")

    print(f"Fetching peer multiples ({', '.join(peers_list)}) ...")
    peers = get_peer_data(peers_list)

    out = f"{ticker}_valuation.xlsx"
    build_model(tgt, peers, out)
    print(f"\nSaved -> {out}")
    print("Open the Assumptions tab first: yellow cells are the key inputs "
          "to challenge. The model is live — changes flow through everything.")


if __name__ == "__main__":
    main()
