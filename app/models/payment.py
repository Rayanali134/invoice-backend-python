from app import db
from datetime import datetime

class Payment(db.Model):
    __tablename__ = 'payments'

    id = db.Column(db.BigInteger, primary_key=True)
    invoice_id = db.Column(db.BigInteger, db.ForeignKey('invoices.id'), nullable=False)
    payment_method = db.Column(db.String(100))
    transaction_id = db.Column(db.String(255))
    amount = db.Column(db.Numeric(10, 2))
    payment_date = db.Column(db.Date)
    status = db.Column(db.Enum('success', 'failed', 'pending', name='payment_status'), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)