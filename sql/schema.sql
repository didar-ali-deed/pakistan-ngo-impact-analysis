-- PostgreSQL target schema for cleaned CSVs.
-- Load dimensions before the two event tables. Nullable fields reflect imperfect source data.
CREATE SCHEMA IF NOT EXISTS ngo_analysis;
SET search_path TO ngo_analysis;

CREATE TABLE IF NOT EXISTS donors (
    donor_id BIGINT PRIMARY KEY,
    name TEXT,
    donor_type TEXT,
    email TEXT,
    phone TEXT,
    city TEXT,
    country TEXT,
    is_anonymous SMALLINT,
    is_active SMALLINT,
    joined_date DATE,
    notes TEXT,
    created_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS households (
    household_id BIGINT PRIMARY KEY,
    household_code TEXT,
    head_name TEXT,
    head_cnic TEXT,
    gender TEXT,
    district TEXT,
    village TEXT,
    phone TEXT,
    family_size INTEGER,
    children_count INTEGER,
    monthly_income NUMERIC(14,2),
    housing_type TEXT,
    poverty_category TEXT,
    has_disability SMALLINT,
    registered_date DATE,
    notes TEXT,
    created_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS programs (
    program_id BIGINT PRIMARY KEY,
    program_code TEXT,
    name TEXT,
    sector TEXT,
    description TEXT,
    target_district TEXT,
    budget NUMERIC(18,2),
    target_households INTEGER,
    start_date DATE,
    end_date DATE,
    is_active SMALLINT,
    created_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS donations (
    donation_id BIGINT PRIMARY KEY,
    donor_id BIGINT REFERENCES donors(donor_id),
    program_id BIGINT REFERENCES programs(program_id),
    amount NUMERIC(18,2),
    currency CHAR(3),
    method TEXT,
    reference_no TEXT,
    donation_date DATE,
    is_recurring SMALLINT,
    remarks TEXT,
    created_at TIMESTAMP,
    amount_pkr NUMERIC(18,2)
);

CREATE TABLE IF NOT EXISTS assistance (
    assistance_id BIGINT PRIMARY KEY,
    household_id BIGINT REFERENCES households(household_id),
    program_id BIGINT REFERENCES programs(program_id),
    aid_type TEXT,
    item_description TEXT,
    quantity NUMERIC(12,2),
    value NUMERIC(18,2),
    given_date DATE,
    delivered_by TEXT,
    is_verified SMALLINT,
    verified_date DATE,
    remarks TEXT,
    created_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_assistance_household ON assistance(household_id);
CREATE INDEX IF NOT EXISTS idx_assistance_program ON assistance(program_id);
CREATE INDEX IF NOT EXISTS idx_assistance_given_date ON assistance(given_date);
CREATE INDEX IF NOT EXISTS idx_donations_donor ON donations(donor_id);
CREATE INDEX IF NOT EXISTS idx_donations_program ON donations(program_id);
CREATE INDEX IF NOT EXISTS idx_donations_date ON donations(donation_date);
