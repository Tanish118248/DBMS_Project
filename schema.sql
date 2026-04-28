DROP TABLE IF EXISTS parking_record CASCADE;
DROP TABLE IF EXISTS vehicle CASCADE;
DROP TABLE IF EXISTS parking_slot CASCADE;
DROP TABLE IF EXISTS member CASCADE;
DROP TABLE IF EXISTS revenue_log CASCADE;
DROP TABLE IF EXISTS rate_card CASCADE;

CREATE TABLE member (
    member_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    contact_no VARCHAR(15) NOT NULL UNIQUE,
    email VARCHAR(100),
    joined_date DATE DEFAULT CURRENT_DATE
);

CREATE TABLE parking_slot (
    slot_id SERIAL PRIMARY KEY,
    slot_code VARCHAR(10) NOT NULL UNIQUE,
    slot_type VARCHAR(20) NOT NULL CHECK (slot_type IN ('Two-Wheeler', 'Four-Wheeler', 'EV', 'Handicapped')),
    floor_no INT DEFAULT 1,
    status VARCHAR(15) NOT NULL DEFAULT 'Available' CHECK (status IN ('Available', 'Occupied', 'Reserved', 'Maintenance'))
);

CREATE TABLE vehicle (
    vehicle_id SERIAL PRIMARY KEY,
    vehicle_number VARCHAR(20) NOT NULL UNIQUE,
    vehicle_type VARCHAR(20) NOT NULL CHECK (vehicle_type IN ('Two-Wheeler', 'Four-Wheeler', 'EV')),
    member_id INT REFERENCES member(member_id) ON DELETE SET NULL
);

CREATE TABLE parking_record (
    record_id SERIAL PRIMARY KEY,
    vehicle_id INT NOT NULL REFERENCES vehicle(vehicle_id) ON DELETE CASCADE,
    slot_id INT NOT NULL REFERENCES parking_slot(slot_id) ON DELETE RESTRICT,
    entry_time TIMESTAMP DEFAULT NOW(),
    exit_time TIMESTAMP,
    duration_hr NUMERIC(6,2),
    fee NUMERIC(8,2),
    payment_status VARCHAR(10) DEFAULT 'Pending' CHECK (payment_status IN ('Pending', 'Paid', 'Waived'))
);

CREATE TABLE revenue_log (
    log_id SERIAL PRIMARY KEY,
    log_date DATE DEFAULT CURRENT_DATE,
    total_fee NUMERIC(10,2) DEFAULT 0,
    record_count INT DEFAULT 0
);

CREATE TABLE rate_card (
    vehicle_type VARCHAR(20) PRIMARY KEY,
    rate_per_hr NUMERIC(6,2) NOT NULL,
    min_charge NUMERIC(6,2) DEFAULT 0
);

INSERT INTO rate_card VALUES
('Two-Wheeler', 20.00, 20.00),
('Four-Wheeler', 50.00, 50.00),
('EV', 30.00, 30.00);

INSERT INTO parking_slot (slot_code, slot_type, floor_no) VALUES
('A-01', 'Four-Wheeler', 1),
('A-02', 'Four-Wheeler', 1),
('A-03', 'Four-Wheeler', 1),
('A-04', 'Four-Wheeler', 1),
('A-05', 'Four-Wheeler', 1),
('B-01', 'Two-Wheeler', 1),
('B-02', 'Two-Wheeler', 1),
('B-03', 'Two-Wheeler', 1),
('B-04', 'Two-Wheeler', 1),
('B-05', 'Two-Wheeler', 1),
('C-01', 'EV', 1),
('C-02', 'EV', 1),
('H-01', 'Handicapped', 1),
('A-06', 'Four-Wheeler', 2),
('A-07', 'Four-Wheeler', 2),
('A-08', 'Four-Wheeler', 2),
('B-06', 'Two-Wheeler', 2),
('B-07', 'Two-Wheeler', 2),
('B-08', 'Two-Wheeler', 2),
('C-03', 'EV', 2);

INSERT INTO member (name, contact_no, email) VALUES
('Tanish Garg', '9876543210', 'tanish@thapar.edu'),
('Gautam Jindal', '9876543211', 'gautam@thapar.edu'),
('Priya Sharma', '9876543212', 'priya@example.com');

INSERT INTO vehicle (vehicle_number, vehicle_type, member_id) VALUES
('PB-11-AB-1234', 'Four-Wheeler', 1),
('PB-11-CD-5678', 'Two-Wheeler', 2),
('PB-11-EV-0001', 'EV', 3),
('HR-26-ZZ-9999', 'Four-Wheeler', NULL);

CREATE OR REPLACE FUNCTION calculate_fee(v_type VARCHAR, hrs NUMERIC)
RETURNS NUMERIC AS $$
DECLARE
    rate_val NUMERIC;
    min_val NUMERIC;
    total_fee NUMERIC;
BEGIN
    SELECT rate_per_hr, min_charge INTO rate_val, min_val
    FROM rate_card
    WHERE vehicle_type = v_type;

    total_fee := ROUND(rate_val * hrs, 2);

    IF total_fee < min_val THEN
        total_fee := min_val;
    END IF;
    RETURN total_fee;
EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RAISE NOTICE 'Vehicle type % not found in rate_card', v_type;
        RETURN 0;
    WHEN OTHERS THEN
        RAISE NOTICE 'Some error occurred in calculate_fee: %', SQLERRM;
        RETURN 0;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION update_slot_status()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE parking_slot SET status = 'Occupied' WHERE slot_id = NEW.slot_id;

    ELSIF TG_OP = 'UPDATE' THEN
        IF NEW.exit_time IS NOT NULL AND OLD.exit_time IS NULL THEN
            NEW.duration_hr := ROUND(
                EXTRACT(EPOCH FROM (NEW.exit_time - NEW.entry_time)) / 3600.0,
            2);
            NEW.fee := calculate_fee(
                (SELECT vehicle_type FROM vehicle WHERE vehicle_id = NEW.vehicle_id),
                NEW.duration_hr
            );
            UPDATE parking_slot SET status = 'Available' WHERE slot_id = NEW.slot_id;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


CREATE TRIGGER trg_slot_status
BEFORE INSERT OR UPDATE ON parking_record
FOR EACH ROW
EXECUTE FUNCTION update_slot_status();

CREATE OR REPLACE PROCEDURE checkout_vehicle(p_record_id INT)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE parking_record
    SET exit_time = NOW(),
        payment_status = 'Paid'
    WHERE record_id = p_record_id
    AND exit_time IS NULL;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Record id % not found or vehicle already checked out', p_record_id;
    END IF;
    COMMIT;
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        RAISE NOTICE 'Checkout failed for record %: %', p_record_id, SQLERRM;
END;
$$;

CREATE OR REPLACE PROCEDURE show_active_sessions()
LANGUAGE plpgsql AS $$
DECLARE
    session_cursor CURSOR FOR
        SELECT pr.record_id, v.vehicle_number, ps.slot_code, pr.entry_time
        FROM parking_record pr
        JOIN vehicle v ON pr.vehicle_id = v.vehicle_id
        JOIN parking_slot ps ON pr.slot_id = ps.slot_id
        WHERE pr.exit_time IS NULL;
    v_record_id INT;
    v_vehicle_number VARCHAR;
    v_slot_code VARCHAR;
    v_entry_time TIMESTAMP;
BEGIN
    OPEN session_cursor;
    LOOP
        FETCH session_cursor INTO v_record_id, v_vehicle_number, v_slot_code, v_entry_time;
        EXIT WHEN NOT FOUND;
        RAISE NOTICE 'Record: % | Vehicle: % | Slot: % | Entry: %',
            v_record_id, v_vehicle_number, v_slot_code, v_entry_time;
    END LOOP;
    CLOSE session_cursor;
EXCEPTION
    WHEN OTHERS THEN
        RAISE NOTICE 'Error in show_active_sessions: %', SQLERRM;
END;
$$;

CREATE OR REPLACE PROCEDURE update_revenue_log()
LANGUAGE plpgsql AS $$
DECLARE
    rev_cursor CURSOR FOR
        SELECT exit_time::DATE AS log_date,
               SUM(fee) AS total,
               COUNT(*) AS cnt
        FROM parking_record
        WHERE exit_time IS NOT NULL
        AND payment_status = 'Paid'
        GROUP BY exit_time::DATE;

    v_date DATE;
    v_total NUMERIC;
    v_cnt INT;
BEGIN
    DELETE FROM revenue_log;
    OPEN rev_cursor;
    LOOP
        FETCH rev_cursor INTO v_date, v_total, v_cnt;
        EXIT WHEN NOT FOUND;
        INSERT INTO revenue_log (log_date, total_fee, record_count)
        VALUES (v_date, v_total, v_cnt);
    END LOOP;
    CLOSE rev_cursor;
    COMMIT;
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        RAISE NOTICE 'Error in update_revenue_log: %', SQLERRM;
END;
$$;

CREATE OR REPLACE VIEW view_available_slots AS
SELECT slot_id, slot_code, slot_type, floor_no
FROM parking_slot
WHERE status = 'Available';

CREATE OR REPLACE VIEW view_active_sessions AS
SELECT
    pr.record_id,
    v.vehicle_number,
    v.vehicle_type,
    ps.slot_code,
    ps.floor_no,
    pr.entry_time,
    ROUND(EXTRACT(EPOCH FROM (NOW() - pr.entry_time)) / 3600.0, 2) AS hours_parked
FROM parking_record pr
JOIN vehicle v ON pr.vehicle_id = v.vehicle_id
JOIN parking_slot ps ON pr.slot_id = ps.slot_id
WHERE pr.exit_time IS NULL;


CREATE OR REPLACE VIEW view_revenue_by_type AS
SELECT
    v.vehicle_type,
    COUNT(*) AS total_trips,
    SUM(pr.fee) AS total_revenue,
    ROUND(AVG(pr.fee), 2) AS avg_fee
FROM parking_record pr
JOIN vehicle v ON pr.vehicle_id = v.vehicle_id
WHERE pr.exit_time IS NOT NULL
AND pr.payment_status = 'Paid'
GROUP BY v.vehicle_type;


CREATE OR REPLACE VIEW view_member_history AS
SELECT
    m.name AS member_name,
    m.contact_no,
    v.vehicle_number,
    ps.slot_code,
    pr.entry_time,
    pr.exit_time,
    pr.fee
FROM parking_record pr
JOIN vehicle v ON pr.vehicle_id = v.vehicle_id
JOIN parking_slot ps ON pr.slot_id = ps.slot_id
LEFT JOIN member m ON v.member_id = m.member_id
WHERE pr.exit_time IS NOT NULL;
