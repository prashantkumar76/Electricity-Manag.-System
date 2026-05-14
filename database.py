"""
Database module for Electricity Bill Management System
Handles SQLite3 connection and table creation
"""

import sqlite3
import os

DB_NAME = "electricity_bill.db"


def get_connection():
    """Returns a connection to the SQLite database."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Access columns by name
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    """Creates all required tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()

    # --- Consumers Table ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS consumers (
            consumer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT    NOT NULL,
            address       TEXT    NOT NULL,
            meter_number  TEXT    NOT NULL UNIQUE,
            phone         TEXT,
            email         TEXT,
            connection_type TEXT  NOT NULL DEFAULT 'Domestic',
            created_at    TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
        )
    """)

    # --- Meter Readings Table ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meter_readings (
            reading_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            consumer_id     INTEGER NOT NULL,
            month           TEXT    NOT NULL,
            year            INTEGER NOT NULL,
            previous_reading REAL   NOT NULL DEFAULT 0,
            current_reading  REAL   NOT NULL,
            units_consumed   REAL   GENERATED ALWAYS AS (current_reading - previous_reading) STORED,
            reading_date    TEXT    NOT NULL DEFAULT (date('now','localtime')),
            FOREIGN KEY (consumer_id) REFERENCES consumers(consumer_id) ON DELETE CASCADE,
            UNIQUE(consumer_id, month, year)
        )
    """)

    # --- Bills Table ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bills (
            bill_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            consumer_id     INTEGER NOT NULL,
            reading_id      INTEGER NOT NULL,
            month           TEXT    NOT NULL,
            year            INTEGER NOT NULL,
            units_consumed  REAL    NOT NULL,
            fixed_charge    REAL    NOT NULL,
            unit_charge     REAL    NOT NULL,
            total_amount    REAL    NOT NULL,
            due_date        TEXT    NOT NULL,
            payment_status  TEXT    NOT NULL DEFAULT 'Unpaid',
            generated_at    TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (consumer_id) REFERENCES consumers(consumer_id) ON DELETE CASCADE,
            FOREIGN KEY (reading_id)  REFERENCES meter_readings(reading_id) ON DELETE CASCADE
        )
    """)

    # --- Payments Table ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            payment_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id         INTEGER NOT NULL,
            consumer_id     INTEGER NOT NULL,
            amount_paid     REAL    NOT NULL,
            payment_mode    TEXT    NOT NULL DEFAULT 'Cash',
            payment_date    TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
            remarks         TEXT,
            FOREIGN KEY (bill_id)     REFERENCES bills(bill_id) ON DELETE CASCADE,
            FOREIGN KEY (consumer_id) REFERENCES consumers(consumer_id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()
    print("[OK] Database initialized successfully.")
