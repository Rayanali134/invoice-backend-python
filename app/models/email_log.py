from app import db
from datetime import datetime

class EmailLog(db.Model):
    __tablename__ = 'email_logs'

    id = db.Column(db.BigInteger, primary_key=True)
    invoice_id = db.Column(db.BigInteger, db.ForeignKey('invoices.id'), nullable=False)
    email = db.Column(db.String(255))
    subject = db.Column(db.String(255))
    status = db.Column(db.Enum('sent', 'failed', name='email_status'), default='sent')
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)