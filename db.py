import os
import psycopg2
import psycopg2.extras
import streamlit as st
def get_conn():
    return psycopg2.connect(
        host     = st.session_state.get("db_host",     "localhost"),
        port     = st.session_state.get("db_port",     5432),
        dbname   = st.session_state.get("db_name",     "smart_parking"),
        user     = st.session_state.get("db_user",     "postgres"),
        password = st.session_state.get("db_password", ""),
    )

def run_query(sql, params=None, fetch=True):
    conn = get_conn()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(sql, params)
                if fetch:
                    return cur.fetchall()
    finally:
        conn.close()

def run_exec(sql, params=None):
    conn = get_conn()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
    finally:
        conn.close()

def get_slots(status_filter=None):
    sql = "SELECT * FROM parking_slot"
    params = None
    if status_filter:
        sql += " WHERE status = %s"
        params = (status_filter,)
    sql += " ORDER BY floor_no, slot_code"
    return run_query(sql, params)

def get_available_slots(vehicle_type):
    return run_query(
        "SELECT * FROM parking_slot WHERE status='Available' AND slot_type=%s ORDER BY slot_code",
        (vehicle_type,)
    )

def get_vehicles():
    return run_query("""
        SELECT v.*, m.name AS member_name
        FROM vehicle v
        LEFT JOIN member m ON v.member_id = m.member_id
        ORDER BY v.vehicle_id
    """)

def find_vehicle(number):
    rows = run_query("SELECT * FROM vehicle WHERE vehicle_number = %s", (number.upper(),))
    return rows[0] if rows else None

def add_vehicle(number, v_type, member_id=None):
    run_exec(
        "INSERT INTO vehicle (vehicle_number, vehicle_type, member_id) VALUES (%s,%s,%s)",
        (number.upper(), v_type, member_id or None)
    )

def get_members():
    return run_query("SELECT * FROM member ORDER BY member_id")

def add_member(name, contact, email):
    run_exec(
        "INSERT INTO member (name, contact_no, email) VALUES (%s,%s,%s)",
        (name, contact, email)
    )

def checkin(vehicle_id, slot_id):
    run_exec(
        "INSERT INTO parking_record (vehicle_id, slot_id) VALUES (%s, %s)",
        (vehicle_id, slot_id)
    )

def checkout(record_id):
    run_exec(
        "UPDATE parking_record SET exit_time=NOW(), payment_status='Paid' WHERE record_id=%s AND exit_time IS NULL",
        (record_id,)
    )

def active_records():
    return run_query("""
        SELECT pr.record_id, v.vehicle_number, v.vehicle_type,
               ps.slot_code, ps.floor_no,
               pr.entry_time,
               ROUND(EXTRACT(EPOCH FROM (NOW()-pr.entry_time))/3600.0,2) AS hrs_parked,
               ROUND(
                   GREATEST(rc.rate_per_hr * EXTRACT(EPOCH FROM (NOW()-pr.entry_time))/3600.0, rc.min_charge)
               ,2) AS current_fee
        FROM parking_record pr
        JOIN vehicle v      ON pr.vehicle_id = v.vehicle_id
        JOIN parking_slot ps ON pr.slot_id    = ps.slot_id
        JOIN rate_card rc    ON v.vehicle_type = rc.vehicle_type
        WHERE pr.exit_time IS NULL
        ORDER BY pr.entry_time
    """)

def history(limit=50):
    return run_query("""
        SELECT pr.record_id, v.vehicle_number, v.vehicle_type,
               ps.slot_code, pr.entry_time, pr.exit_time,
               pr.duration_hr, pr.fee, pr.payment_status,
               COALESCE(m.name,'Guest') AS member_name
        FROM parking_record pr
        JOIN vehicle v       ON pr.vehicle_id = v.vehicle_id
        JOIN parking_slot ps ON pr.slot_id    = ps.slot_id
        LEFT JOIN member m   ON v.member_id   = m.member_id
        WHERE pr.exit_time IS NOT NULL
        ORDER BY pr.exit_time DESC
        LIMIT %s
    """, (limit,))

def revenue_today():
    r = run_query("SELECT COALESCE(SUM(fee),0) AS total FROM parking_record WHERE exit_time::date=CURRENT_DATE AND payment_status='Paid'")
    return float(r[0]['total']) if r else 0.0

def revenue_this_month():
    r = run_query("SELECT COALESCE(SUM(fee),0) AS total FROM parking_record WHERE DATE_TRUNC('month',exit_time)=DATE_TRUNC('month',NOW()) AND payment_status='Paid'")
    return float(r[0]['total']) if r else 0.0

def total_vehicles_today():
    r = run_query("SELECT COUNT(*) AS cnt FROM parking_record WHERE entry_time::date=CURRENT_DATE")
    return int(r[0]['cnt']) if r else 0

def slot_occupancy():
    return run_query("""
        SELECT slot_type,
               COUNT(*) AS total,
               SUM(CASE WHEN status='Occupied' THEN 1 ELSE 0 END) AS occupied,
               SUM(CASE WHEN status='Available' THEN 1 ELSE 0 END) AS available
        FROM parking_slot
        GROUP BY slot_type ORDER BY slot_type
    """)

def hourly_traffic():
    return run_query("""
        SELECT EXTRACT(HOUR FROM entry_time)::INT AS hour, COUNT(*) AS entries
        FROM parking_record
        WHERE entry_time >= NOW() - INTERVAL '7 days'
        GROUP BY hour ORDER BY hour
    """)

def daily_revenue(days=14):
    return run_query("""
        SELECT exit_time::date AS day, COALESCE(SUM(fee),0) AS revenue, COUNT(*) AS trips
        FROM parking_record
        WHERE exit_time IS NOT NULL AND payment_status='Paid'
          AND exit_time >= NOW() - INTERVAL '%s days'
        GROUP BY day ORDER BY day
    """ % days)

def vehicle_type_distribution():
    return run_query("""
        SELECT v.vehicle_type, COUNT(*) AS cnt
        FROM parking_record pr
        JOIN vehicle v ON pr.vehicle_id = v.vehicle_id
        GROUP BY v.vehicle_type
    """)
