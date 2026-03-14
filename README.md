# InvoiceFlow — Professional Invoice Generator

A polished, self-contained invoice management web app built with **Python Flask**, **SQLite**, and **ReportLab**.

## Screenshot Description

**Dashboard** — left sidebar with brand/navigation, three summary cards (Total Invoices, Total Paid, Outstanding), followed by a full-width table listing all invoices with status badges (PAID ✅ / UNPAID / OVERDUE 🔴), action buttons for view/edit/download PDF.

**New / Edit Invoice form** — two-column layout: left panel for invoice details (number, dates, tax rate) and client info; right panel for a dynamic line-items table where rows can be added/removed with live subtotal/tax/total preview updating as you type.

**Invoice view** — a clean invoice document preview styled to match the PDF output: company logo placeholder, bold "INVOICE" heading, bill-to section, itemized table with alternating row shading, and a colored totals block at the bottom right.

## Features

- Auto-incremented sequential invoice numbers (`INV-0001`, `INV-0002`, …)
- Dynamic line items — add/remove rows, live JS totals calculation
- Configurable tax rate per invoice
- Mark invoices paid / unpaid (overdue detected automatically)
- Professional PDF generation via ReportLab (colored header, itemized table, totals)
- SQLite — zero config, single-file database
- Responsive UI with sidebar navigation

## Setup

```bash
# 1. Clone / enter the project directory
cd invoice-generator-python-skill

# 2. (Recommended) create a virtual environment
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app  (database + sample data are created on first run)
python app.py
```

Open **http://localhost:5000** in your browser.

Sample data (3 invoices — Acme Corp, Global Tech, Sunrise Startup) is seeded automatically on first run.

## Project Structure

```
invoice-generator-python-skill/
├── app.py              # Flask routes & application entry point
├── models.py           # SQLite helpers (CRUD, schema init, seeding)
├── pdf_generator.py    # ReportLab PDF builder
├── requirements.txt
├── .gitignore
├── invoices.db         # Created at runtime (git-ignored)
├── templates/
│   ├── base.html       # Sidebar layout shell
│   ├── index.html      # Dashboard / invoice list
│   ├── view.html       # Invoice detail / preview
│   └── form.html       # Create & edit form
└── static/
    ├── css/style.css   # All styles (CSS custom properties, responsive)
    └── js/invoice.js   # Dynamic line items & live totals
```

## Routes

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/` | Dashboard — invoice list + stats |
| GET | `/invoice/new` | New invoice form |
| POST | `/invoice/new` | Save new invoice |
| GET | `/invoice/<id>` | View invoice |
| GET | `/invoice/<id>/edit` | Edit form |
| POST | `/invoice/<id>/edit` | Save changes |
| POST | `/invoice/<id>/status` | Toggle paid/unpaid |
| POST | `/invoice/<id>/delete` | Delete invoice |
| GET | `/invoice/<id>/pdf` | Download PDF |
| GET | `/api/next-invoice-number` | JSON — next invoice number |

## Customising Company Details

Edit the `COMPANY` dict near the top of `app.py`:

```python
COMPANY = {
    'name': 'Your Company, Inc.',
    'address': '100 Business Park, Suite 200\nNew York, NY 10001',
    'email': 'invoices@yourcompany.com',
    'phone': '+1 (555) 000-1234',
    'website': 'www.yourcompany.com',
}
```

## Dependencies

| Package | Purpose |
|---------|---------|
| Flask 3.x | Web framework |
| ReportLab 4.x | PDF generation |
| Pillow | ReportLab image support |
