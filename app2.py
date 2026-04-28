import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import db

st.set_page_config(
    page_title="SmartPark | TIET",
    page_icon="🅿️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}
h1,h2,h3,.stMetric label {
    font-family: 'Syne', sans-serif !important;
}

/* Dark sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(160deg, #0f1117 0%, #1a1f2e 100%) !important;
    border-right: 1px solid #2d3344;
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }

/* Metric cards */
[data-testid="metric-container"] {
    background: linear-gradient(135deg, #1e2330 0%, #252d40 100%);
    border: 1px solid #2d3a55;
    border-radius: 16px;
    padding: 1.2rem 1.4rem;
    box-shadow: 0 4px 24px rgba(0,0,0,0.3);
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-family: 'Syne', sans-serif;
    font-size: 2rem !important;
    color: #60a5fa !important;
}
[data-testid="metric-container"] [data-testid="stMetricLabel"] {
    font-size: 0.78rem;
    color: #94a3b8 !important;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

/* Slot grid */
.slot-card {
    border-radius: 12px;
    padding: 10px 8px;
    text-align: center;
    font-family: 'Syne', sans-serif;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    transition: transform .15s;
    cursor: default;
}
.slot-card:hover { transform: scale(1.04); }
.slot-available  { background:#065f46; color:#6ee7b7; border:1px solid #059669; }
.slot-occupied   { background:#7f1d1d; color:#fca5a5; border:1px solid #dc2626; }
.slot-reserved   { background:#1e3a5f; color:#93c5fd; border:1px solid #2563eb; }
.slot-maintenance{ background:#3b2800; color:#fcd34d; border:1px solid #d97706; }

/* Header banner */
.header-banner {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 50%, #0f172a 100%);
    border: 1px solid #2d4a7a;
    border-radius: 20px;
    padding: 2rem 2.5rem;
    margin-bottom: 1.5rem;
    display: flex;
    align-items: center;
    gap: 1.5rem;
}
.header-title {
    font-family: 'Syne', sans-serif;
    font-size: 2rem;
    font-weight: 800;
    color: #e2e8f0;
    margin: 0;
}
.header-sub {
    color: #64748b;
    font-size: 0.85rem;
    margin: 4px 0 0;
}

/* Tables */
.dataframe thead th {
    background: #1e2330 !important;
    color: #60a5fa !important;
    font-family: 'Syne', sans-serif !important;
    font-size: 0.78rem !important;
    letter-spacing: 0.06em;
}

/* Buttons */
.stButton > button {
    font-family: 'Syne', sans-serif !important;
    font-weight: 700;
    border-radius: 10px !important;
    border: none !important;
    background: linear-gradient(135deg, #1d4ed8, #2563eb) !important;
    color: white !important;
    transition: all .2s;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #1e40af, #1d4ed8) !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(37,99,235,0.4) !important;
}

/* Status badge helpers */
.badge-green  { color:#4ade80; font-weight:600; }
.badge-red    { color:#f87171; font-weight:600; }
.badge-yellow { color:#facc15; font-weight:600; }

/* Section headers */
.section-title {
    font-family: 'Syne', sans-serif;
    font-size: 1.15rem;
    font-weight: 700;
    color: #93c5fd;
    letter-spacing: 0.04em;
    margin: 1.2rem 0 0.6rem;
    padding-bottom: 6px;
    border-bottom: 1px solid #2d3a55;
}
</style>
""", unsafe_allow_html=True)

# ── connection sidebar ────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🔌 Database Connection")
    st.session_state["db_host"]     = st.text_input("Host",     value=st.session_state.get("db_host","localhost"))
    st.session_state["db_port"]     = st.number_input("Port",   value=st.session_state.get("db_port",5432), step=1)
    st.session_state["db_name"]     = st.text_input("Database", value=st.session_state.get("db_name","smart_parking2"))
    st.session_state["db_user"]     = st.text_input("User",     value=st.session_state.get("db_user","postgres"))
    st.session_state["db_password"] = st.text_input("Password", type="password", value=st.session_state.get("db_password","1234"))

    connected = False
    try:
        conn = db.get_conn(); conn.close()
        st.success("✅ Connected")
        connected = True
    except Exception as e:
        st.error(f"❌ {e}")

    st.markdown("---")
    st.markdown("### 🧭 Navigation")
    page = st.radio("Go to", [
        "🏠 Dashboard",
        "🅿️ Live Slot Map",
        "🚗 Check-In",
        "🚪 Check-Out",
        "📋 Active Sessions",
        "📜 History",
        "📊 Analytics",
        "👥 Members & Vehicles",
        "⚙️ Admin",
    ], label_visibility="collapsed")

    st.markdown("---")
    st.markdown(
        "<small style='color:#475569'>UCS310 · DBMS Project<br/>Tanish Garg & Gautam Jindal<br/>TIET 2025-26</small>",
        unsafe_allow_html=True
    )

# ── helpers ───────────────────────────────────────────────────
SLOT_COLORS = {"Available":"🟢","Occupied":"🔴","Reserved":"🔵","Maintenance":"🟡"}

def fmt_inr(n): return f"₹ {n:,.2f}"

def slot_html(s):
    css = {"Available":"slot-available","Occupied":"slot-occupied",
           "Reserved":"slot-reserved","Maintenance":"slot-maintenance"}[s['status']]
    icon = {"Two-Wheeler":"🛵","Four-Wheeler":"🚗","EV":"⚡","Handicapped":"♿"}[s['slot_type']]
    return f"""<div class="slot-card {css}">{icon}<br/>{s['slot_code']}<br/><span style="font-size:0.6rem;opacity:.8">{s['status']}</span></div>"""

def plotly_dark():
    return dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#94a3b8",
        xaxis=dict(gridcolor="#1e2a3a", zeroline=False),
        yaxis=dict(gridcolor="#1e2a3a", zeroline=False),
    )

if not connected:
    st.warning("⚠️ Please configure your database connection in the sidebar.")
    st.stop()

# ════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ════════════════════════════════════════════════════════════
if page == "🏠 Dashboard":
    st.markdown("""
    <div class="header-banner">
      <div style="font-size:3.5rem">🅿️</div>
      <div>
        <p class="header-title">Smart Parking Management System</p>
        <p class="header-sub">Thapar Institute of Engineering and Technology &nbsp;·&nbsp; UCS310 – DBMS</p>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # KPI row
    c1,c2,c3,c4,c5 = st.columns(5)
    slots = db.get_slots()
    avail  = sum(1 for s in slots if s['status']=='Available')
    occup  = sum(1 for s in slots if s['status']=='Occupied')
    active = db.active_records()

    with c1: st.metric("Total Slots",  len(slots))
    with c2: st.metric("Available",    avail,  delta=f"Free")
    with c3: st.metric("Occupied",     occup,  delta=f"{round(occup/len(slots)*100)}%", delta_color="inverse")
    with c4: st.metric("Revenue Today",fmt_inr(db.revenue_today()))
    with c5: st.metric("Vehicles Today",db.total_vehicles_today())

    st.markdown("---")
    lc, rc = st.columns([3,2])

    with lc:
        st.markdown('<p class="section-title">📈 Daily Revenue (Last 14 Days)</p>', unsafe_allow_html=True)
        rev = db.daily_revenue(14)
        if rev:
            df = pd.DataFrame(rev)
            fig = px.bar(df, x='day', y='revenue', color='revenue',
                         color_continuous_scale='Blues',
                         labels={'day':'Date','revenue':'Revenue (₹)'},
                         text='revenue')
            fig.update_traces(texttemplate='₹%{text:,.0f}', textposition='outside')
            fig.update_layout(**plotly_dark(), showlegend=False, coloraxis_showscale=False, height=320)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No revenue data yet — check out some vehicles!")

    with rc:
        st.markdown('<p class="section-title">🚗 Slot Occupancy by Type</p>', unsafe_allow_html=True)
        occ = db.slot_occupancy()
        if occ:
            df2 = pd.DataFrame(occ)
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(name='Available', x=df2['slot_type'], y=df2['available'].astype(int),
                                  marker_color='#059669'))
            fig2.add_trace(go.Bar(name='Occupied',  x=df2['slot_type'], y=df2['occupied'].astype(int),
                                  marker_color='#dc2626'))
            fig2.update_layout(**plotly_dark(), barmode='group', height=320,
                               legend=dict(bgcolor='rgba(0,0,0,0)'))
            st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<p class="section-title">🔴 Currently Active Sessions</p>', unsafe_allow_html=True)
    if active:
        df3 = pd.DataFrame(active)
        df3['entry_time'] = pd.to_datetime(df3['entry_time']).dt.strftime('%d %b %Y  %H:%M')
        df3['current_fee'] = df3['current_fee'].apply(lambda x: fmt_inr(float(x)))
        st.dataframe(df3[['record_id','vehicle_number','vehicle_type','slot_code','floor_no','entry_time','hrs_parked','current_fee']],
                     use_container_width=True, hide_index=True)
    else:
        st.info("No active sessions right now.")

# ════════════════════════════════════════════════════════════
# PAGE: LIVE SLOT MAP
# ════════════════════════════════════════════════════════════
elif page == "🅿️ Live Slot Map":
    st.markdown('<p class="header-title">🅿️ Live Slot Map</p>', unsafe_allow_html=True)
    slots = db.get_slots()

    # Legend
    cols = st.columns(4)
    for i,(status,icon) in enumerate(SLOT_COLORS.items()):
        cols[i].markdown(f"{icon} **{status}**")

    floors = sorted(set(s['floor_no'] for s in slots))
    for fl in floors:
        st.markdown(f'<p class="section-title">Floor {fl}</p>', unsafe_allow_html=True)
        floor_slots = [s for s in slots if s['floor_no']==fl]
        cols = st.columns(10)
        for i,s in enumerate(floor_slots):
            with cols[i % 10]:
                st.markdown(slot_html(s), unsafe_allow_html=True)

    st.markdown("---")
    total = len(slots)
    av    = sum(1 for s in slots if s['status']=='Available')
    st.markdown(f"**{av}/{total}** slots available &nbsp;·&nbsp; Occupancy: **{round((total-av)/total*100)}%**")

    if st.button("🔄 Refresh Map"):
        st.rerun()

# ════════════════════════════════════════════════════════════
# PAGE: CHECK-IN
# ════════════════════════════════════════════════════════════
elif page == "🚗 Check-In":
    st.markdown('<p class="header-title">🚗 Vehicle Check-In</p>', unsafe_allow_html=True)

    with st.form("checkin_form"):
        c1, c2 = st.columns(2)
        with c1:
            v_num  = st.text_input("Vehicle Number", placeholder="e.g. PB-11-AB-1234").upper()
            v_type = st.selectbox("Vehicle Type", ["Four-Wheeler","Two-Wheeler","EV"])
        with c2:
            members = db.get_members()
            member_opts = {f"{m['name']} ({m['contact_no']})": m['member_id'] for m in members}
            member_opts["Guest (No Membership)"] = None
            sel_member = st.selectbox("Member / Guest", list(member_opts.keys()))

        submitted = st.form_submit_button("✅ Check In Vehicle", use_container_width=True)

    if submitted and v_num:
        # Get or create vehicle
        veh = db.find_vehicle(v_num)
        if not veh:
            db.add_vehicle(v_num, v_type, member_opts[sel_member])
            veh = db.find_vehicle(v_num)

        free = db.get_available_slots(veh['vehicle_type'])
        if not free:
            st.error(f"❌ No available {veh['vehicle_type']} slots right now!")
        else:
            slot = free[0]
            db.checkin(veh['vehicle_id'], slot['slot_id'])
            st.success(f"✅ **{v_num}** checked in → Slot **{slot['slot_code']}** (Floor {slot['floor_no']})")
            st.balloons()

            rate = db.run_query("SELECT * FROM rate_card WHERE vehicle_type=%s", (veh['vehicle_type'],))
            if rate:
                st.info(f"💰 Rate: ₹{rate[0]['rate_per_hr']}/hr · Minimum charge: ₹{rate[0]['min_charge']}")

elif page == "🚪 Check-Out":
    st.markdown('<p class="header-title">🚪 Vehicle Check-Out</p>', unsafe_allow_html=True)

    active = db.active_records()
    if not active:
        st.info("No vehicles currently parked.")
    else:
        df = pd.DataFrame(active)
        df['current_fee_display'] = df['current_fee'].apply(lambda x: fmt_inr(float(x)))
        df['entry_time'] = pd.to_datetime(df['entry_time']).dt.strftime('%d %b %Y  %H:%M')
        st.dataframe(df[['record_id','vehicle_number','vehicle_type','slot_code','entry_time','hrs_parked','current_fee_display']],
                     use_container_width=True, hide_index=True)

        st.markdown('<p class="section-title">Process Check-Out</p>', unsafe_allow_html=True)
        v_search = st.text_input("Search by Vehicle Number", placeholder="PB-11-AB-1234").upper()
        matching = [r for r in active if v_search in r['vehicle_number']] if v_search else active
        opts = {f"#{r['record_id']} · {r['vehicle_number']} · {r['slot_code']}": r['record_id'] for r in matching}

        if opts:
            sel = st.selectbox("Select Record to Check Out", list(opts.keys()))
            rec_id = opts[sel]
            sel_row = next(r for r in active if r['record_id']==rec_id)

            st.markdown(f"""
            | Field | Value |
            |---|---|
            | Vehicle | `{sel_row['vehicle_number']}` |
            | Slot | `{sel_row['slot_code']}` |
            | Parked For | `{sel_row['hrs_parked']} hrs` |
            | **Estimated Fee** | **{fmt_inr(float(sel_row['current_fee']))}** |
            """)

            if st.button("💳 Confirm Check-Out & Pay", use_container_width=True):
                db.checkout(rec_id)
                final = db.run_query("SELECT fee, duration_hr FROM parking_record WHERE record_id=%s", (rec_id,))
                if final:
                    st.success(f"✅ Checked out! **Fee Charged: {fmt_inr(float(final[0]['fee']))}**")

elif page == "📋 Active Sessions":
    st.markdown('<p class="header-title">📋 Active Parking Sessions</p>', unsafe_allow_html=True)
    active = db.active_records()
    if active:
        df = pd.DataFrame(active)
        df['entry_time'] = pd.to_datetime(df['entry_time']).dt.strftime('%d %b  %H:%M')
        df['current_fee'] = df['current_fee'].apply(lambda x: fmt_inr(float(x)))
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption(f"Total active sessions: **{len(active)}**")
    else:
        st.info("No active sessions.")

    if st.button("🔄 Refresh"):
        st.rerun()

elif page == "📜 History":
    st.markdown('<p class="header-title">📜 Parking History</p>', unsafe_allow_html=True)
    limit = st.slider("Show last N records", 10, 200, 50, step=10)
    hist  = db.history(limit)
    if hist:
        df = pd.DataFrame(hist)
        df['entry_time'] = pd.to_datetime(df['entry_time']).dt.strftime('%d %b  %H:%M')
        df['exit_time']  = pd.to_datetime(df['exit_time']).dt.strftime('%d %b  %H:%M')
        df['fee'] = df['fee'].apply(lambda x: fmt_inr(float(x)) if x else '—')
        st.dataframe(df, use_container_width=True, hide_index=True)

        # download
        raw = pd.DataFrame(hist)
        csv = raw.to_csv(index=False).encode()
        st.download_button("⬇️ Download CSV", csv, "parking_history.csv", "text/csv")
    else:
        st.info("No completed records yet.")

elif page == "📊 Analytics":
    st.markdown('<p class="header-title">📊 Analytics & Reports</p>', unsafe_allow_html=True)

    c1,c2,c3 = st.columns(3)
    with c1: st.metric("Revenue Today",      fmt_inr(db.revenue_today()))
    with c2: st.metric("Revenue This Month",  fmt_inr(db.revenue_this_month()))
    with c3: st.metric("Vehicles Today",      db.total_vehicles_today())

    st.markdown("---")
    lc, rc = st.columns(2)

    with lc:
        st.markdown('<p class="section-title">⏰ Hourly Traffic (Last 7 Days)</p>', unsafe_allow_html=True)
        ht = db.hourly_traffic()
        if ht:
            df = pd.DataFrame(ht)
            fig = px.bar(df, x='hour', y='entries',
                         labels={'hour':'Hour of Day','entries':'Entries'},
                         color='entries', color_continuous_scale='Blues')
            fig.update_layout(**plotly_dark(), height=300, coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Not enough data yet.")

    with rc:
        st.markdown('<p class="section-title">🚘 Vehicle Type Distribution</p>', unsafe_allow_html=True)
        vtd = db.vehicle_type_distribution()
        if vtd:
            df2 = pd.DataFrame(vtd)
            fig2 = px.pie(df2, names='vehicle_type', values='cnt',
                          color_discrete_sequence=px.colors.sequential.Blues_r, hole=0.45)
            fig2.update_layout(**plotly_dark(), height=300)
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No records yet.")

    st.markdown('<p class="section-title">📅 Daily Revenue Table</p>', unsafe_allow_html=True)
    rev = db.daily_revenue(30)
    if rev:
        df3 = pd.DataFrame(rev)
        df3['revenue'] = df3['revenue'].apply(lambda x: fmt_inr(float(x)))
        st.dataframe(df3, use_container_width=True, hide_index=True)

    st.markdown('<p class="section-title">🎯 Current Occupancy Gauge</p>', unsafe_allow_html=True)
    slots = db.get_slots()
    total = len(slots)
    occup = sum(1 for s in slots if s['status']=='Occupied')
    pct   = round(occup/total*100) if total else 0

    fig3 = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=pct,
        delta={'reference': 50, 'suffix': '%'},
        number={'suffix': '%', 'font': {'size': 48, 'color': '#60a5fa'}},
        gauge={
            'axis': {'range':[0,100], 'tickcolor': '#475569'},
            'bar':  {'color': '#2563eb'},
            'steps': [
                {'range':[0,50],  'color':'#0d2137'},
                {'range':[50,80], 'color':'#1e3a5f'},
                {'range':[80,100],'color':'#7f1d1d'},
            ],
            'threshold': {'line':{'color':'#f87171','width':4},'thickness':0.75,'value':85}
        },
        title={'text': "Parking Occupancy", 'font': {'size': 18, 'color': '#94a3b8'}}
    ))
    fig3.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#94a3b8", height=280)
    st.plotly_chart(fig3, use_container_width=True)

elif page == "👥 Members & Vehicles":
    st.markdown('<p class="header-title">👥 Members & Vehicles</p>', unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["👤 Members", "🚗 Vehicles"])

    with tab1:
        st.markdown('<p class="section-title">Registered Members</p>', unsafe_allow_html=True)
        members = db.get_members()
        if members:
            st.dataframe(pd.DataFrame(members), use_container_width=True, hide_index=True)

        st.markdown('<p class="section-title">➕ Add New Member</p>', unsafe_allow_html=True)
        with st.form("add_member"):
            c1,c2,c3 = st.columns(3)
            nm  = c1.text_input("Name")
            ct  = c2.text_input("Contact No")
            em  = c3.text_input("Email")
            if st.form_submit_button("Add Member"):
                if nm and ct:
                    try:
                        db.add_member(nm, ct, em)
                        st.success("Member added!")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

    with tab2:
        st.markdown('<p class="section-title">Registered Vehicles</p>', unsafe_allow_html=True)
        vehicles = db.get_vehicles()
        if vehicles:
            st.dataframe(pd.DataFrame(vehicles), use_container_width=True, hide_index=True)

        st.markdown('<p class="section-title">➕ Register New Vehicle</p>', unsafe_allow_html=True)
        with st.form("add_vehicle"):
            c1,c2,c3 = st.columns(3)
            vn = c1.text_input("Vehicle Number").upper()
            vt = c2.selectbox("Type", ["Four-Wheeler","Two-Wheeler","EV"])
            members = db.get_members()
            mopts = {"Guest": None} | {f"{m['name']}": m['member_id'] for m in members}
            sm = c3.selectbox("Member", list(mopts.keys()))
            if st.form_submit_button("Register Vehicle"):
                if vn:
                    try:
                        db.add_vehicle(vn, vt, mopts[sm])
                        st.success("Vehicle registered!")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

elif page == "⚙️ Admin":
    st.markdown('<p class="header-title">⚙️ Admin Panel</p>', unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["🅿️ Manage Slots","💰 Rate Card","🔧 Raw SQL"])

    with tab1:
        slots = db.get_slots()
        df = pd.DataFrame(slots)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.markdown('<p class="section-title">➕ Add Slot</p>', unsafe_allow_html=True)
        with st.form("add_slot"):
            c1,c2,c3,c4 = st.columns(4)
            code  = c1.text_input("Slot Code", placeholder="D-01")
            stype = c2.selectbox("Type", ["Four-Wheeler","Two-Wheeler","EV","Handicapped"])
            floor = c3.number_input("Floor", 1, 10, 1)
            stat  = c4.selectbox("Status", ["Available","Maintenance"])
            if st.form_submit_button("Add Slot"):
                try:
                    db.run_exec(
                        "INSERT INTO parking_slot (slot_code,slot_type,floor_no,status) VALUES (%s,%s,%s,%s)",
                        (code.upper(), stype, floor, stat)
                    )
                    st.success("Slot added!"); st.rerun()
                except Exception as e:
                    st.error(str(e))

        st.markdown('<p class="section-title">✏️ Update Slot Status</p>', unsafe_allow_html=True)
        with st.form("upd_slot"):
            opts2 = {s['slot_code']: s['slot_id'] for s in slots}
            sel2  = st.selectbox("Slot", list(opts2.keys()))
            new_s = st.selectbox("New Status", ["Available","Occupied","Reserved","Maintenance"])
            if st.form_submit_button("Update"):
                db.run_exec("UPDATE parking_slot SET status=%s WHERE slot_id=%s",(new_s, opts2[sel2]))
                st.success("Updated!"); st.rerun()

    with tab2:
        rates = db.run_query("SELECT * FROM rate_card ORDER BY vehicle_type")
        st.dataframe(pd.DataFrame(rates), use_container_width=True, hide_index=True)
        st.markdown('<p class="section-title">✏️ Update Rate</p>', unsafe_allow_html=True)
        with st.form("upd_rate"):
            rtype = st.selectbox("Vehicle Type", ["Four-Wheeler","Two-Wheeler","EV"])
            rate  = st.number_input("Rate per Hour (₹)", 0.0, 1000.0, step=5.0)
            minc  = st.number_input("Minimum Charge (₹)", 0.0, 1000.0, step=5.0)
            if st.form_submit_button("Save Rate"):
                db.run_exec(
                    "UPDATE rate_card SET rate_per_hr=%s, min_charge=%s WHERE vehicle_type=%s",
                    (rate, minc, rtype)
                )
                st.success("Rate updated!"); st.rerun()
    with tab3:
        st.markdown('<p class="section-title">🔧 Run Custom SQL Query</p>', unsafe_allow_html=True)
        st.warning("⚠️ Admin only. SELECT queries only recommended.")
        sql_inp = st.text_area("SQL", height=120,
                               placeholder="SELECT * FROM parking_record LIMIT 10;")
        if st.button("▶️ Execute"):
            try:
                if sql_inp.strip().upper().startswith("SELECT"):
                    res = db.run_query(sql_inp)
                    st.dataframe(pd.DataFrame(res), use_container_width=True)
                else:
                    db.run_exec(sql_inp)
                    st.success("Executed successfully.")
            except Exception as e:
                st.error(str(e))
