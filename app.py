import os
import io
from datetime import date, timedelta
from flask import (Flask, render_template, request, redirect,
                   url_for, flash, send_file, abort, jsonify)
from models import (init_db, get_db, get_next_invoice_number,
                    create_invoice, get_all_invoices, get_invoice,
                    update_invoice, update_invoice_status,
                    delete_invoice, seed_sample_data)
from pdf_generator import generate_invoice_pdf

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

COMPANY = {
    'name': 'Your Company, Inc.',
    'address': '100 Business Park, Suite 200\nNew York, NY 10001',
    'email': 'invoices@yourcompany.com',
    'phone': '+1 (555) 000-1234',
    'website': 'www.yourcompany.com',
}


@app.context_processor
def inject_company():
    return {'company': COMPANY}


@app.template_filter('currency')
def currency_filter(value):
    return f"${float(value):,.2f}"


@app.template_filter('status_badge')
def status_badge_filter(status):
    badges = {
        'paid': 'badge-paid',
        'unpaid': 'badge-unpaid',
        'overdue': 'badge-overdue',
    }
    return badges.get(status, 'badge-unpaid')


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    invoices = get_all_invoices()
    today = date.today().isoformat()
    for inv in invoices:
        if inv['status'] == 'unpaid' and inv['due_date'] < today:
            inv['status'] = 'overdue'
    total_outstanding = sum(
        inv['total'] for inv in invoices if inv['status'] in ('unpaid', 'overdue')
    )
    total_paid = sum(inv['total'] for inv in invoices if inv['status'] == 'paid')
    return render_template('index.html', invoices=invoices,
                           total_outstanding=total_outstanding,
                           total_paid=total_paid,
                           invoice_count=len(invoices))


@app.route('/invoice/new', methods=['GET', 'POST'])
def new_invoice():
    if request.method == 'POST':
        items = _extract_items(request.form)
        if not items:
            flash('Please add at least one line item.', 'error')
            return render_template('form.html',
                                   title='New Invoice',
                                   invoice=request.form,
                                   items=request.form.getlist('description'),
                                   next_number=request.form.get('invoice_number'),
                                   today=date.today().isoformat(),
                                   due_default=(date.today() + timedelta(days=30)).isoformat())

        invoice_id = create_invoice(request.form, items)
        flash('Invoice created successfully!', 'success')
        return redirect(url_for('view_invoice', invoice_id=invoice_id))

    next_number = get_next_invoice_number()
    today = date.today().isoformat()
    due_default = (date.today() + timedelta(days=30)).isoformat()
    return render_template('form.html',
                           title='New Invoice',
                           invoice=None,
                           items=[],
                           next_number=next_number,
                           today=today,
                           due_default=due_default)


@app.route('/invoice/<int:invoice_id>')
def view_invoice(invoice_id):
    invoice = get_invoice(invoice_id)
    if invoice is None:
        abort(404)
    today = date.today().isoformat()
    if invoice['status'] == 'unpaid' and invoice['due_date'] < today:
        invoice['status'] = 'overdue'
    return render_template('view.html', invoice=invoice)


@app.route('/invoice/<int:invoice_id>/edit', methods=['GET', 'POST'])
def edit_invoice(invoice_id):
    invoice = get_invoice(invoice_id)
    if invoice is None:
        abort(404)

    if request.method == 'POST':
        items = _extract_items(request.form)
        if not items:
            flash('Please add at least one line item.', 'error')
            return render_template('form.html',
                                   title='Edit Invoice',
                                   invoice=invoice,
                                   items=invoice['items'],
                                   next_number=invoice['invoice_number'],
                                   today=invoice['issue_date'],
                                   due_default=invoice['due_date'])

        update_invoice(invoice_id, request.form, items)
        flash('Invoice updated successfully!', 'success')
        return redirect(url_for('view_invoice', invoice_id=invoice_id))

    return render_template('form.html',
                           title='Edit Invoice',
                           invoice=invoice,
                           items=invoice['items'],
                           next_number=invoice['invoice_number'],
                           today=invoice['issue_date'],
                           due_default=invoice['due_date'])


@app.route('/invoice/<int:invoice_id>/status', methods=['POST'])
def toggle_status(invoice_id):
    invoice = get_invoice(invoice_id)
    if invoice is None:
        abort(404)
    new_status = 'paid' if invoice['status'] != 'paid' else 'unpaid'
    update_invoice_status(invoice_id, new_status)
    flash(f'Invoice marked as {new_status}.', 'success')
    return redirect(url_for('view_invoice', invoice_id=invoice_id))


@app.route('/invoice/<int:invoice_id>/delete', methods=['POST'])
def delete_invoice_route(invoice_id):
    invoice = get_invoice(invoice_id)
    if invoice is None:
        abort(404)
    delete_invoice(invoice_id)
    flash('Invoice deleted.', 'info')
    return redirect(url_for('index'))


@app.route('/invoice/<int:invoice_id>/pdf')
def download_pdf(invoice_id):
    invoice = get_invoice(invoice_id)
    if invoice is None:
        abort(404)
    pdf_bytes = generate_invoice_pdf(invoice, COMPANY)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"invoice-{invoice['invoice_number']}.pdf"
    )


# ── API helpers ───────────────────────────────────────────────────────────────

@app.route('/api/next-invoice-number')
def api_next_number():
    return jsonify({'number': get_next_invoice_number()})


# ── Helpers ───────────────────────────────────────────────────────────────────

def _extract_items(form):
    descriptions = form.getlist('description')
    quantities = form.getlist('quantity')
    unit_prices = form.getlist('unit_price')

    items = []
    for desc, qty, price in zip(descriptions, quantities, unit_prices):
        desc = desc.strip()
        if not desc:
            continue
        try:
            items.append({
                'description': desc,
                'quantity': float(qty) if qty else 1,
                'unit_price': float(price) if price else 0,
            })
        except ValueError:
            continue
    return items


# ── Boot ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    seed_sample_data()
    app.run(debug=True, host='0.0.0.0', port=5000)
