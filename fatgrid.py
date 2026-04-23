import streamlit as st
import pandas as pd
import io

# ─── Page Config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FatGrid Negotiation Calculator",
    page_icon="💜",
    layout="wide",
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@300;400;500&display=swap');

html, body, [class*="css"] { font-family: 'Syne', sans-serif; }

.stApp {
    background: #0a0a0f;
    color: #f0eeff;
}

/* Hide default streamlit header */
#MainMenu, footer, header { visibility: hidden; }

.hero-eyebrow {
    font-family: 'DM Mono', monospace;
    font-size: 11px;
    letter-spacing: 0.2em;
    color: #a78bfa;
    text-transform: uppercase;
    margin-bottom: 8px;
}
.hero-title {
    font-size: clamp(28px, 4vw, 46px);
    font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(135deg, #f0eeff 0%, #a78bfa 60%, #7c5cfc 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.05;
    margin-bottom: 6px;
}
.hero-sub {
    font-family: 'DM Mono', monospace;
    font-size: 13px;
    color: #7c7a9a;
    margin-bottom: 32px;
}

/* Stat cards */
.stat-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin: 24px 0; }
@media (max-width: 1100px) { .stat-grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 600px)  { .stat-grid { grid-template-columns: repeat(2, 1fr); } }

.stat-card {
    background: #111118;
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 12px;
    padding: 16px 18px;
}
.stat-label {
    font-family: 'DM Mono', monospace;
    font-size: 10px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #7c7a9a;
    margin-bottom: 6px;
}
.stat-val { font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }
.purple { color: #a78bfa; }
.red    { color: #f87171; }
.amber  { color: #fbbf24; }
.green  { color: #22d3a0; }

/* Info box */
.info-box {
    background: #111118;
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 12px;
    padding: 18px 22px;
    margin-bottom: 20px;
    font-family: 'DM Mono', monospace;
    font-size: 12px;
    color: #7c7a9a;
}
.info-box strong { color: #a78bfa; }

/* Section divider */
.divider { height: 1px; background: rgba(255,255,255,0.07); margin: 32px 0; }

/* Streamlit widget overrides */
[data-testid="stFileUploader"] {
    background: #111118 !important;
    border: 1.5px dashed rgba(255,255,255,0.13) !important;
    border-radius: 12px !important;
}
[data-testid="stRadio"] label { color: #a78bfa !important; font-family: 'DM Mono', monospace; font-size: 12px; }
[data-testid="stDownloadButton"] > button {
    background: rgba(34,211,160,0.1) !important;
    color: #22d3a0 !important;
    border: 1px solid rgba(34,211,160,0.3) !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}
[data-testid="stDownloadButton"] > button:hover {
    background: rgba(34,211,160,0.2) !important;
}
</style>
""", unsafe_allow_html=True)


# ─── Commission Tier Tables ──────────────────────────────────────────────────
NORMAL_TIERS = [
    {"max": 20,       "curr": 0.50},
    {"max": 50,       "curr": 0.40},
    {"max": 60,       "curr": 0.30},
    {"max": 100,      "curr": 0.25},
    {"max": 250,      "curr": 0.20},
    {"max": 499,      "curr": 0.15},
    {"max": 700,      "curr": 0.14},
    {"max": float("inf"), "curr": 0.12},
]

FC_TIERS = [
    {"max": 20,       "curr": 1.20},
    {"max": 25,       "curr": 1.00},
    {"max": 35,       "curr": 0.80},
    {"max": 40,       "curr": 0.65},
    {"max": 70,       "curr": 0.55},
    {"max": 100,      "curr": 0.45},
    {"max": 250,      "curr": 0.35},
    {"max": 400,      "curr": 0.25},
    {"max": float("inf"), "curr": 0.20},
]


def get_commission_rate(price: float, tier_type: str) -> float:
    tiers = FC_TIERS if tier_type == "fc" else NORMAL_TIERS
    for t in tiers:
        if price <= t["max"]:
            return t["curr"]
    return 0.20 if tier_type == "fc" else 0.12


def calc_row(row: pd.Series, tier_type: str) -> dict:
    fatgrid    = float(row["fatgrid_price"])
    lp         = float(row["lp_gp_price"])
    comm_rate  = get_commission_rate(fatgrid, tier_type)
    comm_amt   = fatgrid * comm_rate
    cost_price = fatgrid - comm_amt          # FatGrid Cost Price

    opening_offer  = cost_price * 0.80      # Cost − 20% (aggressive start)
    perfect_target = cost_price * 0.90      # Cost − 10% (ideal deal)
    closing_offer  = cost_price * 0.95      # Cost − 5%  (minimum acceptable)
    gap            = fatgrid - cost_price   # = commission amount

    if closing_offer >= lp:
        status = "✅ Below LP/GP"
    elif perfect_target >= lp:
        status = "🟡 Close to LP/GP"
    else:
        status = "🔴 Negotiate Hard"

    return {
        "Website":              row["website"],
        "FatGrid Price":        fatgrid,
        "Comm %":               comm_rate,
        "Comm Amount ($)":      comm_amt,
        "Cost Price ($)":       cost_price,
        "LP/GP Price ($)":      lp,
        "🔴 Opening Offer (-20%)":  opening_offer,
        "🎯 Perfect Target (-10%)": perfect_target,
        "🟢 Closing Offer (-5%)":   closing_offer,
        "Gap / Commission ($)": gap,
        "Status":               status,
    }


def process_csv(df: pd.DataFrame, tier_type: str) -> pd.DataFrame:
    # Normalize column names
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Find required columns flexibly
    col_map = {}
    for col in df.columns:
        if "website" in col or "domain" in col or "site" in col:
            col_map["website"] = col
        elif "fatgrid" in col or "fat_grid" in col:
            col_map["fatgrid_price"] = col
        elif ("lp" in col or "gp" in col) and "fat" not in col:
            col_map["lp_gp_price"] = col

    missing = [k for k in ["website", "fatgrid_price", "lp_gp_price"] if k not in col_map]
    if missing:
        raise ValueError(f"Missing required columns: {missing}. Found: {list(df.columns)}")

    df = df.rename(columns={v: k for k, v in col_map.items()})
    df = df[["website", "fatgrid_price", "lp_gp_price"]].dropna()
    df["fatgrid_price"] = pd.to_numeric(df["fatgrid_price"], errors="coerce")
    df["lp_gp_price"]   = pd.to_numeric(df["lp_gp_price"],   errors="coerce")
    df = df.dropna()

    results = [calc_row(row, tier_type) for _, row in df.iterrows()]
    return pd.DataFrame(results)


def format_currency(val):
    return f"${val:,.2f}"


def format_pct(val):
    return f"{val*100:.0f}%"


def color_status(val):
    if "✅" in str(val):
        return "color: #22d3a0; font-weight: 600;"
    elif "🟡" in str(val):
        return "color: #fbbf24; font-weight: 600;"
    else:
        return "color: #f87171; font-weight: 600;"


def style_dataframe(df: pd.DataFrame):
    def highlight(row):
        styles = [""] * len(row)
        idx = df.columns.tolist()
        styles[idx.index("🔴 Opening Offer (-20%)")] = "color:#f87171;font-weight:600"
        styles[idx.index("🎯 Perfect Target (-10%)")] = "color:#a78bfa;font-weight:600"
        styles[idx.index("🟢 Closing Offer (-5%)")] = "color:#22d3a0;font-weight:600"
        styles[idx.index("Cost Price ($)")] = "color:#a78bfa"
        styles[idx.index("Gap / Commission ($)")] = "color:#fbbf24"
        status_val = row["Status"]
        if "✅" in str(status_val):
            styles[idx.index("Status")] = "color:#22d3a0;font-weight:600"
        elif "🟡" in str(status_val):
            styles[idx.index("Status")] = "color:#fbbf24;font-weight:600"
        else:
            styles[idx.index("Status")] = "color:#f87171;font-weight:600"
        return styles

    return df.style.apply(highlight, axis=1)


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    export = df.copy()
    export["Comm %"] = export["Comm %"].apply(lambda x: f"{x*100:.0f}%")
    for col in ["FatGrid Price", "Comm Amount ($)", "Cost Price ($)", "LP/GP Price ($)",
                "🔴 Opening Offer (-20%)", "🎯 Perfect Target (-10%)", "🟢 Closing Offer (-5%)",
                "Gap / Commission ($)"]:
        export[col] = export[col].apply(lambda x: f"{x:.2f}")
    return export.to_csv(index=False).encode("utf-8")


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_export = df.copy()
        df_export["Comm %"] = df_export["Comm %"].apply(lambda x: f"{x*100:.0f}%")
        df_export.to_excel(writer, index=False, sheet_name="FatGrid Results")

        ws = writer.sheets["FatGrid Results"]
        from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        # Header style
        header_fill = PatternFill("solid", fgColor="1A1A24")
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = Font(bold=True, color="A78BFA", size=10)
            cell.alignment = Alignment(horizontal="center", wrap_text=True)

        # Column colors mapping
        col_colors = {
            "🔴 Opening Offer (-20%)":  "F87171",
            "🎯 Perfect Target (-10%)": "A78BFA",
            "🟢 Closing Offer (-5%)":   "22D3A0",
            "Cost Price ($)":           "A78BFA",
            "Gap / Commission ($)":     "FBBF24",
        }
        headers = [cell.value for cell in ws[1]]

        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            for cell in row:
                h = headers[cell.column - 1]
                if h in col_colors:
                    cell.font = Font(color=col_colors[h], bold=True)
                cell.alignment = Alignment(horizontal="center")

        # Status column coloring
        if "Status" in headers:
            status_col = headers.index("Status") + 1
            for row in ws.iter_rows(min_row=2, max_row=ws.max_row,
                                    min_col=status_col, max_col=status_col):
                for cell in row:
                    val = str(cell.value or "")
                    if "✅" in val:
                        cell.font = Font(color="22D3A0", bold=True)
                    elif "🟡" in val:
                        cell.font = Font(color="FBBF24", bold=True)
                    else:
                        cell.font = Font(color="F87171", bold=True)

        # Auto-width columns
        for i, col in enumerate(ws.columns, 1):
            max_len = max((len(str(c.value or "")) for c in col), default=8)
            ws.column_dimensions[get_column_letter(i)].width = min(max_len + 4, 36)

    return output.getvalue()


# ─── UI ─────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="hero-eyebrow">// commission calculator</div>
<div class="hero-title">FatGrid Negotiation<br>Price Calculator</div>
<div class="hero-sub">Upload CSV → Get negotiation targets → Download results</div>
""", unsafe_allow_html=True)

# Commission type selector
tier_choice = st.radio(
    "Commission Table:",
    options=["Normal Price (GP / LI)", "FC Price (GP / LI)"],
    horizontal=True,
    key="tier_radio",
)
tier_type = "fc" if "FC" in tier_choice else "normal"

# CSV format hint
st.markdown("""
<div class="info-box">
  <strong>📋 Required CSV Columns:</strong><br><br>
  <code>website</code> — Domain name &nbsp;|&nbsp;
  <code>fatgrid_price</code> — FatGrid price (includes commission) &nbsp;|&nbsp;
  <code>lp_gp_price</code> — Your LP / GP price<br><br>
  <strong>Sample:</strong><br>
  <code>website,fatgrid_price,lp_gp_price</code><br>
  <code>acraftedpassion.com,96,100</code><br>
  <code>collegecures.com,36,60</code><br>
  <code>oldhousetonewhome.net,189,200</code>
</div>
""", unsafe_allow_html=True)

# Negotiation logic explanation
st.markdown("""
<div class="info-box">
  <strong>🧮 Negotiation Logic:</strong><br><br>
  <strong style="color:#a78bfa">Cost Price</strong> = FatGrid Price − Commission<br>
  <strong style="color:#f87171">🔴 Opening Offer</strong> = Cost Price × 0.80 &nbsp;(Cost − 20% | Aggressive Start)<br>
  <strong style="color:#a78bfa">🎯 Perfect Target</strong> = Cost Price × 0.90 &nbsp;(Cost − 10% | Ideal Deal)<br>
  <strong style="color:#22d3a0">🟢 Closing Offer</strong> = Cost Price × 0.95 &nbsp;(Cost − 5% | Minimum Acceptable)
</div>
""", unsafe_allow_html=True)

# File uploader
uploaded_file = st.file_uploader(
    "Upload your CSV file",
    type=["csv"],
    help="CSV must have: website, fatgrid_price, lp_gp_price",
)

if uploaded_file:
    try:
        df_raw = pd.read_csv(uploaded_file)
        result_df = process_csv(df_raw, tier_type)

        n = len(result_df)
        total_comm     = result_df["Gap / Commission ($)"].sum()
        avg_cost       = result_df["Cost Price ($)"].mean()
        avg_opening    = result_df["🔴 Opening Offer (-20%)"].mean()
        avg_perfect    = result_df["🎯 Perfect Target (-10%)"].mean()
        avg_closing    = result_df["🟢 Closing Offer (-5%)"].mean()

        # Stats cards
        st.markdown(f"""
        <div class="stat-grid">
          <div class="stat-card">
            <div class="stat-label">Total Sites</div>
            <div class="stat-val purple">{n}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Total FatGrid Commission</div>
            <div class="stat-val red">${total_comm:,.2f}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Avg Cost Price</div>
            <div class="stat-val amber">${avg_cost:,.2f}</div>
          </div>
          <div class="stat-card" style="border-color:rgba(248,113,113,0.3)">
            <div class="stat-label">🔴 Avg Opening Offer</div>
            <div class="stat-val red">${avg_opening:,.2f}</div>
          </div>
          <div class="stat-card" style="border-color:rgba(124,92,252,0.3)">
            <div class="stat-label">🎯 Avg Perfect Target</div>
            <div class="stat-val purple">${avg_perfect:,.2f}</div>
          </div>
          <div class="stat-card" style="border-color:rgba(34,211,160,0.3)">
            <div class="stat-label">🟢 Avg Closing Offer</div>
            <div class="stat-val green">${avg_closing:,.2f}</div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        # Results table
        st.markdown(f"### Results — {n} site{'s' if n != 1 else ''} · {tier_choice}")

        display_df = result_df.copy()
        display_df["Comm %"]           = display_df["Comm %"].apply(format_pct)
        display_df["FatGrid Price"]    = display_df["FatGrid Price"].apply(format_currency)
        display_df["Comm Amount ($)"]  = display_df["Comm Amount ($)"].apply(format_currency)
        display_df["Cost Price ($)"]   = display_df["Cost Price ($)"].apply(format_currency)
        display_df["LP/GP Price ($)"]  = display_df["LP/GP Price ($)"].apply(format_currency)
        display_df["🔴 Opening Offer (-20%)"]  = display_df["🔴 Opening Offer (-20%)"].apply(format_currency)
        display_df["🎯 Perfect Target (-10%)"] = display_df["🎯 Perfect Target (-10%)"].apply(format_currency)
        display_df["🟢 Closing Offer (-5%)"]   = display_df["🟢 Closing Offer (-5%)"].apply(format_currency)
        display_df["Gap / Commission ($)"]     = display_df["Gap / Commission ($)"].apply(format_currency)

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Website":              st.column_config.TextColumn("Website", width="medium"),
                "FatGrid Price":        st.column_config.TextColumn("FatGrid Price"),
                "Comm %":               st.column_config.TextColumn("Comm %"),
                "Comm Amount ($)":      st.column_config.TextColumn("Comm $"),
                "Cost Price ($)":       st.column_config.TextColumn("Cost Price 💜"),
                "LP/GP Price ($)":      st.column_config.TextColumn("LP/GP Price"),
                "🔴 Opening Offer (-20%)":  st.column_config.TextColumn("🔴 Opening\n(-20%)"),
                "🎯 Perfect Target (-10%)": st.column_config.TextColumn("🎯 Perfect\n(-10%)"),
                "🟢 Closing Offer (-5%)":   st.column_config.TextColumn("🟢 Closing\n(-5%)"),
                "Gap / Commission ($)": st.column_config.TextColumn("Gap / Comm $"),
                "Status":               st.column_config.TextColumn("Status"),
            },
            height=min(40 + n * 38, 600),
        )

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        # Download buttons
        st.markdown("### 📥 Download Results")
        col1, col2 = st.columns([1, 1])

        csv_bytes   = to_csv_bytes(result_df)
        excel_bytes = to_excel_bytes(result_df)

        with col1:
            st.download_button(
                label="⬇️ Download as CSV",
                data=csv_bytes,
                file_name="fatgrid_negotiation_results.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with col2:
            st.download_button(
                label="⬇️ Download as Excel (.xlsx)",
                data=excel_bytes,
                file_name="fatgrid_negotiation_results.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

    except Exception as e:
        st.error(f"❌ Error processing CSV: {e}")
        st.info("Please make sure your CSV has: `website`, `fatgrid_price`, `lp_gp_price` columns.")

else:
    st.markdown("""
    <div style="text-align:center; padding:40px; background:#111118; border:1.5px dashed rgba(255,255,255,0.1); border-radius:16px; color:#7c7a9a; font-family:'DM Mono',monospace; font-size:13px;">
        📂 Upload a CSV file above to see your negotiation targets
    </div>
    """, unsafe_allow_html=True)
