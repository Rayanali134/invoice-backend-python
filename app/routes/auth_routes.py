from flask import Blueprint, request, jsonify
from app import db, bcrypt, mail
from app.models.user import User
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity
)
from flask_mail import Message
from datetime import timedelta
import secrets

auth_bp = Blueprint('auth_bp', __name__)


# ============================================================
# POST /api/auth/register
# ============================================================
@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')

    if not name or not email or not password:
        return jsonify({"message": "All fields are required"}), 400

    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return jsonify({"message": "Email already registered"}), 409

    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
    new_user = User(name=name, email=email, password=hashed_password)
    db.session.add(new_user)
    db.session.commit()

    return jsonify({"message": "User registered successfully"}), 201


# ============================================================
# POST /api/auth/login
# ============================================================
@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    user = User.query.filter_by(email=email).first()
    if not user or not bcrypt.check_password_hash(user.password, password):
        return jsonify({"message": "Invalid email or password"}), 401

    access_token = create_access_token(identity=str(user.id))
    return jsonify({
        "message": "Login successful",
        "access_token": access_token,
        "user": user.to_dict()
    }), 200


# ============================================================
# POST /api/auth/logout
# ============================================================
@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    return jsonify({"message": "Logout successful"}), 200


# ============================================================
# GET /api/auth/me
# ============================================================
@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        return jsonify({"message": "User not found"}), 404
    return jsonify(user.to_dict()), 200


# ============================================================
# POST /api/auth/forgot-password
# ============================================================
@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json()
    email = data.get('email')

    if not email:
        return jsonify({"message": "Email is required"}), 400

    user = User.query.filter_by(email=email).first()

    if not user:
        return jsonify({
            "message": "If this email exists, a reset link has been sent"
        }), 200

    reset_token = create_access_token(
        identity=str(user.id),
        expires_delta=timedelta(minutes=30)
    )

    reset_link = f"http://localhost:5173/reset-password/{reset_token}"

    try:
        msg = Message(
            subject="Password Reset Request - Invoice Pro",
            recipients=[email],
            html=f"""
            <div style="font-family: Arial, sans-serif; max-width: 500px; 
                        margin: auto; padding: 30px; 
                        border: 1px solid #e2e8f0; border-radius: 10px;">
                <h2 style="color: #7c3aed;">Invoice Pro</h2>
                <h3>Password Reset Request</h3>
                <p>Hi <strong>{user.name}</strong>,</p>
                <p>Click the button below to reset your password:</p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{reset_link}"
                       style="background: #7c3aed; color: white; 
                              padding: 12px 30px; border-radius: 7px; 
                              text-decoration: none; font-weight: bold;">
                        Reset Password
                    </a>
                </div>
                <p style="color: #64748b; font-size: 13px;">
                    This link expires in <strong>30 minutes</strong>.
                </p>
                <p style="color: #64748b; font-size: 13px;">
                    If you did not request this, ignore this email.
                </p>
            </div>
            """
        )
        mail.send(msg)
    except Exception as e:
        return jsonify({"message": f"Failed to send email: {str(e)}"}), 500

    return jsonify({
        "message": "Password reset link has been sent to your email"
    }), 200


# ============================================================
# POST /api/auth/reset-password
# ============================================================
@auth_bp.route('/reset-password', methods=['POST'])
@jwt_required()
def reset_password():
    user_id = get_jwt_identity()
    data = request.get_json()
    new_password = data.get('new_password')
    confirm_password = data.get('confirm_password')

    if not new_password or not confirm_password:
        return jsonify({"message": "Both fields are required"}), 400

    if new_password != confirm_password:
        return jsonify({"message": "Passwords do not match"}), 400

    if len(new_password) < 6:
        return jsonify({"message": "Password must be at least 6 characters"}), 400

    user = User.query.get(user_id)
    if not user:
        return jsonify({"message": "User not found"}), 404

    user.password = bcrypt.generate_password_hash(new_password).decode('utf-8')
    db.session.commit()

    return jsonify({"message": "Password reset successfully"}), 200


# ============================================================
# POST /api/auth/social-login
# Google / Apple Firebase token verify karta hai
# ============================================================
@auth_bp.route('/social-login', methods=['POST'])
def social_login():
    from app.utils.firebase_auth import verify_firebase_token

    data = request.get_json()
    id_token = data.get('id_token')
    provider  = data.get('provider', 'google')

    if not id_token:
        return jsonify({"message": "Firebase token is required"}), 400

    # Firebase token verify karo
    firebase_user = verify_firebase_token(id_token)

    if not firebase_user:
        return jsonify({"message": "Invalid or expired Firebase token"}), 401

    email = firebase_user.get('email')
    name  = firebase_user.get('name') or (email.split('@')[0] if email else 'User')

    if not email:
        return jsonify({"message": "Email not found in token"}), 400

    # User pehle se hai ya naya banana hai
    user = User.query.filter_by(email=email).first()

    if not user:
        # Social login user ke liye random password set karo
        random_password = secrets.token_hex(16)
        hashed_password = bcrypt.generate_password_hash(
            random_password
        ).decode('utf-8')

        user = User(
            name=name,
            email=email,
            password=hashed_password
        )
        db.session.add(user)
        db.session.commit()

    # JWT token banao
    access_token = create_access_token(identity=str(user.id))

    return jsonify({
        "message":      f"{provider.capitalize()} login successful",
        "access_token": access_token,
        "user":         user.to_dict()
    }), 200