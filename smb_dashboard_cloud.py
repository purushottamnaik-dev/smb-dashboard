
import streamlit as st
import pandas as pd
import json
from datetime import datetime
import os

st.set_page_config(
    page_title="SMB Executive Dashboard",
    page_icon="📊",
    layout="wide"
)

st.html("""
<style>
body, .stApp { background: linear-gradient(135deg,#667eea 0%,#764ba2 100%) !important; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top:0.5rem !important; }
.smb-header {
    background:rgba(255,255,255,0.96); border-radius:14px;
    text-align:center; padding:20px 10px 12px; margin-bottom:14px;
    box-shadow:0 4px 20px rgba(0,0,0,.10); border-bottom:3px solid #667eea;
}
.smb-header h1 {
    font-size:2.2em; font-weight:300; margin:0 0 4px;
    background:linear-gradient(135deg,#667eea,#764ba2);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.smb-header p { color:#6c757d; font-size:1em; margin:0; }
.scard { border-radius:14px; padding:20px 22px; margin-bottom:14px;
         box-shadow:0 6px 20px rgba(0,0,0,.13); color:white; }
.scard.payu     { background:linear-gradient(135deg,#28a745,#20c997); }
.scard.cashfree { background:linear-gradient(135deg,#007bff,#6610f2); }
.scard.digio    { background:linear-gradient(135deg,#fd7e14,#e83e8c); }
.scard-title    { font-size:1.15em; font-weight:600; margin-bottom:14px; }
.scard-grid     { display:grid; grid-template-columns:repeat(4,1fr); gap:12px; }
.scard-item     { text-align:center; }
.scard-label    { font-size:.72em; opacity:.8; text-transform:uppercase; letter-spacing:.4px; margin-bottom:3px; }
.scard-value    { font-size:1.55em; font-weight:700; }
.scard-sub      { font-size:.72em; opacity:.65; }
.sec-head { font-size:1.2em; font-weight:600; color:#2c3e50;
            padding:8px 0; margin:18px 0 10px; border-bottom:3px solid #667eea; }
.sub-head { font-size:1.05em; font-weight:600; color:#495057;
            padding-top:16px; margin:18px 0 10px; border-top:2px solid #e9ecef; }
.alert-ok  { background:linear-gradient(135deg,#28a745,#20c997); color:white;
             padding:10px 16px; border-radius:8px; margin:8px 0; font-weight:600; }
.alert-err { background:linear-gradient(135deg,#dc3545,#c82333); color:white;
             padding:10px 16px; border-radius:8px; margin:8px 0; font-weight:600; }
.cbox     { border-radius:12px; padding:18px; background:white; box-shadow:0 4px 14px rgba(0,0,0,.09); }
.cbox.sys { border:2px solid #28a745; background:linear-gradient(135deg,rgba(40,167,69,.05),white); }
.cbox.prt { border:2px solid #007bff; background:linear-gradient(135deg,rgba(0,123,255,.05),white); }
.cbox-head { display:flex; align-items:center; gap:8px; font-weight:600; font-size:1em; margin-bottom:14px; }
.ico { width:26px; height:26px; border-radius:50%; display:inline-flex; align-items:center;
       justify-content:center; color:white; font-weight:700; font-size:.8em; flex-shrink:0; }
.ico.s{background:#28a745;} .ico.p{background:#007bff;}
.ico.b{background:#6f42c1;} .ico.c{background:#17a2b8;} .ico.d{background:#fd7e14;}
.srow { border-radius:9px; padding:11px; margin-bottom:9px;
        background:rgba(248,249,250,.9); border-left:4px solid #667eea; }
.srow-name { font-weight:600; font-size:.88em; color:#2c3e50;
             margin-bottom:7px; display:flex; align-items:center; gap:6px; }
.sdot { width:9px; height:9px; border-radius:50%; display:inline-block; flex-shrink:0; }
.srow-grid { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.mbox { background:white; border-radius:6px; padding:8px 11px;
        box-shadow:0 1px 4px rgba(0,0,0,.07); border:1px solid #e9ecef; }
.mbox.cnt { border-left:4px solid #17a2b8; }
.mbox.amt { border-left:4px solid #28a745; }
.mbox-lbl { font-size:.7em; color:#6c757d; text-transform:uppercase; letter-spacing:.3px; margin-bottom:1px; }
.mbox-val { font-size:1em; font-weight:700; }
.mbox.cnt .mbox-val { color:#17a2b8; }
.mbox.amt .mbox-val { color:#28a745; }
.no-data { text-align:center; color:#aaa; font-style:italic; padding:16px; }
.src-badge { background:rgba(255,255,255,.9); border-radius:8px; padding:6px 14px;
             font-size:.82em; color:#495057; margin-bottom:12px; display:inline-block; }
div[data-testid="stTabs"] button {
    font-size:1em !important; font-weight:600 !important; padding:12px 24px !important; }
div[data-testid="stTabs"] button[aria-selected="true"] {
    background:linear-gradient(135deg,#667eea,#764ba2) !important;
    color:white !important; border-radius:8px !important; }
</style>
""")

STATUS_COLORS = {
    'Matched':'#28a745','Unmatched':'#dc3545','Rejected':'#ffc107',
    'Manual Payment Posting':'#17a2b8','Foreclosure':'#fd7e14',
    'Manual Refund':'#6f42c1','Rejected Reversal':'#e83e8c',
    'Closed - Top Up':'#20c997','Manual Foreclosure':'#6c757d',
    'Loan Cancelled':'#495057','Excess Entry':'#adb5bd',
    'Payment Reverse Credit':'#007bff','Payment Reverse Debit':'#343a40',
}

def fmt(n, currency=False):
    if n is None or (isinstance(n, float) and n != n): return '-'
    n = float(n); p = '₹' if currency else ''
    if n >= 1e7:  return f"{p}{n/1e7:.2f}Cr"
    if n >= 1e5:  return f"{p}{n/1e5:.2f}L"
    if n >= 1e3:  return f"{p}{n/1e3:.1f}K"
    return f"{p}{n:,.0f}"

EXCEL_FILE = 'smb_data_input.xlsx'
JSON_FILE  = 'dashboard_data.json'
SHEET_MAP  = {
    'phonepe_main':      'PhonePe_Main',
    'bharatpe_general':  'BharatPe_General',
    'bharatpe_cashfree': 'BharatPe_Cashfree',
    'bharatpe_digio':    'BharatPe_Digio',
    'paytm_main':        'Paytm_Main',
    'paytm_cashfree':    'Paytm_Cashfree',
    'paytm_digio':       'Paytm_Digio',
}

@st.cache_data(ttl=30)
def load_data():
    out = {}
    source = ''
    if os.path.exists(EXCEL_FILE):
        source = f'📊 Live Excel: {EXCEL_FILE}'
        for key, sheet in SHEET_MAP.items():
            try:
                df = pd.read_excel(EXCEL_FILE, sheet_name=sheet)
                df['Date'] = pd.to_datetime(df['Date'], dayfirst=True, errors='coerce').dt.normalize()
                df = df.dropna(subset=['Date'])
                for col in df.columns:
                    if col not in ('Date','Status'):
                        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
                out[key] = df
            except:
                out[key] = pd.DataFrame()
        valid = [df['Date'] for df in out.values()
                 if isinstance(df, pd.DataFrame) and not df.empty]
        if valid:
            all_dates = pd.concat(valid).dropna()
            out['metadata'] = {
                'min_date': all_dates.min().strftime('%Y-%m-%d'),
                'max_date': all_dates.max().strftime('%Y-%m-%d'),
            }
        else:
            out['metadata'] = {'min_date':'2026-04-01','max_date':'2026-04-27'}
    elif os.path.exists(JSON_FILE):
        source = '📄 JSON data'
        with open(JSON_FILE) as f:
            raw = json.load(f)
        for key, val in raw.items():
            if isinstance(val, list) and val:
                df = pd.DataFrame(val)
                df['Date'] = pd.to_datetime(df['Date'], dayfirst=True, errors='coerce').dt.normalize()
                out[key] = df
            else:
                out[key] = val
    else:
        st.error("❌ No data file found.")
        st.stop()
    return out, source

ALL, DATA_SOURCE = load_data()

def filt(key, s, e):
    df = ALL.get(key)
    if not isinstance(df, pd.DataFrame) or df.empty: return pd.DataFrame()
    return df[(df['Date'] >= pd.Timestamp(s)) & (df['Date'] <= pd.Timestamp(e))]

def calc(df, cc, ac):
    if df.empty: return dict(mc=0, ma=0.0, rate=0.0, uc=0)
    M = df[df['Status']=='Matched']
    U = df[df['Status']=='Unmatched']
    mc  = float(M[cc].sum())  if cc in df.columns else 0.0
    ma  = float(M[ac].sum())  if ac in df.columns else 0.0
    tot = float(df[cc].sum()) if cc in df.columns else 0.0
    uc  = float(U[cc].sum())  if cc in df.columns else 0.0
    return dict(mc=mc, ma=ma, rate=(mc/tot*100) if tot else 0.0, uc=uc)

def summary_card(title, icon, m, cls):
    st.html(f"""
    <div class="scard {cls}">
      <div class="scard-title">{icon} {title}</div>
      <div class="scard-grid">
        <div class="scard-item">
          <div class="scard-label">Total Transactions</div>
          <div class="scard-value">{fmt(m['mc'])}</div>
          <div class="scard-sub">Matched Records</div>
        </div>
        <div class="scard-item">
          <div class="scard-label">Total Amount</div>
          <div class="scard-value">{fmt(m['ma'],True)}</div>
          <div class="scard-sub">Matched Value</div>
        </div>
        <div class="scard-item">
          <div class="scard-label">Match Rate</div>
          <div class="scard-value">{m['rate']:.1f}%</div>
          <div class="scard-sub">Reconciliation Success</div>
        </div>
        <div class="scard-item">
          <div class="scard-label">Unmatched</div>
          <div class="scard-value">{fmt(m['uc'])}</div>
          <div class="scard-sub">Pending Records</div>
        </div>
      </div>
    </div>""")

def breakdown(df, cc, ac):
    if df.empty: return {}
    res = {}
    for status, grp in df.groupby('Status', sort=False):
        c = float(grp[cc].sum()) if cc in df.columns else 0.0
        a = float(grp[ac].sum()) if ac in df.columns else 0.0
        res[status] = (c, a)
    return res

def render_box(bd, box_cls, ico_cls, ico_ltr, title):
    rows = ""
    if not bd:
        rows = '<div class="no-data">No data for selected date range</div>'
    else:
        for status, (c, a) in bd.items():
            col = STATUS_COLORS.get(status,'#667eea')
            rows += f"""
            <div class="srow" style="border-left-color:{col}">
              <div class="srow-name">
                <span class="sdot" style="background:{col}"></span>{status}
              </div>
              <div class="srow-grid">
                <div class="mbox cnt"><div class="mbox-lbl">Count</div>
                  <div class="mbox-val">{fmt(c)}</div></div>
                <div class="mbox amt"><div class="mbox-lbl">Amount</div>
                  <div class="mbox-val">{fmt(a,True)}</div></div>
              </div>
            </div>"""
    st.html(f"""
    <div class="cbox {box_cls}">
      <div class="cbox-head"><span class="ico {ico_cls}">{ico_ltr}</span>{title}</div>
      {rows}
    </div>""")

def show_alert(bd1, bd2):
    disc = any(
        round(float(bd1.get(s,(0,0))[0])) != round(float(bd2.get(s,(0,0))[0]))
        for s in set(list(bd1)+list(bd2))
    )
    cls = "alert-err" if disc else "alert-ok"
    msg = ("⚠️ Discrepancy detected between system and partner reports"
           if disc else "✅ Perfect match between system and partner reports")
    st.html(f'<div class="{cls}">{msg}</div>')

def section(heading, df, lcc, lac, rcc, rac,
            lico, lltr, ltit, rico, rltr, rtit, sub=False):
    st.html(f'<div class="{"sub-head" if sub else "sec-head"}">{heading}</div>')
    bl = breakdown(df, lcc, lac)
    br = breakdown(df, rcc, rac)
    show_alert(bl, br)
    c1, c2 = st.columns(2, gap="medium")
    with c1: render_box(bl, "sys", lico, lltr, ltit)
    with c2: render_box(br, "prt", rico, rltr, rtit)

# ── Page ───────────────────────────────────────────────────────────────────────
st.html("""
<div class="smb-header">
  <h1>SMB Executive Dashboard</h1>
  <p>Product-Specific Reconciliation Analytics</p>
</div>""")
st.html(f'<div class="src-badge">🔄 {DATA_SOURCE}  •  auto-refreshes every 30s</div>')

meta     = ALL.get('metadata',{})
min_date = datetime.strptime(meta.get('min_date','2026-04-01'),'%Y-%m-%d').date()
max_date = datetime.strptime(meta.get('max_date','2026-04-27'),'%Y-%m-%d').date()

c1,c2,c3,c4 = st.columns([2,2,1,1])
with c1: start = st.date_input("📅 Start Date", value=min_date, min_value=min_date, max_value=max_date)
with c2: end   = st.date_input("📅 End Date",   value=max_date, min_value=min_date, max_value=max_date)
with c3:
    if st.button("🔄 Apply Filter", type="primary", use_container_width=True):
        st.cache_data.clear(); st.rerun()
with c4:
    if st.button("🔄 Reset", use_container_width=True):
        st.cache_data.clear(); st.rerun()

if start > end:
    st.error("❌ Start date must be before End date."); st.stop()

tab1, tab2, tab3 = st.tabs(["📱 PhonePe","💳 BharatPe","🏪 Paytm"])

with tab1:
    df = filt('phonepe_main', start, end)
    summary_card("PayU Settlement View","💳", calc(df,'PayU_Count','PayU_Amount'),"payu")
    section("🔍 PayU vs Partner Reconciliation", df,
            'PayU_Count','PayU_Amount','Partner_Count','Partner_Amount',
            's','S','PayU System View','p','P','Partner Report View')

with tab2:
    dg = filt('bharatpe_general',  start, end)
    dc = filt('bharatpe_cashfree', start, end)
    dd = filt('bharatpe_digio',    start, end)
    summary_card("PayU Settlement View","💳", calc(dg,'PayU_Count','PayU_Amount'),     "payu")
    summary_card("Cashfree PG",        "🏦", calc(dc,'Partner_Count','Partner_Amount'),"cashfree")
    summary_card("Digio",              "📋", calc(dd,'Partner_Count','Partner_Amount'),"digio")
    section("🔍 Section A: General Reconciliation (PayU vs BharatPe)", dg,
            'PayU_Count','PayU_Amount','Partner_Count','Partner_Amount',
            's','S','PayU Settlement View','b','B','BharatPe Settlement View')
    section("🏦 Section B: Cashfree Reconciliation", dc,
            'Partner_Count','Partner_Amount','BharatPe_Count','BharatPe_Amount',
            'c','C','Cashfree PG Report','b','B','BharatPe Report', sub=True)
    section("📋 Section C: Digio Reconciliation", dd,
            'Partner_Count','Partner_Amount','BharatPe_Count','BharatPe_Amount',
            'd','D','Digio Report','b','B','BharatPe Report', sub=True)

with tab3:
    dm = filt('paytm_main',     start, end)
    dc = filt('paytm_cashfree', start, end)
    dd = filt('paytm_digio',    start, end)
    summary_card("PayU Settlement View","💳", calc(dm,'PayU_Count','PayU_Amount'),"payu")
    summary_card("Cashfree PG",        "🏦", calc(dc,'PayU_Count','PayU_Amount'),"cashfree")
    summary_card("Digio",              "📋", calc(dd,'PayU_Count','PayU_Amount'),"digio")
    section("🔍 Section A: Main Reconciliation (PayU vs Paytm)", dm,
            'PayU_Count','PayU_Amount','Partner_Count','Partner_Amount',
            's','S','PayU Report View','p','P','Paytm Report View')
    section("🏦 Section B: Cashfree Reconciliation", dc,
            'PayU_Count','PayU_Amount','Partner_Count','Partner_Amount',
            's','S','PayU Report','c','C','Cashfree Report', sub=True)
    section("📋 Section C: Digio Reconciliation", dd,
            'PayU_Count','PayU_Amount','Partner_Count','Partner_Amount',
            's','S','PayU Report','d','D','Digio Report', sub=True)
