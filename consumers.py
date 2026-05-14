"""
Consumer management module
Handles Add, View, Update, Delete operations for consumers
"""

from database import get_connection


# ── helpers ──────────────────────────────────────────────────────────────────

def _print_consumer(c):
    print(f"""
  ┌─────────────────────────────────────────┐
  │  Consumer ID   : {c['consumer_id']}
  │  Name          : {c['name']}
  │  Address       : {c['address']}
  │  Meter No.     : {c['meter_number']}
  │  Phone         : {c['phone'] or 'N/A'}
  │  Email         : {c['email'] or 'N/A'}
  │  Conn. Type    : {c['connection_type']}
  │  Registered On : {c['created_at']}
  └─────────────────────────────────────────┘""")


# ── public functions ──────────────────────────────────────────────────────────

def add_consumer():
    """Prompt for details and insert a new consumer."""
    print("\n  ── Add New Consumer ──")
    name    = input("  Name          : ").strip()
    address = input("  Address       : ").strip()
    meter   = input("  Meter Number  : ").strip()
    phone   = input("  Phone (opt.)  : ").strip() or None
    email   = input("  Email (opt.)  : ").strip() or None

    print("  Connection Types: 1-Domestic  2-Commercial  3-Industrial")
    ct_choice = input("  Choose type [1]: ").strip()
    conn_type = {"1": "Domestic", "2": "Commercial", "3": "Industrial"}.get(ct_choice, "Domestic")

    if not (name and address and meter):
        print("  [!] Name, Address, and Meter Number are required.")
        return

    try:
        conn = get_connection()
        conn.execute(
            """INSERT INTO consumers (name, address, meter_number, phone, email, connection_type)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, address, meter, phone, email, conn_type)
        )
        conn.commit()
        print(f"\n  [✓] Consumer '{name}' added successfully.")
    except Exception as e:
        print(f"\n  [!] Error: {e}")
    finally:
        conn.close()


def view_all_consumers():
    """Display all registered consumers in a table."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM consumers ORDER BY consumer_id"
    ).fetchall()
    conn.close()

    if not rows:
        print("\n  [!] No consumers registered yet.")
        return

    print(f"\n  {'ID':<5} {'Name':<20} {'Meter No.':<15} {'Type':<12} {'Phone':<14}")
    print("  " + "─" * 68)
    for r in rows:
        print(f"  {r['consumer_id']:<5} {r['name']:<20} {r['meter_number']:<15} {r['connection_type']:<12} {r['phone'] or 'N/A':<14}")
    print(f"\n  Total consumers: {len(rows)}")


def view_consumer_by_id():
    """View full details of a consumer by ID or meter number."""
    search = input("\n  Enter Consumer ID or Meter Number: ").strip()
    conn   = get_connection()

    if search.isdigit():
        row = conn.execute(
            "SELECT * FROM consumers WHERE consumer_id = ?", (int(search),)
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT * FROM consumers WHERE meter_number = ?", (search,)
        ).fetchone()

    conn.close()

    if row:
        _print_consumer(row)
    else:
        print("  [!] Consumer not found.")


def update_consumer():
    """Update an existing consumer's details."""
    cid = input("\n  Enter Consumer ID to update: ").strip()
    if not cid.isdigit():
        print("  [!] Invalid ID.")
        return

    conn = get_connection()
    row  = conn.execute(
        "SELECT * FROM consumers WHERE consumer_id = ?", (int(cid),)
    ).fetchone()

    if not row:
        print("  [!] Consumer not found.")
        conn.close()
        return

    print(f"\n  Updating: {row['name']} (leave blank to keep current)")
    name    = input(f"  Name [{row['name']}]        : ").strip() or row['name']
    address = input(f"  Address [{row['address']}] : ").strip() or row['address']
    phone   = input(f"  Phone [{row['phone']}]     : ").strip() or row['phone']
    email   = input(f"  Email [{row['email']}]     : ").strip() or row['email']
    print("  Connection Types: 1-Domestic  2-Commercial  3-Industrial")
    ct_choice = input(f"  Conn. Type [{row['connection_type']}] (1/2/3): ").strip()
    conn_type = {"1": "Domestic", "2": "Commercial", "3": "Industrial"}.get(ct_choice, row['connection_type'])

    try:
        conn.execute(
            """UPDATE consumers
               SET name=?, address=?, phone=?, email=?, connection_type=?
               WHERE consumer_id=?""",
            (name, address, phone, email, conn_type, int(cid))
        )
        conn.commit()
        print("\n  [✓] Consumer updated successfully.")
    except Exception as e:
        print(f"\n  [!] Error: {e}")
    finally:
        conn.close()


def delete_consumer():
    """Delete a consumer (and cascades to readings/bills/payments)."""
    cid = input("\n  Enter Consumer ID to delete: ").strip()
    if not cid.isdigit():
        print("  [!] Invalid ID.")
        return

    conn = get_connection()
    row  = conn.execute(
        "SELECT name FROM consumers WHERE consumer_id = ?", (int(cid),)
    ).fetchone()

    if not row:
        print("  [!] Consumer not found.")
        conn.close()
        return

    confirm = input(f"  Delete '{row['name']}'? All related records will be removed. (yes/no): ").strip().lower()
    if confirm != "yes":
        print("  [!] Deletion cancelled.")
        conn.close()
        return

    try:
        conn.execute("DELETE FROM consumers WHERE consumer_id = ?", (int(cid),))
        conn.commit()
        print(f"\n  [✓] Consumer '{row['name']}' deleted.")
    except Exception as e:
        print(f"\n  [!] Error: {e}")
    finally:
        conn.close()


def search_consumer():
    """Search consumer by name, meter number, or ID."""
    term = input("\n  Search (name / meter number / ID): ").strip()
    conn = get_connection()

    if term.isdigit():
        rows = conn.execute(
            "SELECT * FROM consumers WHERE consumer_id = ?", (int(term),)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM consumers WHERE name LIKE ? OR meter_number LIKE ?",
            (f"%{term}%", f"%{term}%")
        ).fetchall()

    conn.close()

    if not rows:
        print("  [!] No matching consumers found.")
    else:
        for r in rows:
            _print_consumer(r)
