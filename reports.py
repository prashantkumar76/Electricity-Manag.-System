"""
Reports module
Generates billing history reports and summaries
"""

from database import get_connection


def monthly_report():
    """Show a billing summary for a selected month and year."""
    from datetime import datetime
    now   = datetime.now()
    month = input(f"  Month (e.g. January) [{datetime.now().strftime('%B')}]: ").strip() or datetime.now().strftime("%B")
    year  = input(f"  Year [{now.year}]: ").strip()
    try:
        year = int(year)
    except ValueError:
        year = now.year

    conn = get_connection()
    rows = conn.execute(
        """SELECT b.bill_id, c.name, c.meter_number, b.units_consumed,
                  b.total_amount, b.payment_status, b.due_date
           FROM bills b JOIN consumers c ON c.consumer_id = b.consumer_id
           WHERE b.month=? AND b.year=?
           ORDER BY b.bill_id""",
        (month, year)
    ).fetchall()
    conn.close()

    print(f"\n  ── Monthly Report: {month} {year} ──")
    if not rows:
        print("  [!] No bills found for this period.")
        return

    total_billed = sum(r["total_amount"] for r in rows)
    total_paid   = sum(r["total_amount"] for r in rows if r["payment_status"] == "Paid")
    total_unpaid = total_billed - total_paid

    print(f"  {'Bill ID':<9} {'Consumer':<20} {'Units':<8} {'Amount':<12} {'Status'}")
    print("  " + "─" * 62)
    for r in rows:
        print(f"  {r['bill_id']:<9} {r['name']:<20} {r['units_consumed']:<8.2f} ₹{r['total_amount']:<11.2f} {r['payment_status']}")

    print(f"""
  ┌─────────────────────────────────────────┐
  │  Total Bills   : {len(rows):<24}│
  │  Total Billed  : ₹{total_billed:<23.2f}│
  │  Total Paid    : ₹{total_paid:<23.2f}│
  │  Total Unpaid  : ₹{total_unpaid:<23.2f}│
  └─────────────────────────────────────────┘""")


def consumer_billing_history():
    """Full billing history for a single consumer."""
    cid = input("\n  Enter Consumer ID: ").strip()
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

    rows = conn.execute(
        """SELECT b.*, p.amount_paid, p.payment_date, p.payment_mode
           FROM bills b
           LEFT JOIN payments p ON p.bill_id = b.bill_id
           WHERE b.consumer_id = ?
           ORDER BY b.year DESC, b.bill_id DESC""",
        (int(cid),)
    ).fetchall()
    conn.close()

    print(f"\n  Billing History: {consumer['name']} | Meter: {consumer['meter_number']}")
    if not rows:
        print("  [!] No billing history found.")
        return

    for r in rows:
        paid_info = f"₹{r['amount_paid']:.2f} via {r['payment_mode']} on {r['payment_date']}" if r["amount_paid"] else "–"
        print(f"""
  Bill #{r['bill_id']} | {r['month']} {r['year']}
    Units     : {r['units_consumed']:.2f}
    Amount    : ₹{r['total_amount']:.2f}  (Fixed: ₹{r['fixed_charge']:.2f} + Units: ₹{r['unit_charge']:.2f})
    Status    : {r['payment_status']}
    Due Date  : {r['due_date']}
    Payment   : {paid_info}""")


def overall_summary():
    """Show a high-level database summary."""
    conn = get_connection()

    total_consumers = conn.execute("SELECT COUNT(*) FROM consumers").fetchone()[0]
    total_bills     = conn.execute("SELECT COUNT(*) FROM bills").fetchone()[0]
    total_paid      = conn.execute("SELECT COUNT(*) FROM bills WHERE payment_status='Paid'").fetchone()[0]
    total_unpaid    = conn.execute("SELECT COUNT(*) FROM bills WHERE payment_status='Unpaid'").fetchone()[0]
    revenue         = conn.execute("SELECT COALESCE(SUM(amount_paid),0) FROM payments").fetchone()[0]
    pending_amt     = conn.execute(
        "SELECT COALESCE(SUM(total_amount),0) FROM bills WHERE payment_status='Unpaid'"
    ).fetchone()[0]
    conn.close()

    print(f"""
  ╔══════════════════════════════════════════╗
  ║         SYSTEM SUMMARY                  ║
  ╠══════════════════════════════════════════╣
  ║  Total Consumers  : {total_consumers:<22}║
  ║  Total Bills      : {total_bills:<22}║
  ║  Paid Bills       : {total_paid:<22}║
  ║  Unpaid Bills     : {total_unpaid:<22}║
  ║  Revenue Collected: ₹{revenue:<21.2f}║
  ║  Pending Amount   : ₹{pending_amt:<21.2f}║
  ╚══════════════════════════════════════════╝""")
