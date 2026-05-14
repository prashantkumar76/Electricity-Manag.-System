"""
Electricity Bill Management System
Main entry point - Menu-driven CLI interface
"""

import os
import sys

# Force UTF-8 output on Windows so box-drawing characters render correctly
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from database import initialize_database, get_connection
from consumers import (
    add_consumer, view_all_consumers, view_consumer_by_id,
    update_consumer, delete_consumer, search_consumer
)
from readings import add_meter_reading, view_readings_for_consumer
from billing import (
    generate_bill, view_bills_for_consumer,
    record_payment, view_all_unpaid_bills
)
from reports import monthly_report, consumer_billing_history, overall_summary


# ── Menu helpers ──────────────────────────────────────────────────────────────

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def pause():
    input("\n  Press Enter to continue...")


def banner():
    print("""
  +------------------------------------------------------+
  |   ** ELECTRICITY BILL MANAGEMENT SYSTEM **           |
  |         Powered by Python & SQLite3                  |
  +------------------------------------------------------+""")


# ── Sub-menus ─────────────────────────────────────────────────────────────────

def consumer_menu():
    while True:
        clear_screen()
        banner()
        print("""
  ── Consumer Management ──
  1. Add New Consumer
  2. View All Consumers
  3. View Consumer by ID / Meter Number
  4. Search Consumer
  5. Update Consumer
  6. Delete Consumer
  0. Back to Main Menu""")
        choice = input("\n  Choose: ").strip()
        clear_screen()
        if   choice == "1": add_consumer()
        elif choice == "2": view_all_consumers()
        elif choice == "3": view_consumer_by_id()
        elif choice == "4": search_consumer()
        elif choice == "5": update_consumer()
        elif choice == "6": delete_consumer()
        elif choice == "0": break
        else: print("  [!] Invalid option.")
        pause()


def readings_menu():
    while True:
        clear_screen()
        banner()
        print("""
  ── Meter Readings ──
  1. Add Meter Reading
  2. View Readings for Consumer
  0. Back to Main Menu""")
        choice = input("\n  Choose: ").strip()
        clear_screen()
        if   choice == "1": add_meter_reading()
        elif choice == "2": view_readings_for_consumer()
        elif choice == "0": break
        else: print("  [!] Invalid option.")
        pause()


def billing_menu():
    while True:
        clear_screen()
        banner()
        print("""
  ── Billing & Payments ──
  1. Generate Bill (from meter reading)
  2. View Bills for Consumer
  3. View All Unpaid Bills
  4. Record Payment
  0. Back to Main Menu""")
        choice = input("\n  Choose: ").strip()
        clear_screen()
        if   choice == "1": generate_bill()
        elif choice == "2": view_bills_for_consumer()
        elif choice == "3": view_all_unpaid_bills()
        elif choice == "4": record_payment()
        elif choice == "0": break
        else: print("  [!] Invalid option.")
        pause()


def reports_menu():
    while True:
        clear_screen()
        banner()
        print("""
  ── Reports ──
  1. Monthly Billing Report
  2. Consumer Billing History
  3. Overall System Summary
  0. Back to Main Menu""")
        choice = input("\n  Choose: ").strip()
        clear_screen()
        if   choice == "1": monthly_report()
        elif choice == "2": consumer_billing_history()
        elif choice == "3": overall_summary()
        elif choice == "0": break
        else: print("  [!] Invalid option.")
        pause()


# ── Reset ────────────────────────────────────────────────────────────────────

def reset_database():
    """Wipe all data and reset auto-increment counters."""
    print("\n  [WARNING] This will permanently delete ALL consumers, readings, bills, and payments.")
    confirm1 = input("  Type YES to confirm: ").strip()
    if confirm1 != "YES":
        print("  [!] Reset cancelled.")
        return
    confirm2 = input("  Type RESET again to proceed: ").strip()
    if confirm2 != "RESET":
        print("  [!] Reset cancelled.")
        return

    conn = get_connection()
    try:
        for table in ["payments", "bills", "meter_readings", "consumers", "sqlite_sequence"]:
            conn.execute(f"DELETE FROM {table}")
        conn.commit()
        print("\n  [OK] All data deleted. ID counters reset. Fresh start!")
    except Exception as e:
        print(f"\n  [!] Error during reset: {e}")
    finally:
        conn.close()


# ── Main Menu ─────────────────────────────────────────────────────────────────

def main():
    initialize_database()

    while True:
        clear_screen()
        banner()
        print("""
  -- Main Menu --
  1. Consumer Management
  2. Meter Readings
  3. Billing & Payments
  4. Reports
  5. Reset Database (delete all data)
  0. Exit""")
        choice = input("\n  Choose: ").strip()

        if   choice == "1": consumer_menu()
        elif choice == "2": readings_menu()
        elif choice == "3": billing_menu()
        elif choice == "4": reports_menu()
        elif choice == "5": reset_database(); pause()
        elif choice == "0":
            print("\n  Goodbye!")
            break
        else:
            print("  [!] Invalid option.")
            pause()


if __name__ == "__main__":
    main()
