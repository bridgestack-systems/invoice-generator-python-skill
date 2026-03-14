import sqlite3
import os
from datetime import date, timedelta

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'invoices.db')


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT UNIQUE NOT NULL,
            client_name TEXT NOT NULL,
            client_email TEXT NOT NULL,
            client_address TEXT,
            issue_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            subtotal REAL DEFAULT 0,
            tax_rate REAL DEFAULT 0,
            tax_amount REAL DEFAULT 0,
            total REAL DEFAULT 0,
            status TEXT DEFAULT 'unpaid',
            notes TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS invoice_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            quantity REAL NOT NULL DEFAULT 1,
            unit_price REAL NOT NULL DEFAULT 0,
            total REAL NOT NULL DEFAULT 0,
            FOREIGN KEY (invoice_id) REFERENCES invoices (id) ON DELETE CASCADE
        )
    ''')

    conn.commit()
    conn.close()


def get_next_invoice_number():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT invoice_number FROM invoices ORDER BY id DESC LIMIT 1")
    row = c.fetchone()
    conn.close()

    if row is None:
        return "INV-0001"

    last = row["invoice_number"]
    try:
        num = int(last.split("-")[1]) + 1
        return f"INV-{num:04d}"
    except (IndexError, ValueError):
        return "INV-0001"


def create_invoice(data, items):
    conn = get_db()
    c = conn.cursor()

    subtotal = sum(float(item['quantity']) * float(item['unit_price']) for item in items)
    tax_rate = float(data.get('tax_rate', 0))
    tax_amount = subtotal * (tax_rate / 100)
    total = subtotal + tax_amount

    c.execute('''
        INSERT INTO invoices
        (invoice_number, client_name, client_email, client_address,
         issue_date, due_date, subtotal, tax_rate, tax_amount, total, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        data['invoice_number'],
        data['client_name'],
        data['client_email'],
        data.get('client_address', ''),
        data['issue_date'],
        data['due_date'],
        subtotal,
        tax_rate,
        tax_amount,
        total,
        'unpaid',
        data.get('notes', '')
    ))

    invoice_id = c.lastrowid

    for item in items:
        qty = float(item['quantity'])
        price = float(item['unit_price'])
        c.execute('''
            INSERT INTO invoice_items (invoice_id, description, quantity, unit_price, total)
            VALUES (?, ?, ?, ?, ?)
        ''', (invoice_id, item['description'], qty, price, qty * price))

    conn.commit()
    conn.close()
    return invoice_id


def get_all_invoices():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM invoices ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_invoice(invoice_id):
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,))
    row = c.fetchone()
    if row is None:
        conn.close()
        return None
    invoice = dict(row)

    c.execute("SELECT * FROM invoice_items WHERE invoice_id = ? ORDER BY id", (invoice_id,))
    invoice['items'] = [dict(r) for r in c.fetchall()]
    conn.close()
    return invoice


def update_invoice(invoice_id, data, items):
    conn = get_db()
    c = conn.cursor()

    subtotal = sum(float(item['quantity']) * float(item['unit_price']) for item in items)
    tax_rate = float(data.get('tax_rate', 0))
    tax_amount = subtotal * (tax_rate / 100)
    total = subtotal + tax_amount

    c.execute('''
        UPDATE invoices SET
            client_name = ?, client_email = ?, client_address = ?,
            issue_date = ?, due_date = ?, tax_rate = ?,
            subtotal = ?, tax_amount = ?, total = ?, notes = ?
        WHERE id = ?
    ''', (
        data['client_name'],
        data['client_email'],
        data.get('client_address', ''),
        data['issue_date'],
        data['due_date'],
        tax_rate,
        subtotal,
        tax_amount,
        total,
        data.get('notes', ''),
        invoice_id
    ))

    c.execute("DELETE FROM invoice_items WHERE invoice_id = ?", (invoice_id,))

    for item in items:
        qty = float(item['quantity'])
        price = float(item['unit_price'])
        c.execute('''
            INSERT INTO invoice_items (invoice_id, description, quantity, unit_price, total)
            VALUES (?, ?, ?, ?, ?)
        ''', (invoice_id, item['description'], qty, price, qty * price))

    conn.commit()
    conn.close()


def update_invoice_status(invoice_id, status):
    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE invoices SET status = ? WHERE id = ?", (status, invoice_id))
    conn.commit()
    conn.close()


def delete_invoice(invoice_id):
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM invoices WHERE id = ?", (invoice_id,))
    conn.commit()
    conn.close()


def seed_sample_data():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) as cnt FROM invoices")
    if c.fetchone()['cnt'] > 0:
        conn.close()
        return
    conn.close()

    today = date.today()

    invoices_data = [
        {
            'invoice_number': 'INV-0001',
            'client_name': 'Acme Corporation',
            'client_email': 'billing@acme.com',
            'client_address': '123 Main Street\nNew York, NY 10001',
            'issue_date': str(today - timedelta(days=30)),
            'due_date': str(today - timedelta(days=0)),
            'tax_rate': 10,
            'notes': 'Thank you for your business!',
            'status': 'paid',
        },
        {
            'invoice_number': 'INV-0002',
            'client_name': 'Global Tech Ltd.',
            'client_email': 'accounts@globaltech.io',
            'client_address': '456 Innovation Drive\nSan Francisco, CA 94102',
            'issue_date': str(today - timedelta(days=15)),
            'due_date': str(today + timedelta(days=15)),
            'tax_rate': 8.5,
            'notes': 'Net 30 payment terms.',
            'status': 'unpaid',
        },
        {
            'invoice_number': 'INV-0003',
            'client_name': 'Sunrise Startup',
            'client_email': 'hello@sunrise.co',
            'client_address': '789 Elm Avenue\nAustin, TX 73301',
            'issue_date': str(today - timedelta(days=5)),
            'due_date': str(today + timedelta(days=25)),
            'tax_rate': 0,
            'notes': '',
            'status': 'unpaid',
        },
    ]

    items_data = [
        [
            {'description': 'Website Design & Development', 'quantity': 1, 'unit_price': 3500},
            {'description': 'SEO Optimization Package', 'quantity': 1, 'unit_price': 800},
            {'description': 'Monthly Maintenance (3 months)', 'quantity': 3, 'unit_price': 250},
        ],
        [
            {'description': 'Mobile App Development', 'quantity': 1, 'unit_price': 8000},
            {'description': 'UI/UX Design', 'quantity': 40, 'unit_price': 95},
            {'description': 'Quality Assurance Testing', 'quantity': 20, 'unit_price': 75},
        ],
        [
            {'description': 'Brand Identity Package', 'quantity': 1, 'unit_price': 1500},
            {'description': 'Social Media Templates (10 designs)', 'quantity': 10, 'unit_price': 50},
        ],
    ]

    for inv, items in zip(invoices_data, items_data):
        subtotal = sum(i['quantity'] * i['unit_price'] for i in items)
        tax_rate = inv['tax_rate']
        tax_amount = subtotal * (tax_rate / 100)
        total = subtotal + tax_amount

        conn = get_db()
        c = conn.cursor()
        c.execute('''
            INSERT INTO invoices
            (invoice_number, client_name, client_email, client_address,
             issue_date, due_date, subtotal, tax_rate, tax_amount, total, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            inv['invoice_number'], inv['client_name'], inv['client_email'],
            inv['client_address'], inv['issue_date'], inv['due_date'],
            subtotal, tax_rate, tax_amount, total, inv['status'], inv['notes']
        ))
        invoice_id = c.lastrowid

        for item in items:
            c.execute('''
                INSERT INTO invoice_items (invoice_id, description, quantity, unit_price, total)
                VALUES (?, ?, ?, ?, ?)
            ''', (invoice_id, item['description'], item['quantity'],
                  item['unit_price'], item['quantity'] * item['unit_price']))

        conn.commit()
        conn.close()
