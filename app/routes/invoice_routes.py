# Flask se Blueprint, request, jsonify aur send_file import kar rahe hain
# send_file = PDF file download karne ke liye use hoga
from flask import Blueprint, request, jsonify, send_file

# Database import kar rahe hain
from app import db

# Saare zaroori models import kar rahe hain
from app.models.invoice import Invoice                      # Invoices table
from app.models.invoice_item import InvoiceItem            # Invoice items table
from app.models.client import Client                       # Clients table
from app.models.company_settings import CompanySettings    # Company info table
from app.models.email_log import EmailLog                  # Email history table

# PDF banane ki utility import kar rahe hain
from app.utils.pdf_generator import generate_invoice_pdf

# Email bhejne ki utility import kar rahe hain
from app.utils.email_sender import send_invoice_email

# JWT token check karne ke liye tools import kar rahe hain
from flask_jwt_extended import jwt_required, get_jwt_identity

# Date aur time ke sath kaam karne ke liye datetime import kar rahe hain
from datetime import datetime

# 'invoice_bp' naam ka Blueprint bana rahe hain invoice routes ke liye
invoice_bp = Blueprint('invoice_bp', __name__)


# ============================================================
# GET /api/invoices/ - Saari invoices lene ka route
# ============================================================
@invoice_bp.route('/', methods=['GET'])
@jwt_required()
def get_invoices():
    user_id = get_jwt_identity()
    status_filter = request.args.get('status')

    query = db.session.query(
        Invoice, Client.name.label('client_name')
    ).join(Client, Invoice.client_id == Client.id).filter(
        Invoice.user_id == user_id
    )

    if status_filter:
        query = query.filter(Invoice.status == status_filter)

    results = query.order_by(Invoice.created_at.desc()).all()

    invoices = []
    for inv, client_name in results:
        d = inv.to_dict()
        d['client_name'] = client_name
        invoices.append(d)

    return jsonify(invoices), 200


# ============================================================
# GET /api/invoices/1 - Ek specific invoice lene ka route
# ============================================================
@invoice_bp.route('/<int:invoice_id>', methods=['GET'])
@jwt_required()
def get_invoice(invoice_id):
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Us user ki woh specific invoice dhundho jiska id match kare
    invoice = Invoice.query.filter_by(id=invoice_id, user_id=user_id).first()

    # Invoice nahi mili to 404 error bhejo
    if not invoice:
        return jsonify({"message": "Invoice not found"}), 404

    # Invoice mili to uski details JSON mein bhejo
    return jsonify(invoice.to_dict()), 200


# ============================================================
# POST /api/invoices/ - Nayi invoice banane ka route
# ============================================================
@invoice_bp.route('/', methods=['POST'])
@jwt_required()
def create_invoice():
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Request body se poora JSON data le rahe hain
    data = request.get_json()

    # JSON se client_id aur items alag alag le rahe hain
    client_id = data.get('client_id')
    # Agar items nahi diye to khali list use karo
    items_data = data.get('items', [])

    # Validation - client_id aur kam se kam ek item zaroori hai
    if not client_id or not items_data:
        return jsonify({"message": "Client and at least one item are required"}), 400

    # Check karo ke yeh client is user ka hi hai
    client = Client.query.filter_by(id=client_id, user_id=user_id).first()
    if not client:
        return jsonify({"message": "Client not found"}), 404

    # ---- Backend par calculation (security ke liye) ----
    # Subtotal zero se shuru karo
    subtotal = 0
    # Har item ke liye: quantity × unit_price = item total
    for item in items_data:
        item_total = float(item['quantity']) * float(item['unit_price'])
        # Har item ka total subtotal mein add karo
        subtotal += item_total

  
    # Tax aur discount le rahe hain, agar nahi diya to 0
    tax = float(data.get('tax', 0))
    discount = float(data.get('discount', 0))

    # Grand Total = Subtotal + Tax - Discount
    total = subtotal + tax - discount

    # Naya Invoice object bana rahe hain database mein save karne ke liye
    new_invoice = Invoice(
        user_id=user_id,        # Kis user ka invoice hai
        client_id=client_id,    # Kis client ka invoice hai

        # Invoice number - agar diya gaya to wahi, warna automatic timestamp se banao
        invoice_number=data.get('invoice_number') or f"INV-{int(datetime.utcnow().timestamp())}",

        # Issue date string ko actual date object mein convert kar rahe hain
        issue_date=datetime.strptime(data.get('issue_date'), '%Y-%m-%d').date(),

        # Due date string ko actual date object mein convert kar rahe hain
        due_date=datetime.strptime(data.get('due_date'), '%Y-%m-%d').date(),


        subtotal=subtotal,                      # Calculated subtotal
        tax=tax,                                # Tax amount
        discount=discount,                      # Discount amount
        total=total,                            # Grand total
        status=data.get('status', 'pending'),   # Status - default pending
        notes=data.get('notes', '')             # Extra notes
    )

    # Invoice ko database session mein add karo (abhi save nahi hua)
    db.session.add(new_invoice)

    # flush() se invoice ka id generate ho jata hai commit se pehle
    # Yeh id neeche items ke liye chahiye hogi
    db.session.flush()

    # Ab har item ko database mein save karo
    for item in items_data:
        # Dobara har item ka total calculate karo
        item_total = float(item['quantity']) * float(item['unit_price'])

        # Naya InvoiceItem object bana rahe hain
        new_item = InvoiceItem(
            invoice_id=new_invoice.id,              # Kis invoice ka item hai
            item_name=item.get('item_name'),        # Item ka naam
            description=item.get('description', ''), # Item ki description
            quantity=item.get('quantity'),          # Kitne items
            unit_price=item.get('unit_price'),      # Ek item ka daam
            total=item_total                        # Total (qty × price)
        )
        # Item ko session mein add karo
        db.session.add(new_item)

    # Ab invoice aur saare items ek sath database mein permanently save karo
    db.session.commit()

    # Nayi invoice ki details JSON mein bhejo, 201 = Successfully Created
    return jsonify(new_invoice.to_dict()), 201


# ============================================================
# PUT /api/invoices/1 - Existing invoice update karne ka route
# ============================================================
@invoice_bp.route('/<int:invoice_id>', methods=['PUT'])
@jwt_required()
def update_invoice(invoice_id):
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Pehle check karo ke yeh invoice exist karti hai aur is user ki hai
    invoice = Invoice.query.filter_by(id=invoice_id, user_id=user_id).first()

    # Invoice nahi mili to 404 error
    if not invoice:
        return jsonify({"message": "Invoice not found"}), 404

    # Request body se naya data le rahe hain
    data = request.get_json()

    # Agar request mein 'items' key hai to items update karo
    if 'items' in data:
        # Pehle purane saare items delete karo is invoice ke
        InvoiceItem.query.filter_by(invoice_id=invoice.id).delete()

        # Naye items ke liye subtotal zero se shuru karo
        subtotal = 0

        # Naye items ko ek ek kar ke database mein add karo
        for item in data['items']:
            # Har item ka total calculate karo
            item_total = float(item['quantity']) * float(item['unit_price'])
            # Subtotal mein add karo
            subtotal += item_total

            # Naya item object bana rahe hain
            new_item = InvoiceItem(
                invoice_id=invoice.id,
                item_name=item.get('item_name'),
                description=item.get('description', ''),
                quantity=item.get('quantity'),
                unit_price=item.get('unit_price'),
                total=item_total
            )
            # Item ko session mein add karo
            db.session.add(new_item)

        # Invoice ka subtotal update karo naye items ke hisaab se
        invoice.subtotal = subtotal

    # Tax update karo - agar naya nahi diya to purana rakho
    invoice.tax = float(data.get('tax', invoice.tax))

    # Discount update karo - agar naya nahi diya to purana rakho
    invoice.discount = float(data.get('discount', invoice.discount))

    # Grand Total dobara calculate karo updated values se
    invoice.total = float(invoice.subtotal) + float(invoice.tax) - float(invoice.discount)

    # Status update karo - agar naya nahi diya to purana rakho
    invoice.status = data.get('status', invoice.status)

    # Notes update karo - agar naya nahi diya to purana rakho
    invoice.notes = data.get('notes', invoice.notes)

    # Agar nai issue_date di gayi hai to update karo
    if data.get('issue_date'):
        invoice.issue_date = datetime.strptime(data.get('issue_date'), '%Y-%m-%d').date()

    # Agar nai due_date di gayi hai to update karo
    if data.get('due_date'):
        invoice.due_date = datetime.strptime(data.get('due_date'), '%Y-%m-%d').date()

    # Updated data database mein save karo
    db.session.commit()

    # Updated invoice ki details JSON mein bhejo
    return jsonify(invoice.to_dict()), 200


# ============================================================
# DELETE /api/invoices/1 - Invoice delete karne ka route
# ============================================================
@invoice_bp.route('/<int:invoice_id>', methods=['DELETE'])
@jwt_required()
def delete_invoice(invoice_id):
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Pehle check karo ke yeh invoice exist karti hai aur is user ki hai
    invoice = Invoice.query.filter_by(id=invoice_id, user_id=user_id).first()

    # Invoice nahi mili to 404 error
    if not invoice:
        return jsonify({"message": "Invoice not found"}), 404

    # Invoice ko database session se remove karo
    # Invoice ke saath uske items bhi delete honge (cascade delete)
    db.session.delete(invoice)

    # Delete ko database mein permanently apply karo
    db.session.commit()

    # Success message bhejo
    return jsonify({"message": "Invoice deleted successfully"}), 200


# ============================================================
# PATCH /api/invoices/1/status - Sirf status update karne ka route
# ============================================================
@invoice_bp.route('/<int:invoice_id>/status', methods=['PATCH'])
@jwt_required()
def update_invoice_status(invoice_id):
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Invoice dhundho
    invoice = Invoice.query.filter_by(id=invoice_id, user_id=user_id).first()

    # Invoice nahi mili to 404 error
    if not invoice:
        return jsonify({"message": "Invoice not found"}), 404

    # Request body se naya status le rahe hain
    data = request.get_json()
    new_status = data.get('status')

    # Check karo ke status valid hai - sirf ye 4 values allowed hain
    if new_status not in ['paid', 'pending', 'overdue', 'cancelled']:
        return jsonify({"message": "Invalid status"}), 400

    # Invoice ka status update karo
    invoice.status = new_status

    # Database mein save karo
    db.session.commit()

    # Updated invoice ki details JSON mein bhejo
    return jsonify(invoice.to_dict()), 200


# ============================================================
# GET /api/invoices/1/pdf - Invoice PDF download karne ka route
# ============================================================
@invoice_bp.route('/<int:invoice_id>/pdf', methods=['GET'])
@jwt_required()
def download_invoice_pdf(invoice_id):
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Invoice dhundho
    invoice = Invoice.query.filter_by(id=invoice_id, user_id=user_id).first()

    # Invoice nahi mili to 404 error
    if not invoice:
        return jsonify({"message": "Invoice not found"}), 404

    # Invoice ke client ki details nikaal rahe hain (PDF mein dikhane ke liye)
    client = Client.query.get(invoice.client_id)

    # Company settings nikaal rahe hain (PDF mein company info ke liye)
    company = CompanySettings.query.filter_by(user_id=user_id).first()

    # PDF generate karo aur file ka path le rahe hain
    # generate_invoice_pdf() ReportLab se PDF banata hai aur path return karta hai
    pdf_path = generate_invoice_pdf(invoice, client, company)

    # PDF file response mein bhejo
    # as_attachment=True = browser download karega, browser mein open nahi hoga
    # download_name = jis naam se file download hogi
    return send_file(pdf_path, as_attachment=True, download_name=f"invoice_{invoice.invoice_number}.pdf")


# ============================================================
# POST /api/invoices/1/send-email - Invoice email karne ka route
# ============================================================
@invoice_bp.route('/<int:invoice_id>/send-email', methods=['POST'])
@jwt_required()
def email_invoice(invoice_id):
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Invoice dhundho
    invoice = Invoice.query.filter_by(id=invoice_id, user_id=user_id).first()

    # Invoice nahi mili to 404 error
    if not invoice:
        return jsonify({"message": "Invoice not found"}), 404

    # Client ki details nikaal rahe hain (email address ke liye)
    client = Client.query.get(invoice.client_id)

    # Company settings nikaal rahe hain (PDF mein use hogi)
    company = CompanySettings.query.filter_by(user_id=user_id).first()

    # Agar client ke paas email nahi hai to error bhejo
    if not client.email:
        return jsonify({"message": "Client does not have an email address"}), 400

    # Pehle PDF generate karo jo email ke sath attach hogi
    pdf_path = generate_invoice_pdf(invoice, client, company)

    # Email bhejne ki koshish karo - try/except se error handle kar rahe hain
    try:
        # Email bhejo - PDF attachment ke sath
        send_invoice_email(client.email, invoice, pdf_path)
        # Email gaya to status 'sent' set karo
        log_status = 'sent'

    except Exception as e:
        # Koi error aaya to status 'failed' set karo
        log_status = 'failed'

        # Failed email ka record database mein save karo
        db.session.add(EmailLog(
            invoice_id=invoice.id,          # Kis invoice ka email tha
            email=client.email,             # Kisko bheja
            subject=f"Invoice {invoice.invoice_number}",  # Email ka subject
            status=log_status               # Status: failed
        ))
        db.session.commit()

        # Error message bhejo frontend ko
        return jsonify({"message": f"Failed to send email: {str(e)}"}), 500

    # Successful email ka record database mein save karo (audit trail ke liye)
    db.session.add(EmailLog(
        invoice_id=invoice.id,              # Kis invoice ka email tha
        email=client.email,                 # Kisko bheja
        subject=f"Invoice {invoice.invoice_number}",  # Email ka subject
        status=log_status                   # Status: sent
    ))
    # Email log database mein save karo
    db.session.commit()

    # Success message bhejo frontend ko
    return jsonify({"message": "Invoice emailed successfully"}), 200