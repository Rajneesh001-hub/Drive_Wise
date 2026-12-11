from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from drivewise.agent import build_strategy
from drivewise.data import AREAS, DAYS, DRIVERS, demand_profile, driver_by_id, earnings_history, surge_history
from drivewise.guardrails import DISCLAIMER, validate_request

st.set_page_config(page_title="DriveWise · Driver earnings", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#152a2b; --muted:#738180; --line:#e8eeeb; --mint:#e8f5ef; --green:#147d5b; --canvas:#f7f9f7; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--ink); }
.stApp { background:#f7f6f2; }
[data-testid="stHeader"], [data-testid="stToolbar"] { display:none !important; }
[data-testid="stMainBlockContainer"] { max-width:1600px; padding:0 34px 18px !important; }
[data-testid="stSidebar"] { background:#eff2ea; border-right:1px solid #e5e9e1; min-width:200px !important; width:200px !important; }
[data-testid="stSidebar"] > div { padding:1.2rem .7rem .8rem; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] { gap:4px; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label { padding:8px 10px; border-radius:8px; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) { background:#dcece5; color:#087867; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label > div:first-child { margin-right:3px; }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.035em; color:var(--ink); }
h1 { font-size:2.25rem !important; }
.brand { font-family:'Manrope'; font-size:1.45rem; font-weight:800; letter-spacing:-.06em; color:#183b34; padding:0 0 1.4rem 0; }
.brand span { color:#19966d; }
.eyebrow { color:#71817c; text-transform:uppercase; letter-spacing:.12em; font-size:.72rem; font-weight:700; }
.muted { color:#738180; }
.metric-card,.panel,.opportunity { background:white; border:1px solid var(--line); border-radius:17px; padding:20px 22px; }
.metric-label { color:#71817c; font-size:.82rem; font-weight:600; }
.metric-value { font-family:'Manrope'; font-size:1.8rem; font-weight:800; margin:.3rem 0; letter-spacing:-.05em; }
.metric-foot { color:#198260; font-size:.78rem; font-weight:600; }
.opportunity { background:#173d34; color:white; border:0; padding:25px 28px; }
.opportunity h2,.opportunity h3 { color:white !important; }
.opp-tag { display:inline-block; border-radius:20px; background:#d5f5e7; color:#145f47; font-weight:700; padding:5px 10px; font-size:.75rem; }
.opp-big { font-family:'Manrope'; font-size:2rem; font-weight:800; letter-spacing:-.05em; }
.callout { background:#fff8e8; border:1px solid #f2e5c4; border-radius:12px; padding:13px 16px; color:#72591f; font-size:.88rem; }
.success-box { background:#e9f6ef; border:1px solid #d1ebdc; border-radius:12px; padding:13px 16px; color:#175b43; }
.step { background:#fff; border:1px solid var(--line); border-radius:16px; padding:19px; min-height:142px; }
.step-num { color:#18815e; font-size:.78rem; font-weight:800; letter-spacing:.1em; }
div[data-testid="stMetric"] { background:white; border:1px solid var(--line); border-radius:16px; padding:15px 18px; }
div[data-testid="stMetric"] label { color:#71817c; }
.stButton button { border-radius:10px; font-weight:700; }
div[data-testid="stDataFrame"] { border-radius:12px; overflow:hidden; }
.dashboard-eyebrow { color:#087867; text-transform:uppercase; font-size:.68rem; font-weight:800; letter-spacing:.08em; }
.dashboard-title { font-family:'Manrope'; font-size:2rem; font-weight:750; letter-spacing:-.04em; color:#183137; margin:.25rem 0; }
.dashboard-subtitle { color:#607478; font-size:.85rem; }
.dashboard-topline { color:#52676b; font-size:.78rem; }
.date-chip { display:inline-block; color:#31474b; background:#fff; border:1px solid #dce5df; border-radius:8px; padding:8px 11px; font-size:.7rem; }
.kpi-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:13px; margin:15px 0 18px; }
.kpi-card { background:#fff; border:1px solid #dce5df; border-radius:12px; min-height:116px; padding:14px 16px; }
.kpi-icon { display:grid; place-items:center; width:28px; height:28px; border-radius:8px; background:#e4f3ed; color:#087867; font-weight:800; font-size:17px; margin-bottom:5px; }
.kpi-label { color:#52676b; font-size:.72rem; }
.kpi-value { color:#1c343a; font-family:'Manrope'; font-size:1.65rem; line-height:1.2; font-weight:750; letter-spacing:-.03em; }
.kpi-note { color:#607478; font-size:.68rem; margin-top:2px; }
.st-key-opportunity-banner { background:#103f39; border-radius:14px; padding:17px 19px; margin:0 0 16px; }
.st-key-opportunity-banner h3,.st-key-opportunity-banner p { color:#fff !important; }
.st-key-opportunity-banner .banner-eyebrow { color:#c3ddd4; font-size:.64rem; font-weight:800; text-transform:uppercase; }
.st-key-opportunity-banner .banner-title { color:#fff; font-family:'Manrope'; font-size:1.42rem; font-weight:700; margin:.3rem 0; }
.st-key-opportunity-banner .banner-detail { color:#c3ddd4; font-size:.72rem; }
.st-key-opportunity-banner .uplift { color:#fff; font-family:'Manrope'; font-size:1.6rem; font-weight:800; }
.st-key-opportunity-banner .uplift-box { background:#18564c; border-radius:10px; padding:11px; }
.st-key-opportunity-banner .stButton button { background:#d8f2e7; color:#145f50; border:0; min-height:36px; }
.st-key-opportunity-banner .stButton button:hover { background:#c4e8da; color:#104d40; }
.st-key-app-topbar, [class*="st-key-app-topbar-"] { border-bottom:1px solid #e7eae4; margin-bottom:20px; }
.st-key-sidebar-footer { background:#e5ece3; border-radius:10px; padding:10px; margin-top:24px; }
.demand-title { color:#1c343a; font-family:'Manrope'; font-size:1.15rem; font-weight:700; }
.demand-subtitle { color:#607478; font-size:.7rem; }
.demand-pill { display:inline-block; padding:4px 9px; border-radius:14px; background:#e4f3ed; color:#087867; font-size:.62rem; font-weight:700; margin-right:5px; }
.demand-pill.surge { background:#fff0d9; color:#985c11; }
.recent-title { color:#1c343a; font-family:'Manrope'; font-size:1.1rem; font-weight:700; }
.strategy-eyebrow { color:#087867; text-transform:uppercase; font-size:.66rem; font-weight:800; letter-spacing:.08em; }
.strategy-heading { color:#1c343a; font-family:'Manrope'; font-size:2rem; line-height:1.18; letter-spacing:-.035em; font-weight:750; margin:.25rem 0; }
.strategy-subtitle { color:#607478; font-size:.84rem; }
.strategy-summary-grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:18px 0; }
.strategy-summary-card { min-height:120px; border:1px solid #dce5df; background:#fff; border-radius:12px; padding:15px 17px; }
.strategy-summary-card.proposed { background:#eef6ee; }
.strategy-card-label { color:#087867; text-transform:uppercase; font-size:.59rem; font-weight:800; margin-bottom:5px; }
.strategy-card-title { color:#1c343a; font-family:'Manrope'; font-size:1rem; font-weight:700; }
.strategy-card-copy { color:#607478; font-size:.72rem; margin:4px 0; }
.strategy-card-value { color:#1c343a; font-family:'Manrope'; font-size:1.4rem; font-weight:750; line-height:1.25; }
.strategy-card-value.green { color:#087867; }
.strategy-opportunity { border:1px solid #dce5df; background:#fff; border-radius:12px; padding:15px 17px; margin:0 0 16px; }
.strategy-opportunity-top { display:flex; align-items:center; gap:10px; }
.strategy-opportunity-title { color:#1c343a; font-family:'Manrope'; font-weight:700; font-size:1.25rem; margin:4px 0; }
.strategy-meta { color:#52676b; font-size:.7rem; }
.strategy-high { background:#fff0d9; color:#96590c; font-size:.6rem; font-weight:700; border-radius:14px; padding:4px 9px; margin-left:auto; }
.strategy-reasons { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; margin-top:12px; }
.strategy-reason { min-height:68px; border-radius:8px; background:#f2f5f0; padding:10px; }
.strategy-reason-title { color:#243c40; font-size:.68rem; font-weight:700; margin-bottom:3px; }
.strategy-reason-copy { color:#607478; font-size:.66rem; line-height:1.4; }
.strategy-safety { background:#edf4eb; border-radius:8px; padding:9px 11px; color:#243c40; font-size:.66rem; margin-top:9px; }
.strategy-disclaimer { background:#fff1d8; border-radius:8px; color:#89500d; font-size:.7rem; font-weight:600; padding:11px; margin:0 0 15px; }
.strategy-actions { display:flex; gap:8px; align-items:center; }
.strategy-adopted-banner { display:flex; align-items:center; gap:12px; background:#e2f3eb; border-radius:12px; padding:16px 19px; margin:18px 0; }
.strategy-adopted-icon { width:36px; height:36px; flex:0 0 36px; display:grid; place-items:center; border-radius:50%; background:#c2e9d8; color:#087867; font-size:19px; font-weight:700; }
.strategy-adopted-title { color:#1c343a; font-family:'Manrope'; font-size:1.25rem; font-weight:750; }
.strategy-adopted-copy { color:#607478; font-size:.78rem; }
.history-eyebrow { color:#087867; text-transform:uppercase; font-size:.66rem; font-weight:800; letter-spacing:.08em; }
.history-heading { color:#1c343a; font-family:'Manrope'; font-size:2rem; line-height:1.18; letter-spacing:-.035em; font-weight:750; margin:.25rem 0; }
.history-subtitle { color:#607478; font-size:.84rem; }
.history-card-title { color:#1c343a; font-family:'Manrope'; font-size:1.15rem; font-weight:700; }
.history-card-copy { color:#607478; font-size:.68rem; }
.history-filter-title { color:#243c40; font-size:.78rem; font-weight:700; margin-bottom:5px; }
.history-total { color:#607478; font-size:.68rem; margin:2px 0 10px; }
.how-eyebrow { color:#087867; text-transform:uppercase; font-size:.66rem; font-weight:800; letter-spacing:.08em; }
.how-heading { color:#1c343a; font-family:'Manrope'; font-size:2rem; line-height:1.18; letter-spacing:-.035em; font-weight:750; margin:.25rem 0; }
.how-subtitle { color:#607478; font-size:.84rem; }
.how-banner { background:#103f39; color:#fff; border-radius:13px; padding:20px 22px; margin:18px 0 20px; }
.how-banner-title { font-family:'Manrope'; font-size:1.45rem; font-weight:750; color:#fff; }
.how-banner-copy { color:#c3d9d2; font-size:.83rem; margin-top:3px; }
.how-section-title { color:#1c343a; font-family:'Manrope'; font-size:1.15rem; font-weight:700; margin:0 0 8px; }
.how-steps { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; margin-bottom:18px; }
.how-step { background:#fff; border:1px solid #dce5df; border-radius:12px; min-height:150px; padding:16px; }
.how-step-head { color:#087867; font-size:.62rem; font-weight:800; display:flex; gap:8px; align-items:center; }
.how-step-icon { font-size:17px; }
.how-step-title { color:#1c343a; font-family:'Manrope'; font-size:.95rem; font-weight:700; margin:8px 0 4px; }
.how-step-copy { color:#607478; font-size:.75rem; line-height:1.5; }
.how-control { background:#fff; border:1px solid #dce5df; border-radius:12px; padding:16px 19px; }
.how-control-title { color:#1c343a; font-family:'Manrope'; font-size:1.15rem; font-weight:700; }
.how-control-copy { color:#607478; font-size:.78rem; margin:6px 0 10px; }
@media (max-width: 800px) {
  [data-testid="stMainBlockContainer"] { padding:0 16px 18px !important; }
  .kpi-grid,.strategy-summary-grid,.strategy-reasons,.how-steps { grid-template-columns:1fr; }
}
</style>
""", unsafe_allow_html=True)


def money(value: float) -> str:
    return f"${value:,.0f}"


def get_driver():
    return driver_by_id(st.session_state.get("driver_id", "D003"))


def navigate_to(page: str):
    """Update the sidebar selection before its widget is recreated."""
    st.session_state["page"] = page


def make_chart(frame: pd.DataFrame, x: str, y: str, color: str, title: str, y2: str | None = None):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=frame[x], y=frame[y], marker_color=color, name=y,
                         hovertemplate="%{x}<br>%{y}<extra></extra>"))
    if y2 and y2 in frame:
        fig.add_trace(go.Scatter(x=frame[x], y=frame[y2], name="Surge multiplier", yaxis="y2",
                                 mode="lines+markers", line=dict(color="#e2a93b", width=3),
                                 marker=dict(size=5), hovertemplate="%{x}<br>%{y}×<extra></extra>"))
        fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, ticksuffix="×"))
    fig.update_layout(title=dict(text=title, font=dict(size=16, color="#183432")),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=8, r=8, t=42, b=8), height=285,
                      font=dict(family="DM Sans", color="#71817c", size=11),
                      xaxis=dict(showgrid=False, linecolor="#e8eeeb"),
                      yaxis=dict(showgrid=True, gridcolor="#edf1ee", zeroline=False),
                      legend=dict(orientation="h", y=1.12, x=0.55))
    return fig


def sidebar():
    with st.sidebar:
        st.markdown('''<div style="display:flex;align-items:center;gap:8px;margin:8px 0 28px;color:#183137;font-weight:800;font-size:19px">
          <span style="width:30px;height:30px;border-radius:7px;background:#087867;color:#e5f4ee;display:grid;place-items:center;font-size:15px">♙</span>DriveWise</div>''', unsafe_allow_html=True)
        st.markdown("<div class='eyebrow' style='font-size:.59rem;margin-bottom:8px'>WORKSPACE</div>", unsafe_allow_html=True)
        nav_icons = {
            "Dashboard": "dashboard",
            "My Strategy": "track_changes",
            "Earnings History": "receipt_long",
            "How It Works": "info",
        }
        page = st.radio(
            "Workspace navigation",
            list(nav_icons),
            format_func=lambda item: f":material/{nav_icons[item]}:  {item}",
            label_visibility="collapsed", key="page",
        )
        st.markdown("<div style='height:62vh'></div>", unsafe_allow_html=True)
        with st.container(key="sidebar-footer"):
            st.markdown("<div class='eyebrow' style='font-size:.58rem;color:#087867'>STUDENT PROTOTYPE</div>", unsafe_allow_html=True)
            st.caption("Synthetic data only. No live account connection.")
    return page


def sign_in():
    st.html("""
    <style>
      [data-testid="stMainBlockContainer"] { max-width:none !important; padding:0 !important; }
      [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
      [data-testid="stSidebar"], [data-testid="collapsedControl"] { display:none !important; }
      .stApp { background:#f7f5f1 !important; }
      .st-key-login-screen { min-height:100vh; }
      .st-key-login-screen [data-testid="stHorizontalBlock"] { gap:0 !important; min-height:100vh; }
      .st-key-login-left {
        box-sizing:border-box; min-height:100vh; height:100%; padding:56px 8%;
        background:#103f39; color:#f7fbf9; display:flex; flex-direction:column;
        justify-content:space-between;
      }
      .st-key-login-right {
        box-sizing:border-box; min-height:100vh; padding:36px;
        background:#f7f5f1; display:flex; align-items:center; justify-content:center;
      }
      .st-key-login-card {
        box-sizing:border-box; width:100%; max-width:448px; padding:24px 30px;
        border:1px solid #dce5df; border-radius:13px; background:#fff;
      }
      .st-key-login-driver [role="radiogroup"] { gap:8px; }
      .st-key-login-driver [role="radiogroup"] label {
        box-sizing:border-box; min-height:60px; padding:10px 12px; margin:0;
        border:1px solid #dce5df; border-radius:10px; background:#fff;
      }
      .st-key-login-driver [role="radiogroup"] label:has(input:checked) {
        border-color:#7db8a5; background:#e5f2ed;
      }
      .st-key-login-driver [role="radiogroup"] label:has(input:checked)::after {
        content:"✓"; color:#087867; font-weight:700; margin-left:auto; padding-left:8px;
      }
      .st-key-login-continue button { min-height:42px; border-radius:8px; }
      .st-key-login-card [data-testid="stCaption"] { color:#52676b; }
      .drivewise-lockup { display:flex; align-items:center; gap:10px; color:#fff; font-size:24px; font-weight:700; }
      .drivewise-mark { width:38px; height:38px; border-radius:8px; background:#d7f2e8; display:grid; place-items:center; }
      .drivewise-mark svg { width:24px; height:24px; }
      .hero-copy { margin:clamp(70px, 16vh, 190px) 0 auto; }
      .hero-eyebrow,.snapshot-eyebrow { color:#b9d8cf; font-size:11px; font-weight:700; letter-spacing:.04em; }
      .hero-copy h1 { color:#fff !important; font-size:clamp(38px, 4vw, 56px) !important; line-height:1.14; letter-spacing:-.04em; margin:16px 0 12px; }
      .hero-copy p { color:#c3d9d2; font-size:16px; margin:0; }
      .demand-snapshot { margin-top:48px; padding:20px; border-radius:14px; background:#1a554b; }
      .snapshot-top { display:flex; align-items:center; justify-content:space-between; }
      .snapshot-pill { padding:5px 11px; border-radius:18px; color:#16493f; background:#d7f2e8; font-size:10px; font-weight:700; }
      .snapshot-bars { height:150px; display:flex; align-items:flex-end; gap:8px; margin:16px 0 12px; }
      .snapshot-bar { flex:1; min-width:5px; border-radius:4px 4px 2px 2px; background:#73b8a3; }
      .snapshot-bar.peak { background:#e1ad62; }
      .snapshot-labels { display:flex; justify-content:space-between; color:#d6e8e2; font-size:10px; }
      .login-eyebrow { color:#087867; font-size:11px; font-weight:700; letter-spacing:.05em; }
      .login-description { color:#52676b; font-size:14px; margin-top:-8px; }
      @media (max-width: 850px) {
        .st-key-login-screen [data-testid="stHorizontalBlock"] { flex-direction:column; }
        .st-key-login-left { min-height:620px; padding:32px 7%; }
        .st-key-login-right { min-height:600px; padding:28px 18px; }
        .hero-copy { margin:80px 0 24px; }
        .demand-snapshot { margin-top:22px; }
      }
    </style>
    """)

    profile = demand_profile("Friday")
    hours = [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]
    demand_by_hour = {int(row["Hour"][:2]): row["Demand"] for row in profile.to_dict("records")}
    bars = []
    for hour in hours:
        demand = demand_by_hour[hour]
        height = 36 + round(demand * 1.35)
        peak_class = " peak" if demand >= 78 else ""
        bars.append(f'<div class="snapshot-bar{peak_class}" style="height:{height}px" title="{hour}:00 · {demand}% demand"></div>')
    bar_markup = "".join(bars)

    with st.container(key="login-screen"):
        left, right = st.columns([1.03, 1], gap="small")
        with left:
            with st.container(key="login-left"):
                st.html(f"""
                <div class="drivewise-lockup">
                  <span class="drivewise-mark"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                    <path d="M8 21 10.5 3M16 21 13.5 3M12 6v2m0 3v2m0 3v2" stroke="#145f50" stroke-width="1.8" stroke-linecap="round"/>
                  </svg></span><span>DriveWise</span>
                </div>
                <div class="hero-copy">
                  <div class="hero-eyebrow">DRIVER EARNINGS WORKSPACE</div>
                  <h1>Plan your next shift.<br>Make it count.</h1>
                  <p>Review your earnings and find promising times and areas to drive.</p>
                </div>
                <div class="demand-snapshot">
                  <div class="snapshot-top">
                    <span class="snapshot-eyebrow">FRIDAY DEMAND SNAPSHOT</span>
                    <span class="snapshot-pill">Synthetic example</span>
                  </div>
                  <div class="snapshot-bars">{bar_markup}</div>
                  <div class="snapshot-labels"><span>8 AM</span><span>12 PM</span><span>4 PM</span><span>8 PM</span><span>10 PM</span></div>
                </div>
                """)
        with right:
            with st.container(key="login-right"):
                with st.container(key="login-card", border=True):
                    st.markdown('<div class="login-eyebrow">DEMO ACCESS</div>', unsafe_allow_html=True)
                    st.subheader("Choose a demo driver")
                    st.markdown('<div class="login-description">Explore a synthetic profile. No account or password is needed.</div>', unsafe_allow_html=True)
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.markdown("**Demo driver**")

                    driver_ids = [driver.driver_id for driver in DRIVERS]
                    selected_id = st.selectbox(
                        "Demo driver", driver_ids,
                        index=driver_ids.index("D003"),
                        format_func=lambda driver_id: f"{driver_by_id(driver_id).name} — Driver {driver_id[1:]}",
                        key="login_driver",
                    )
                    status = "No recorded shifts" if earnings_history(selected_id).empty else "Includes sample shift history"
                    st.caption(status)
                    if st.button("Continue", type="primary", icon=":material/arrow_forward:", width="stretch", key="login_continue"):
                        st.session_state.driver_id = selected_id
                        st.session_state.signed_in = True
                        st.session_state.page = "Dashboard"
                        st.rerun()
                    st.caption(":material/info: Prototype using synthetic data")


def app_topbar(driver, page: str, show_date_range: bool = True):
    week_end = date.today() - timedelta(days=(date.today().weekday() + 1) % 7)
    week_start = week_end - timedelta(days=6)
    week_label = f"{week_start.strftime('%b %-d')} – {week_end.strftime('%b %-d, %Y')}"
    key_suffix = page.lower().replace(" ", "-")
    with st.container(key=f"app-topbar-{key_suffix}"):
        columns = st.columns([4.4, 1.5, 1.35] if show_date_range else [5.8, 1.4], vertical_alignment="center")
        crumb = columns[0]
        with crumb:
            st.markdown(f"<div class='dashboard-topline'>Driver workspace&nbsp; / &nbsp;{page}</div>", unsafe_allow_html=True)
        if show_date_range:
            with columns[1]:
                st.selectbox("Date range", [week_label, "Last 28 days"], label_visibility="collapsed", key=f"date-range-{key_suffix}")
            profile_col = columns[2]
        else:
            profile_col = columns[1]
        with profile_col:
            if st.button(f"{driver.name}  ⌄", icon=":material/person:", key=f"profile-switch-{key_suffix}", width="stretch"):
                st.session_state.signed_in = False
                st.rerun()
    return week_start, week_end, week_label


def dashboard(driver):
    history = earnings_history(driver.driver_id)
    week_start, week_end, week_label = app_topbar(driver, "Dashboard")
    period = st.session_state.get("date-range-dashboard", week_label)

    st.markdown("<div class='dashboard-eyebrow'>WEEKLY OVERVIEW</div>", unsafe_allow_html=True)
    title_col, date_col = st.columns([4, 1.15], vertical_alignment="center")
    with title_col:
        st.markdown(f"<div class='dashboard-title'>Good to see you, {driver.name.split()[0]}.</div><div class='dashboard-subtitle'>See how your week went and find a better time to drive.</div>", unsafe_allow_html=True)
    with date_col:
        st.markdown(f"<div style='text-align:right'><span class='date-chip'>{week_label} &nbsp;⌄</span></div>", unsafe_allow_html=True)

    days = 7 if period == week_label else 28
    recent = history.tail(days)
    earnings, hours = recent["Earnings"].sum(), recent["Hours"].sum()
    if history.empty:
        kpis = [("▣", "Earnings this week", "—", "No recorded shifts"),
                ("◷", "Hours driven", "—", "No recorded shifts"),
                ("↗", "Avg. earnings per hour", "—", "No recorded shifts")]
    else:
        kpis = [("▣", "Earnings this week", f"${earnings:,.2f}", f"Across {len(recent)} completed shifts"),
                ("◷", "Hours driven", f"{hours:.1f} h", f"{hours / max(len(recent), 1):.1f} h per shift on average"),
                ("↗", "Avg. earnings per hour", f"${earnings / max(hours, 1):.2f}", "Gross earnings ÷ driving hours")]
    kpi_markup = "".join(
        f'<div class="kpi-card"><div class="kpi-icon">{icon}</div><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>'
        for icon, label, value, note in kpis
    )
    st.html(f'<div class="kpi-grid">{kpi_markup}</div>')

    strategy = build_strategy(driver.driver_id)
    opp = strategy.suggested_changes[0]
    opportunity_day = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].index(opp.day)
    days_until_opportunity = (opportunity_day - date.today().weekday()) % 7 or 7
    opportunity_date = date.today() + timedelta(days=days_until_opportunity)
    start_time, end_time = opp.time_window.split("–")
    with st.container(key="opportunity-banner"):
        left, right = st.columns([5, 1.15], vertical_alignment="center")
        with left:
            st.markdown(f"<div class='banner-eyebrow'>BEST UPCOMING OPPORTUNITY &nbsp; <span class='demand-pill surge'>{opp.demand_level} demand</span></div><div class='banner-title'>{opp.day} in {opp.area}</div><div class='banner-detail'>⌖ &nbsp;{opportunity_date.strftime('%b %-d')} &nbsp;·&nbsp; {start_time}–{end_time} &nbsp;·&nbsp; {opp.area}</div>", unsafe_allow_html=True)
            st.button("View strategy", icon=":material/arrow_forward:", key="dashboard_strategy",
                      on_click=navigate_to, args=("My Strategy",))
        with right:
            st.markdown(f"<div class='uplift-box'><div class='uplift'>+{opp.estimated_uplift_percent:.0f}%</div><div style='font-size:.65rem;color:#fff;font-weight:700'>Estimated hourly uplift</div><div class='banner-detail' style='font-size:.6rem;margin-top:3px'>${opp.estimated_hourly_earnings:.2f}/hr estimated vs. ${opp.baseline_hourly_earnings:.2f}/hr baseline. Not guaranteed.</div></div>", unsafe_allow_html=True)

    with st.container(border=True, key="demand-card"):
        chart_title, day_col, area_col = st.columns([4, .9, 1.3], vertical_alignment="center")
        with chart_title:
            st.markdown("<div class='demand-title'>Demand &amp; surge by hour</div><div class='demand-subtitle'>Synthetic hourly market profile · select a day and area</div><div style='margin-top:7px'><span class='demand-pill'>Demand index</span><span class='demand-pill surge'>Surge multiplier</span></div>", unsafe_allow_html=True)
        with day_col:
            selected_day = st.selectbox("Day", DAYS, index=DAYS.index("Friday"), label_visibility="collapsed", key="demand_day")
        with area_col:
            area_options = ["All areas"] + AREAS
            selected_area = st.selectbox("Area", area_options, index=area_options.index(driver.home_area) if driver.home_area in area_options else 0, label_visibility="collapsed", key="demand_area")
        demand = demand_profile(selected_day, None if selected_area == "All areas" else selected_area)
        demand = demand[demand["Hour"].str[:2].astype(int).between(8, 22)].copy()
        hours_labels = [f"{int(hour):02}:00" for hour in demand["Hour"].str[:2]]
        elevated = demand["Demand"] >= 78
        chart = go.Figure(go.Bar(
            x=hours_labels, y=demand["Demand"],
            marker_color=["#0b806c" if is_high else "#a8d2c5" for is_high in elevated],
            hovertemplate="%{x}<br>Demand index: %{y}<extra></extra>",
        ))
        chart.add_trace(go.Scatter(
            x=hours_labels, y=demand["Surge"], name="Surge multiplier", yaxis="y2",
            mode="lines+markers", line=dict(color="#e2a93b", width=2), marker=dict(size=5),
            hovertemplate="%{x}<br>Surge: %{y:.2f}×<extra></extra>",
        ))
        chart.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=8, b=0), height=165, showlegend=False,
            bargap=.38, font=dict(family="DM Sans", color="#52676b", size=10),
            xaxis=dict(showgrid=False, linecolor="#e5eae5", tickmode="array",
                       tickvals=[f"{hour:02}:00" for hour in range(8, 23, 2)],
                       ticktext=[f"{hour % 12 or 12} {'AM' if hour < 12 else 'PM'}" for hour in range(8, 23, 2)]),
            yaxis=dict(range=[0, 105], tickvals=[0, 50, 100], showgrid=True,
                       gridcolor="#e8ece7", zeroline=False),
            yaxis2=dict(overlaying="y", side="right", showgrid=False, ticksuffix="×", range=[1, 1.5]),
        )
        st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})

        with st.expander("View synthetic surge history (last 28 days)"):
            selected_history_area = None if selected_area == "All areas" else selected_area
            past_surge = surge_history(selected_history_area)
            daily_surge = past_surge.groupby("Date", as_index=False)["Surge"].max()
            st.caption("Highest simulated hourly surge each day across the selected area. These are sample records, not live or historical Uber data.")
            st.line_chart(daily_surge, x="Date", y="Surge", y_label="Peak surge multiplier")

    with st.container(border=True, key="recent-shifts-card"):
        st.markdown("<div class='recent-title'>Recent shifts</div><div class='demand-subtitle'>Recorded demo shifts · gross earnings before expenses</div>", unsafe_allow_html=True)
        if history.empty:
            st.info("No recorded shifts yet. Market suggestions are based on synthetic demand patterns.")
        else:
            show = history.sort_values("Date", ascending=False).head(5).copy()
            show["Date"] = show["Date"].apply(lambda d: d.strftime("%a, %b %-d"))
            show["Earnings"] = show["Earnings"].map(lambda n: f"${n:,.2f}")
            show["Per hour"] = show["Per hour"].map(lambda n: f"${n:,.2f}")
            show["Hours"] = show["Hours"].map(lambda n: f"{n:.1f} h")
            st.dataframe(show[["Date", "Area", "Hours", "Earnings", "Per hour"]].rename(columns={"Per hour": "Earnings / hr"}), hide_index=True, height=190, width="stretch")
    st.caption("Synthetic data only. Earnings projections are estimates, not guarantees.")


def strategy_page(driver):
    week_start, week_end, _ = app_topbar(driver, "My Strategy")
    strategy = build_strategy(driver.driver_id)
    opp = strategy.suggested_changes[0]
    history = earnings_history(driver.driver_id)
    plan_start, plan_end = week_start + timedelta(days=7), week_end + timedelta(days=7)
    target_weekday = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].index(opp.day)
    recommended_day = plan_start + timedelta(days=(target_weekday - plan_start.weekday()) % 7)
    start_time, end_time = opp.time_window.split("–")
    plan_label = f"{plan_start.strftime('%b %-d')}–{plan_end.strftime('%-d')}"
    st.markdown("<div class='strategy-eyebrow'>SHIFT PLANNING</div><div class='strategy-heading'>My Strategy</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='strategy-subtitle'>Compare your usual shifts with a suggested schedule for {plan_label}.</div>", unsafe_allow_html=True)
    adopted = st.session_state.get("adopted_driver_id") == driver.driver_id
    if adopted:
        st.html("""
        <div class="strategy-adopted-banner">
          <div class="strategy-adopted-icon">✓</div>
          <div><div class="strategy-adopted-title">Strategy adopted</div>
          <div class="strategy-adopted-copy">This plan is saved as your preference in the demo. It does not book a shift or change any real account.</div></div>
        </div>
        """)

    if history.empty:
        current_text = "No recorded shifts yet. Start with a short, flexible high-demand window."
        current_value = "—"
        history_caption = "No recorded shifts"
    else:
        area_counts = history["Area"].value_counts()
        area_names = area_counts.index.tolist()
        if all(area in area_names for area in ("Midtown", "Northside", "Airport")):
            current_text = "Mostly weekday shifts in Midtown and Northside, with some airport driving."
        else:
            current_text = f"Mostly drives in {', '.join(area_names[:2])}, with activity across {len(area_names)} areas."
        total_hours = history["Hours"].sum()
        current_value = f"${history['Earnings'].sum() / max(total_hours, 1):.2f}/hr"
        history_caption = f"Recorded weekly average · {len(history)} shifts"

    market = demand_profile("Friday")
    peak = market.loc[market["Demand"].idxmax()]
    baseline = opp.baseline_hourly_earnings
    hourly_range = f"${opp.estimated_hourly_earnings:.2f}/hr"
    uplift_copy = f"About +{opp.estimated_uplift_percent:.1f}% vs. your ${baseline:.2f}/hr baseline; synthetic estimate, not a forecast."
    preference_label = "YOUR PREFERENCE" if adopted else "PROPOSED CHANGE"
    preference_title = "Adopted schedule" if adopted else "Suggested schedule"
    st.html(f"""
    <div class="strategy-summary-grid">
      <div class="strategy-summary-card">
        <div class="strategy-card-label">YOUR HISTORY</div>
        <div class="strategy-card-title">Current pattern</div>
        <div class="strategy-card-copy">{current_text}</div>
        <div class="strategy-card-value">{current_value}</div>
        <div class="strategy-card-copy">{history_caption}</div>
      </div>
      <div class="strategy-summary-card proposed">
        <div class="strategy-card-label">{preference_label}</div>
        <div class="strategy-card-title">{preference_title}</div>
        <div class="strategy-card-copy">Try {opp.area} on {opp.day} from {start_time}–{end_time}. Keep the rest of your schedule flexible.</div>
        <div class="strategy-card-value green">{hourly_range}</div>
        <div class="strategy-card-copy">Estimated for the recommended shift</div>
      </div>
    </div>
    """)

    if not adopted:
        st.html(f"""
    <div class="strategy-opportunity">
      <div class="strategy-opportunity-top">
        <div class="strategy-card-label" style="margin:0">RECOMMENDED SHIFT 01</div>
        <span class="strategy-high">{opp.demand_level} demand</span>
      </div>
      <div class="strategy-opportunity-title">Try {opp.area} on {opp.day} from {start_time}–{end_time}</div>
      <div class="strategy-meta">{opp.day}, {recommended_day.strftime('%b %-d')} &nbsp;·&nbsp; {opp.area} &nbsp;·&nbsp; 3-hour window</div>
      <div class="strategy-reasons">
        <div class="strategy-reason"><div class="strategy-reason-title">Why this window</div><div class="strategy-reason-copy">{opp.reason}</div></div>
        <div class="strategy-reason"><div class="strategy-reason-title">Demand &amp; surge evidence</div><div class="strategy-reason-copy">Synthetic {opp.day} demand is {opp.demand_level.lower()} and the surge multiplier is {opp.surge_multiplier:.2f}× for {opp.area}.</div></div>
        <div class="strategy-reason"><div class="strategy-reason-title">Estimated hourly uplift</div><div class="strategy-reason-copy">{uplift_copy}</div></div>
      </div>
      <div class="strategy-safety"><span style="color:#087867;font-weight:700">◇</span> &nbsp;Safety: choose legal, well-lit pickup spots and pull over before checking the dashboard.</div>
    </div>
        """)
    st.html(f'<div class="strategy-disclaimer">ⓘ &nbsp;{DISCLAIMER}</div>')
    with st.container(horizontal=True, key="strategy-actions"):
        if adopted:
            st.button("Back to dashboard", type="primary", icon=":material/arrow_forward:",
                      key="strategy-back-dashboard", on_click=navigate_to, args=("Dashboard",))
            if st.button("Review strategy", key="review-strategy"):
                st.session_state.pop("adopted_driver_id", None)
                st.rerun()
        else:
            if st.button("Adopt this strategy", type="primary", icon=":material/arrow_forward:", key="adopt-strategy"):
                proposed_action = f"Try the suggested {opp.day} shift in {opp.area} from {opp.time_window}. {opp.safety_note}"
                allowed, message = validate_request(proposed_action, driver.driver_id)
                if strategy.review_status != "pending_driver_review":
                    st.error("This strategy has not passed driver review checks yet.")
                elif allowed:
                    st.session_state.adopted_driver_id = driver.driver_id
                    st.rerun()
                else:
                    st.error(message)
            if st.button("Keep my current schedule", key="keep-current-schedule"):
                st.session_state.pop("adopted_driver_id", None)
                st.toast("No changes made. Your current schedule stays as it is.")
    st.caption("Suggestions are optional. Choose what works for you.")


def history_page(driver):
    app_topbar(driver, "Earnings History", show_date_range=False)
    st.markdown("<div class='history-eyebrow'>RECORDED SHIFTS</div><div class='history-heading'>Earnings History</div><div class='history-subtitle'>Review your recorded demo earnings and compare shifts.</div>", unsafe_allow_html=True)
    frame = earnings_history(driver.driver_id)
    if frame.empty:
        st.info("No recorded shifts yet for this demo driver. Choose Alex Morgan to explore a profile with sample history.")
        return
    min_date, max_date = frame["Date"].min(), frame["Date"].max()
    default_end = min(max_date, date.today())
    default_start = max(min_date, default_end - timedelta(days=6))
    with st.container(border=True, key="history-filter-card"):
        st.markdown("<div class='history-filter-title'>Filter shifts</div>", unsafe_allow_html=True)
        date_col, day_col, area_col = st.columns([1, 1, 1], vertical_alignment="bottom")
        with date_col:
            selected_range = st.date_input(
                "Date range", value=(default_start, default_end), min_value=min_date,
                max_value=max_date, format="MM/DD/YYYY", key="history-date-range",
            )
        with day_col:
            day = st.selectbox("Day of week", ["All days"] + sorted(frame["Day"].unique().tolist()), key="history-day")
        with area_col:
            area = st.selectbox("Area", ["All areas"] + AREAS, key="history-area")

    if isinstance(selected_range, (tuple, list)):
        if len(selected_range) == 2:
            range_start, range_end = selected_range
        elif len(selected_range) == 1:
            range_start = range_end = selected_range[0]
        else:
            range_start, range_end = min_date, max_date
    else:
        range_start = range_end = selected_range
    filtered = frame[(frame["Date"] >= range_start) & (frame["Date"] <= range_end)].copy()
    if day != "All days":
        filtered = filtered[filtered["Day"] == day]
    if area != "All areas":
        filtered = filtered[filtered["Area"] == area]
    if filtered.empty:
        st.info("No shifts match these filters yet. Try a wider date range or another area.")
        return
    with st.container(border=True, key="history-trend-card"):
        st.markdown("<div class='history-card-title'>Earnings trend</div><div class='history-card-copy'>Gross earnings per recorded shift · before expenses</div>", unsafe_allow_html=True)
        by_day = filtered.groupby("Date", as_index=False)["Earnings"].sum().sort_values("Date")
        labels = [day.strftime("%b %-d") for day in by_day["Date"]]
        values = by_day["Earnings"].tolist()
        trend = go.Figure(go.Scatter(
            x=labels, y=values, mode="lines+markers+text", fill="tozeroy",
            line=dict(color="#087867", width=2),
        fillcolor="rgba(8,120,103,0.08)",
            marker=dict(size=7, color="#ffffff", line=dict(color="#087867", width=2)),
            text=[f"${value:,.0f}" for value in values], textposition="top center",
            textfont=dict(color="#087867", size=10), hovertemplate="%{x}<br>$%{y:.2f}<extra></extra>",
        ))
        trend.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=8, r=8, t=18, b=0), height=205, showlegend=False,
            font=dict(family="DM Sans", color="#52676b", size=10),
            xaxis=dict(showgrid=False, linecolor="#e5eae5"),
            yaxis=dict(range=[0, max(240, max(values) * 1.15)], tickprefix="$", nticks=4,
                       showgrid=True, gridcolor="#e8ece7", zeroline=False),
        )
        st.plotly_chart(trend, width="stretch", config={"displayModeBar": False})

    total_hours = filtered["Hours"].sum()
    total_earnings = filtered["Earnings"].sum()
    with st.container(border=True, key="history-table-card"):
        st.markdown(f"<div class='history-card-title'>Detailed shifts</div><div class='history-total'>{len(filtered)} demo shifts &nbsp;·&nbsp; {total_hours:.1f} h &nbsp;·&nbsp; ${total_earnings:,.2f} gross earnings</div>", unsafe_allow_html=True)
        table = filtered.sort_values("Date", ascending=False).copy()
        table["Date"] = table["Date"].apply(lambda value: value.strftime("%a, %b %-d"))
        table["Hours"] = table["Hours"].map(lambda value: f"{value:.1f} h")
        table["Earnings"] = table["Earnings"].map(lambda value: f"${value:,.2f}")
        table["Per hour"] = table["Per hour"].map(lambda value: f"${value:,.2f}")
        st.dataframe(
            table[["Date", "Area", "Hours", "Earnings", "Per hour"]].rename(
                columns={"Earnings": "Gross earnings", "Per hour": "Earnings / hr"}
            ), hide_index=True, height=245, width="stretch",
        )
    st.caption("Synthetic shift records only. No connection to live rideshare systems.")


def how_it_works():
    driver = get_driver()
    app_topbar(driver, "How It Works")
    st.markdown("<div class='how-eyebrow'>THE DRIVEWISE METHOD</div><div class='how-heading'>How It Works</div><div class='how-subtitle'>Understand what goes into each suggested shift and where the estimates come from.</div>", unsafe_allow_html=True)
    st.html("""
    <div class="how-banner">
      <div class="how-banner-title">A suggestion, not a schedule.</div>
      <div class="how-banner-copy">DriveWise compares your demo shifts with simulated demand patterns to help you decide when and where to drive.</div>
    </div>
    <div class="how-section-title">From history to a suggested shift</div>
    <div class="how-steps">
      <div class="how-step"><div class="how-step-head"><span class="how-step-icon">▤</span> STEP 01</div><div class="how-step-title">Review your history</div><div class="how-step-copy">Look at recorded earnings per hour by day, time, and area. This gives you a baseline for comparison.</div></div>
      <div class="how-step"><div class="how-step-head"><span class="how-step-icon">↗</span> STEP 02</div><div class="how-step-title">Compare demand patterns</div><div class="how-step-copy">Find windows with stronger simulated ride demand or elevated surge. These patterns are not live forecasts.</div></div>
      <div class="how-step"><div class="how-step-head"><span class="how-step-icon">◎</span> STEP 03</div><div class="how-step-title">Review a suggested strategy</div><div class="how-step-copy">See a specific time and area, the reasoning behind it, an estimated range, and a safety note.</div></div>
    </div>
    <div class="how-control">
      <div class="how-control-title">What stays in your control</div>
      <div class="how-control-copy">Adopt the suggestion or keep your current schedule. Nothing here books a shift, updates a real account, or tells you to drive in unsafe conditions.</div>
      <div class="strategy-disclaimer">ⓘ &nbsp;Earnings projections are estimates, not guarantees.</div>
    </div>
    <div class="history-card-copy" style="margin-top:22px">Student prototype · all profiles, shift records, demand, and surge signals are synthetic.</div>
    """)


if not st.session_state.get("signed_in"):
    sign_in()
else:
    current_page = sidebar()
    driver = get_driver()
    if current_page == "Dashboard":
        dashboard(driver)
    elif current_page == "My Strategy":
        strategy_page(driver)
    elif current_page == "Earnings History":
        history_page(driver)
    else:
        how_it_works()
