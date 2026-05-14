"""
Meter readings module
Handles recording and viewing monthly meter readings
"""

from database import get_connection
from datetime import datetime


MONTHS = [
    "January","February","March","April","May","June",
    "July","August","September","October","November","December"
]


def _pick_month():
    """Prompt user to select month and year."""
    now = datetime.now()
    print("\n  Select Month:")
    for i, m in enumerate(MONTHS, 1):
        print(f"  {i:>2}. {m}")
    choice = input(f"  Month [{now.month}]: ").strip()
    try:
        idx = int(choice) - 1
        if 0 <= idx <= 11:
            month = MONTHS[idx]
        else:
            month = MONTHS[now.month - 1]
    except ValueError:
        month = MONTHS[now.month - 1]

    year_inp = input(f"  Year [{now.year}]: ").strip()
    try:
        year = int(year_inp)
    except ValueError:
        year = now.year

    return month, year


def add_meter_reading():
    """Record a new meter reading for a consumer."""
    print("\n  ── Add Meter Reading ──")
    cid = input("  Consumer ID: ").strip()
    if not cid.isdigit():
        print("  [!] Invalid ID.")
        return

    conn = get_connection()
    consumer = conn.execute(
        "SELECT * FROM consumers WHERE consumer_id = ?", (int(cid),)
    ).fetchone()

    if not consumer:
        print("  [!] Consumer not found.")
        conn.close()
        return

    print(f"\n  Consumer: {consumer['name']} | Meter: {consumer['meter_number']}")
    month, year = _pick_month()

    # Check duplicate
    existing = conn.execute(
        "SELECT * FROM meter_readings WHERE consumer_id=? AND month=? AND year=?",
        (int(cid), month, year)
    ).fetchone()
    if existing:
        print(f"  [!] Reading for {month} {year} already exists for this consumer.")
        conn.close()
        return

    # Find chronologically most recent reading before the selected month/year
    month_idx = MONTHS.index(month)  # 0-based

    # Build list of month names that come before selected month (same year)
    prior_months_same_year = MONTHS[:month_idx]

    if prior_months_same_year:
        placeholders = ",".join(f"'{m}'" for m in prior_months_same_year)
        query = f"""SELECT current_reading, month, year FROM meter_readings
                    WHERE consumer_id=?
                      AND (year < ? OR (year = ? AND month IN ({placeholders})))
                    ORDER BY year DESC, reading_id DESC LIMIT 1"""
        last = conn.execute(query, (int(cid), year, year)).fetchone()
    else:
        # Selected month is January — only look at previous years
        last = conn.execute(
            """SELECT current_reading, month, year FROM meter_readings
               WHERE consumer_id=? AND year < ?
               ORDER BY year DESC, reading_id DESC LIMIT 1""",
            (int(cid), year)
        ).fetchone()

    if last:
        prev = last["current_reading"]
        print(f"  Previous Reading : {prev:.2f}  [auto-filled from {last['month']} {last['year']} — locked]")
    else:
        try:
            prev = float(input("  Previous Reading (opening meter value) [0]: ").strip() or 0)
        except ValueError:
            prev = 0.0

    try:
        curr = float(input("  Current Reading  : ").strip())
    except ValueError:
        print("  [!] Invalid current reading.")
        conn.close()
        return

    if curr < prev:
        print(f"  [!] Current reading ({curr}) cannot be less than previous ({prev}).")
        conn.close()
        return

    try:
        conn.execute(
            """INSERT INTO meter_readings (consumer_id, month, year, previous_reading, current_reading)
               VALUES (?, ?, ?, ?, ?)""",
            (int(cid), month, year, prev, curr)
        )
        conn.commit()
        units = curr - prev
        print(f"\n  [OK] Reading saved. Units consumed: {units:.2f}")
    except Exception as e:
        print(f"\n  [!] Error: {e}")
    finally:
        conn.close()



def view_readings_for_consumer():
    """Display all meter readings for a specific consumer."""
    cid = input("\n  Enter Consumer ID: ").strip()
    if not cid.isdigit():
        print("  [!] Invalid ID.")
        return

    conn = get_connection()
    consumer = conn.execute(
        "SELECT name, meter_number FROM consumers WHERE consumer_id = ?", (int(cid),)
    ).fetchone()

    if not consumer:
        print("  [!] Consumer not found.")
        conn.close()
        return

    rows = conn.execute(
        """SELECT * FROM meter_readings
           WHERE consumer_id = ? ORDER BY year DESC, reading_id DESC""",
        (int(cid),)
    ).fetchall()
    conn.close()

    print(f"\n  Readings for: {consumer['name']} | Meter: {consumer['meter_number']}")
    if not rows:
        print("  [!] No readings found.")
        return

    print(f"\n  {'#':<4} {'Month/Year':<18} {'Previous':<12} {'Current':<12} {'Units':<10} {'Date'}")
    print("  " + "─" * 68)
    for i, r in enumerate(rows, 1):
        print(f"  {i:<4} {r['month']+' '+str(r['year']):<18} {r['previous_reading']:<12.2f} {r['current_reading']:<12.2f} {r['units_consumed']:<10.2f} {r['reading_date']}")
