from flask_mail import Message
from app import mail


def send_invoice_email(recipient_email, invoice, pdf_path):
    subject = f"Invoice {invoice.invoice_number} from Your Company"

    body = f"""Hi,

Please find attached your invoice {invoice.invoice_number}.

Invoice Summary:
Issue Date: {invoice.issue_date}
Due Date: {invoice.due_date}
Total Amount: {invoice.total}
Status: {invoice.status}

Please make the payment before the due date.

Thank you for your business.
"""

    msg = Message(subject=subject, recipients=[recipient_email], body=body)

    with open(pdf_path, 'rb') as f:
        msg.attach(f"invoice_{invoice.invoice_number}.pdf", "application/pdf", f.read())

    mail.send(msg)