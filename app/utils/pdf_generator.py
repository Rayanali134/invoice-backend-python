import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def generate_invoice_pdf(invoice, client, company_settings=None):

    # Root folder mein generated_pdfs banao (app ke bahar)
    # os.getcwd() = jahan se flask run kiya (root folder)
    pdf_folder = os.path.join(os.getcwd(), 'generated_pdfs')
    os.makedirs(pdf_folder, exist_ok=True)

    pdf_path = os.path.join(pdf_folder, f'invoice_{invoice.invoice_number}.pdf')

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        leftMargin=20 * mm,
        rightMargin=20 * mm
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=22,
        spaceAfter=10
    )
    normal = styles['Normal']
    bold = ParagraphStyle(
        'BoldStyle',
        parent=normal,
        fontName='Helvetica-Bold'
    )

    elements = []

    company_name = company_settings.company_name if company_settings else "Your Company"
    company_address = company_settings.address if company_settings else ""
    company_email = company_settings.company_email if company_settings else ""

    elements.append(Paragraph(company_name, title_style))
    if company_address:
        elements.append(Paragraph(company_address, normal))
    if company_email:
        elements.append(Paragraph(company_email, normal))
    elements.append(Spacer(1, 15))

    elements.append(Paragraph("INVOICE", title_style))

    info_data = [
        ["Bill To:", "Invoice Details:"],
        [client.name, f"Invoice #: {invoice.invoice_number}"],
        [client.company_name or "", f"Issue Date: {invoice.issue_date}"],
        [client.address or "", f"Due Date: {invoice.due_date}"],
        [client.email or "", f"Status: {invoice.status.upper()}"],
    ]
    info_table = Table(info_data, colWidths=[90 * mm, 80 * mm])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 20))

    item_data = [["Item", "Description", "Qty", "Unit Price", "Total"]]
    for item in invoice.items:
        item_data.append([
            item.item_name,
            item.description or "",
            str(item.quantity),
            f"{float(item.unit_price):.2f}",
            f"{float(item.total):.2f}"
        ])

    items_table = Table(
        item_data,
        colWidths=[35 * mm, 55 * mm, 15 * mm, 30 * mm, 30 * mm]
    )
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f4f4f4')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 15))

    totals_data = [
        ["Subtotal:", f"{float(invoice.subtotal):.2f}"],
        ["Tax:", f"{float(invoice.tax):.2f}"],
        ["Discount:", f"{float(invoice.discount):.2f}"],
        ["Grand Total:", f"{float(invoice.total):.2f}"],
    ]
    totals_table = Table(
        totals_data,
        colWidths=[40 * mm, 30 * mm],
        hAlign='RIGHT'
    )
    totals_table.setStyle(TableStyle([
        ('FONTNAME', (0, 3), (-1, 3), 'Helvetica-Bold'),
        ('LINEABOVE', (0, 3), (-1, 3), 1, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(totals_table)

    if invoice.notes:
        elements.append(Spacer(1, 20))
        elements.append(Paragraph("Notes:", bold))
        elements.append(Paragraph(invoice.notes, normal))

    elements.append(Spacer(1, 30))
    elements.append(Paragraph("Thank you for your business!", normal))

    doc.build(elements)

    return pdf_path