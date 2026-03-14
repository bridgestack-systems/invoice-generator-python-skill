"""
PDF invoice generator using ReportLab.
"""
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                Paragraph, Spacer, HRFlowable)
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT

# Brand colours
DARK = colors.HexColor('#1a1a2e')
ACCENT = colors.HexColor('#4f46e5')
ACCENT_LIGHT = colors.HexColor('#e0e7ff')
GREY = colors.HexColor('#6b7280')
LIGHT_GREY = colors.HexColor('#f3f4f6')
WHITE = colors.white
SUCCESS = colors.HexColor('#16a34a')
WARNING = colors.HexColor('#d97706')


def generate_invoice_pdf(invoice: dict, company: dict) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()
    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    header_data = [
        [
            _para(company['name'], ParagraphStyle(
                'company', fontSize=20, textColor=DARK,
                fontName='Helvetica-Bold', leading=24)),
            _para('INVOICE', ParagraphStyle(
                'inv_label', fontSize=28, textColor=ACCENT,
                fontName='Helvetica-Bold', alignment=TA_RIGHT, leading=32)),
        ],
        [
            _para(
                company['address'].replace('\n', '<br/>') + '<br/>' +
                company['email'] + '<br/>' + company['phone'],
                ParagraphStyle('company_info', fontSize=9, textColor=GREY,
                               leading=14)),
            _para(
                f"<b>Invoice #:</b> {invoice['invoice_number']}<br/>"
                f"<b>Issued:</b> {invoice['issue_date']}<br/>"
                f"<b>Due:</b> {invoice['due_date']}",
                ParagraphStyle('inv_meta', fontSize=9, textColor=DARK,
                               alignment=TA_RIGHT, leading=14)),
        ],
    ]

    header_table = Table(header_data, colWidths=[95 * mm, 75 * mm])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 6 * mm))
    story.append(HRFlowable(width='100%', thickness=2, color=ACCENT))
    story.append(Spacer(1, 6 * mm))

    # ── Status badge ──────────────────────────────────────────────────────────
    status = invoice.get('status', 'unpaid').upper()
    status_color = SUCCESS if status == 'PAID' else (WARNING if status == 'OVERDUE' else GREY)
    story.append(
        _para(f'● {status}',
              ParagraphStyle('status', fontSize=10, textColor=status_color,
                             fontName='Helvetica-Bold'))
    )
    story.append(Spacer(1, 5 * mm))

    # ── Bill To ───────────────────────────────────────────────────────────────
    bill_to_style = ParagraphStyle('bill_label', fontSize=8, textColor=GREY,
                                   fontName='Helvetica-Bold',
                                   spaceBefore=0, spaceAfter=2)
    bill_name_style = ParagraphStyle('bill_name', fontSize=12, textColor=DARK,
                                     fontName='Helvetica-Bold', leading=16)
    bill_info_style = ParagraphStyle('bill_info', fontSize=9, textColor=DARK,
                                     leading=14)

    story.append(_para('BILL TO', bill_to_style))
    story.append(_para(invoice['client_name'], bill_name_style))

    if invoice.get('client_address'):
        addr = invoice['client_address'].replace('\n', '<br/>')
        story.append(_para(addr, bill_info_style))

    story.append(_para(invoice['client_email'], bill_info_style))
    story.append(Spacer(1, 8 * mm))

    # ── Items table ───────────────────────────────────────────────────────────
    header_style = ParagraphStyle('th', fontSize=9, textColor=WHITE,
                                  fontName='Helvetica-Bold', alignment=TA_LEFT)
    cell_style = ParagraphStyle('td', fontSize=9, textColor=DARK, leading=12)
    cell_right = ParagraphStyle('td_r', fontSize=9, textColor=DARK,
                                leading=12, alignment=TA_RIGHT)

    table_data = [[
        _para('DESCRIPTION', header_style),
        _para('QTY', ParagraphStyle('th_r', fontSize=9, textColor=WHITE,
                                    fontName='Helvetica-Bold', alignment=TA_RIGHT)),
        _para('UNIT PRICE', ParagraphStyle('th_r2', fontSize=9, textColor=WHITE,
                                           fontName='Helvetica-Bold', alignment=TA_RIGHT)),
        _para('AMOUNT', ParagraphStyle('th_r3', fontSize=9, textColor=WHITE,
                                       fontName='Helvetica-Bold', alignment=TA_RIGHT)),
    ]]

    for item in invoice.get('items', []):
        table_data.append([
            _para(item['description'], cell_style),
            _para(_fmt_num(item['quantity']), cell_right),
            _para(_fmt_currency(item['unit_price']), cell_right),
            _para(_fmt_currency(item['total']), cell_right),
        ])

    col_widths = [88 * mm, 18 * mm, 28 * mm, 28 * mm]
    items_table = Table(table_data, colWidths=col_widths, repeatRows=1)

    row_count = len(table_data)
    stripe_cmds = []
    for i in range(2, row_count, 2):
        stripe_cmds.append(('BACKGROUND', (0, i), (-1, i), LIGHT_GREY))

    items_table.setStyle(TableStyle([
        # Header row
        ('BACKGROUND', (0, 0), (-1, 0), ACCENT),
        ('ROWBACKGROUND', (0, 0), (-1, 0), ACCENT),
        ('TOPPADDING', (0, 0), (-1, 0), 8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        # Data rows
        ('TOPPADDING', (0, 1), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 7),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
        ('LINEBELOW', (0, 0), (-1, 0), 0, colors.transparent),
        *stripe_cmds,
    ]))

    story.append(items_table)
    story.append(Spacer(1, 6 * mm))

    # ── Totals ────────────────────────────────────────────────────────────────
    totals_data = [
        ['Subtotal', _fmt_currency(invoice['subtotal'])],
        [f"Tax ({invoice['tax_rate']}%)", _fmt_currency(invoice['tax_amount'])],
        ['TOTAL DUE', _fmt_currency(invoice['total'])],
    ]

    label_style = ParagraphStyle('tot_label', fontSize=9, textColor=GREY,
                                 alignment=TA_RIGHT)
    value_style = ParagraphStyle('tot_val', fontSize=9, textColor=DARK,
                                 alignment=TA_RIGHT)
    total_label_style = ParagraphStyle('tot_total_label', fontSize=11,
                                       fontName='Helvetica-Bold',
                                       textColor=WHITE, alignment=TA_RIGHT)
    total_val_style = ParagraphStyle('tot_total_val', fontSize=11,
                                     fontName='Helvetica-Bold',
                                     textColor=WHITE, alignment=TA_RIGHT)

    totals_rows = [
        [_para('Subtotal', label_style), _para(_fmt_currency(invoice['subtotal']), value_style)],
        [_para(f"Tax ({invoice['tax_rate']}%)", label_style),
         _para(_fmt_currency(invoice['tax_amount']), value_style)],
        [_para('TOTAL DUE', total_label_style), _para(_fmt_currency(invoice['total']), total_val_style)],
    ]

    totals_table = Table(totals_rows, colWidths=[45 * mm, 35 * mm])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('LINEABOVE', (0, 2), (-1, 2), 1, ACCENT),
        ('BACKGROUND', (0, 2), (-1, 2), ACCENT),
        ('ROWBACKGROUND', (0, 2), (-1, 2), ACCENT),
        ('TOPPADDING', (0, 2), (-1, 2), 7),
        ('BOTTOMPADDING', (0, 2), (-1, 2), 7),
    ]))

    # Right-align the totals block
    totals_wrapper = Table([[None, totals_table]], colWidths=[82 * mm, 80 * mm])
    totals_wrapper.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(totals_wrapper)

    # ── Notes ─────────────────────────────────────────────────────────────────
    if invoice.get('notes'):
        story.append(Spacer(1, 8 * mm))
        story.append(_para('NOTES', ParagraphStyle(
            'notes_label', fontSize=8, textColor=GREY,
            fontName='Helvetica-Bold', spaceAfter=3)))
        story.append(_para(invoice['notes'], ParagraphStyle(
            'notes_body', fontSize=9, textColor=DARK, leading=14)))

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 12 * mm))
    story.append(HRFlowable(width='100%', thickness=1, color=LIGHT_GREY))
    story.append(Spacer(1, 3 * mm))
    story.append(_para(
        f'Thank you for your business! · {company["website"]} · {company["email"]}',
        ParagraphStyle('footer', fontSize=8, textColor=GREY, alignment=TA_CENTER)
    ))

    doc.build(story)
    return buffer.getvalue()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _para(text, style):
    return Paragraph(str(text), style)


def _fmt_currency(value):
    return f"${float(value):,.2f}"


def _fmt_num(value):
    v = float(value)
    return str(int(v)) if v == int(v) else str(v)
