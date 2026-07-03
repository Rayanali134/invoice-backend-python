from app import db
from datetime import datetime

class CompanySettings(db.Model):
    __tablename__ = 'company_settings'

    id = db.Column(db.BigInteger, primary_key=True)
    user_id = db.Column(db.BigInteger, db.ForeignKey('users.id'), nullable=False)
    company_name = db.Column(db.String(255))
    company_email = db.Column(db.String(255))
    company_phone = db.Column(db.String(50))
    company_logo = db.Column(db.String(255))
    address = db.Column(db.Text)
    tax_number = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)