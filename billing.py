"""
Billing module
Handles bill generation, calculation, and payment tracking
"""

from database import get_connection
from datetime import datetime, timedelta


# ── Tariff Rates ─────────────────────────────────────────────────────────────

TARIFF = {
    "Domestic": {
        "fixed_charge": 50.0,          # flat monthly fixed charge
        "slabs": [
            (100,  3.50),   # 0–100 units  : ₹3.50/unit
            (200,  5.00),   # 101–200 units : ₹5.00/unit
            (300,  6.50),   # 201–300 units : ₹6.50/unit
            (float("inf"), 8.00),       # >300 units    : ₹8.00/unit
        ],
    },
    "Commercial": {
        "fixed_charge": 150.0,
        "slabs": [
            (200,  6.00),
            (500,  7.50),
            (float("inf"), 9.00),
        ],
    },
    "Industrial": {
        "fixed_charge": 500.0,
        "slabs": [
            (500,  5.50),
            (1000, 7.00),
            (float("inf"), 8.50),
        ],
    },
}


def _calculate_unit_charge(units, slabs):
    """Calculate total unit charge based on slab rates."""
    total    = 0.0
    previous = 0
    for limit, rate in slabs:
        if units <= 0:
            break
        if limit == float("inf"):
            taxable = units
        else:
            taxable = min(units, limit - previous)
        total    += taxable * rate
        units    -= taxable
        previous  = limit
    return round(total, 2)


def generate_bill():
    """Generate a bill from an existing meter reading."""
    print("\n  ── Generate Bill ──")
    cid = input("  Consumer ID: ").strip()
    if not cid.isdigit():
        print("  [!] Invalid ID.")
        return

    conn     = get_connection()
    consumer = conn.execute(
        "SELECT * FROM consumers WHERE consumer_id = ?", (int(cid),)
    ).fetchone()

    if not consumer:
        print("  [!] Consumer not found.")
        conn.close()
        return

    # List readings that don't yet have a bill
    readings = conn.execute(
        """SELECT mr.* FROM meter_readings mr
           LEFT JOIN bills b ON b.reading_id = mr.reading_id
           WHERE mr.consumer_id = ? AND b.bill_id IS NULL
           ORDER BY mr.year DESC, mr.reading_id DESC""",
        (int(cid),)
    ).fetchall()

    if not readings:
        print("  [!] No un-billed readings found for this consumer.")
        conn.close()
        return

    print(f"\n  Un-billed readings for: {consumer['name']}")
    print(f"  {'#':<4} {'Reading ID':<12} {'Month/Year':<18} {'Units'}")
    print("  " + "─" * 50)
    for i, r in enumerate(readings, 1):
        print(f"  {i:<4} {r['reading_id']:<12} {r['month']+' '+str(r['year']):<18} {r['units_consumed']:.2f}")

    choice = input("\n  Select reading # to bill: ").strip()
    try:
        selected = readings[int(choice) - 1]
    except (ValueError, IndexError):
        print("  [!] Invalid selection.")
        conn.close()
        return

    conn_type    = consumer["connection_type"]
    tariff       = TARIFF.get(conn_type, TARIFF["Domestic"])
    fixed_charge = tariff["fixed_charge"]
    unit_charge  = _calculate_unit_charge(selected["units_consumed"], tariff["slabs"])
    total        = round(fixed_charge + unit_charge, 2)
    due_date     = (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d")

    try:
        conn.execute(
            """INSERT INTO bills
               (consumer_id, reading_id, month, year, units_consumed,
                fixed_charge, unit_charge, total_amount, due_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (int(cid), selected["reading_id"], selected["month"], selected["year"],
             selected["units_consumed"], fixed_charge, unit_charge, total, due_date)
        )
        conn.commit()
        print(f"""
  ╔══════════════════════════════════════════╗
  ║          ELECTRICITY BILL                ║
  ╠══════════════════════════════════════════╣
  ║  Consumer  : {consumer['name']:<28}║
  ║  Meter No. : {consumer['meter_number']:<28}║
  ║  Period    : {selected['month']+' '+str(selected['year']):<28}║
  ║  Units     : {selected['units_consumed']:<28.2f}║
  ║  Fixed     : ₹{fixed_charge:<27.2f}║
  ║  Unit Chg  : ₹{unit_charge:<27.2f}║
  ║  ─────────────────────────────────────  ║
  ║  TOTAL     : ₹{total:<27.2f}║
  ║  Due Date  : {due_date:<28}║
  ╚══════════════════════════════════════════╝""")
    except Exception as e:
        print(f"\n  [!] Error: {e}")
    finally:
        conn.close()


def view_bills_for_consumer():
    """Display all bills for a consumer."""
    cid = input("\n  Enter Consumer ID: ").strip()
    if not cid.isdigit():
        print("  [!] Invalid ID.")
        return

    conn     = get_connection()
    consumer = conn.execute(
        "SELECT name FROM consumers WHERE consumer_id = ?", (int(cid),)
    ).fetchone()

    if not consumer:
        print("  [!] Consumer not found.")
        conn.close()
        return

    rows = conn.execute(
        """SELECT * FROM bills WHERE consumer_id = ?
           ORDER BY year DESC, bill_id DESC""",
        (int(cid),)
    ).fetchall()
    conn.close()

    print(f"\n  Bills for: {consumer['name']}")
    if not rows:
        print("  [!] No bills found.")
        return

    print(f"\n  {'Bill ID':<9} {'Period':<18} {'Units':<8} {'Amount':<12} {'Status':<10} {'Due Date'}")
    print("  " + "─" * 70)
    for r in rows:
        period = f"{r['month']} {r['year']}"
        print(f"  {r['bill_id']:<9} {period:<18} {r['units_consumed']:<8.2f} ₹{r['total_amount']:<11.2f} {r['payment_status']:<10} {r['due_date']}")


def record_payment():
    """Record payment for a bill."""
    print("\n  ── Record Payment ──")
    bill_id = input("  Bill ID: ").strip()
    if not bill_id.isdigit():
        print("  [!] Invalid Bill ID.")
        return

    conn = get_connection()
    bill = conn.execute(
        """SELECT b.*, c.name FROM bills b
           JOIN consumers c ON c.consumer_id = b.consumer_id
           WHERE b.bill_id = ?""",
        (int(bill_id),)
    ).fetchone()

    if not bill:
        print("  [!] Bill not found.")
        conn.close()
        return

    if bill["payment_status"] == "Paid":
        print(f"  [!] Bill #{bill_id} is already fully Paid.")
        conn.close()
        return

    # Sum any previous partial payments
    already_paid = conn.execute(
        "SELECT COALESCE(SUM(amount_paid), 0) FROM payments WHERE bill_id=?",
        (int(bill_id),)
    ).fetchone()[0]
    remaining = round(bill["total_amount"] - already_paid, 2)

    if remaining <= 0:
        print(f"  [!] Bill #{bill_id} is fully covered by previous payments.")
        conn.execute("UPDATE bills SET payment_status='Paid' WHERE bill_id=?", (int(bill_id),))
        conn.commit()
        conn.close()
        return

    print(f"  Total Bill   : Rs.{bill['total_amount']:.2f}")
    if already_paid > 0:
        print(f"  Already Paid : Rs.{already_paid:.2f}")
        print(f"  Remaining    : Rs.{remaining:.2f}")

    print(f"\n  Bill for {bill['name']} | {bill['month']} {bill['year']} | Amount: ₹{bill['total_amount']:.2f}")
    print("  Payment Modes: 1-Cash  2-Online  3-Cheque  4-Card")
    mode_map = {"1": "Cash", "2": "Online", "3": "Cheque", "4": "Card"}
    mode     = mode_map.get(input("  Mode [1]: ").strip(), "Cash")
    remarks  = input("  Remarks (opt.): ").strip() or None

    try:
        amt = float(input(f"  Amount paid [Rs.{remaining:.2f}]: ").strip() or remaining)
    except ValueError:
        amt = remaining

    if amt <= 0:
        print("  [!] Amount must be greater than zero.")
        conn.close()
        return

    if amt > remaining:
        print(f"  [!] Amount Rs.{amt:.2f} exceeds remaining balance Rs.{remaining:.2f}. Capping to remaining.")
        amt = remaining

    total_now_paid = round(already_paid + amt, 2)

    # Determine new status
    if total_now_paid >= bill["total_amount"]:
        new_status = "Paid"
        status_msg = "Bill is now FULLY PAID."
    else:
        new_status = "Partially Paid"
        still_due  = round(bill["total_amount"] - total_now_paid, 2)
        status_msg = f"Partially Paid. Still due: Rs.{still_due:.2f}"

    try:
        conn.execute(
            """INSERT INTO payments (bill_id, consumer_id, amount_paid, payment_mode, remarks)
               VALUES (?, ?, ?, ?, ?)""",
            (int(bill_id), bill["consumer_id"], amt, mode, remarks)
        )
        conn.execute(
            "UPDATE bills SET payment_status=? WHERE bill_id=?",
            (new_status, int(bill_id))
        )
        conn.commit()
        print(f"\n  [OK] Payment of Rs.{amt:.2f} recorded. {status_msg}")
    except Exception as e:
        print(f"\n  [!] Error: {e}")
    finally:
        conn.close()


def view_all_unpaid_bills():
    """Display all unpaid bills across all consumers."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT b.bill_id, c.name, c.meter_number, b.month, b.year,
                  b.total_amount, b.due_date
           FROM bills b JOIN consumers c ON c.consumer_id = b.consumer_id
           WHERE b.payment_status = 'Unpaid'
           ORDER BY b.due_date""",
    ).fetchall()
    conn.close()

    if not rows:
        print("\n  [✓] No unpaid bills found.")
        return

    print(f"\n  {'Bill ID':<9} {'Consumer':<20} {'Meter':<14} {'Period':<16} {'Amount':<12} {'Due Date'}")
    print("  " + "─" * 82)
    for r in rows:
        period = f"{r['month']} {r['year']}"
        print(f"  {r['bill_id']:<9} {r['name']:<20} {r['meter_number']:<14} {period:<16} ₹{r['total_amount']:<11.2f} {r['due_date']}")
    print(f"\n  Total unpaid bills: {len(rows)}")
