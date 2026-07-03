from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.invoice import Invoice
from app.models.client import Client
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard_bp', __name__)


@dashboard_bp.route('/', methods=['GET'])
@jwt_required()
def get_dashboard():
    user_id = get_jwt_identity()

    # Total clients
    total_clients = Client.query.filter_by(user_id=user_id).count()

    # Invoice counts
    total_invoices  = Invoice.query.filter_by(user_id=user_id).count()
    paid_invoices   = Invoice.query.filter_by(user_id=user_id, status='paid').count()
    pending_invoices = Invoice.query.filter_by(user_id=user_id, status='pending').count()
    overdue_invoices = Invoice.query.filter_by(user_id=user_id, status='overdue').count()
    cancelled_invoices = Invoice.query.filter_by(user_id=user_id, status='cancelled').count()

    # Total revenue (paid only)
    total_revenue = db.session.query(func.sum(Invoice.total)).filter_by(
        user_id=user_id, status='paid'
    ).scalar() or 0

    # Revenue by status (for graph)
    paid_revenue = db.session.query(func.sum(Invoice.total)).filter_by(
        user_id=user_id, status='paid'
    ).scalar() or 0

    pending_revenue = db.session.query(func.sum(Invoice.total)).filter_by(
        user_id=user_id, status='pending'
    ).scalar() or 0

    overdue_revenue = db.session.query(func.sum(Invoice.total)).filter_by(
        user_id=user_id, status='overdue'
    ).scalar() or 0

    # Latest 5 invoices with client name
    latest = db.session.query(
        Invoice, Client.name.label('client_name')
    ).join(Client, Invoice.client_id == Client.id).filter(
        Invoice.user_id == user_id
    ).order_by(Invoice.created_at.desc()).limit(5).all()

    latest_invoices = []
    for inv, client_name in latest:
        d = inv.to_dict()
        d['client_name'] = client_name
        latest_invoices.append(d)

    return jsonify({
        "total_clients":      total_clients,
        "total_invoices":     total_invoices,
        "paid_invoices":      paid_invoices,
        "pending_invoices":   pending_invoices,
        "overdue_invoices":   overdue_invoices,
        "cancelled_invoices": cancelled_invoices,
        "total_revenue":      float(total_revenue),
        "paid_revenue":       float(paid_revenue),
        "pending_revenue":    float(pending_revenue),
        "overdue_revenue":    float(overdue_revenue),
        "latest_invoices":    latest_invoices
    }), 200