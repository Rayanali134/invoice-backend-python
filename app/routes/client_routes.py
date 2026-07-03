# Flask se Blueprint, request aur jsonify import kar rahe hain
from flask import Blueprint, request, jsonify

# app folder se db (database) import kar rahe hain
from app import db

# Client model import kar rahe hain (clients table se kaam karne ke liye)
from app.models.client import Client

# JWT ke tools import kar rahe hain - token check karne ke liye
from flask_jwt_extended import jwt_required, get_jwt_identity

# 'client_bp' naam ka Blueprint bana rahe hain
# Blueprint matlab ek alag group of routes
client_bp = Blueprint('client_bp', __name__)


# GET /api/clients/ - Saare clients lene ka route
@client_bp.route('/', methods=['GET'])
# @jwt_required() matlab bina login ke yeh route access nahi hoga
@jwt_required()
def get_clients():
    # Login kiye hue user ka id nikaal rahe hain JWT token se
    user_id = get_jwt_identity()

    # URL se 'search' parameter le rahe hain, agar na ho to khali string
    # Example: /api/clients/?search=Ali
    search = request.args.get('search', '')

    # Sirf is user ke clients database se filter kar rahe hain
    query = Client.query.filter_by(user_id=user_id)

    # Agar search word diya gaya hai to naam se search karo
    # ilike = case-insensitive search (Ali, ali, ALI sab match hoga)
    if search:
        query = query.filter(Client.name.ilike(f'%{search}%'))

    # Results ko naye se purane ke order mein laao aur sab fetch karo
    clients = query.order_by(Client.created_at.desc()).all()

    # Har client ko dictionary mein convert karke JSON mein bhejo
    return jsonify([c.to_dict() for c in clients]), 200


# GET /api/clients/1 - Ek specific client lene ka route
# <int:client_id> URL mein se client ka id leta hai
@client_bp.route('/<int:client_id>', methods=['GET'])
@jwt_required()
def get_client(client_id):
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Us user ka woh specific client dhundho jiska id match kare
    # dono conditions zaroori hain - id bhi aur user_id bhi
    client = Client.query.filter_by(id=client_id, user_id=user_id).first()

    # Agar client nahi mila to 404 error bhejo
    if not client:
        return jsonify({"message": "Client not found"}), 404

    # Client mila to uski details JSON mein bhejo
    return jsonify(client.to_dict()), 200


# POST /api/clients/ - Naya client banane ka route
@client_bp.route('/', methods=['POST'])
@jwt_required()
def create_client():
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Request body se JSON data le rahe hain (Postman mein jo bheja)
    data = request.get_json()

    # Agar name nahi diya to error bhejo - name zaroori hai
    if not data.get('name'):
        return jsonify({"message": "Client name is required"}), 400

    # Naya Client object bana rahe hain - JSON data se values le ke
    new_client = Client(
        user_id=user_id,                          # Kon sa user bana raha hai
        name=data.get('name'),                    # Client ka naam
        email=data.get('email'),                  # Client ki email
        phone=data.get('phone'),                  # Client ka phone
        company_name=data.get('company_name'),    # Company naam
        address=data.get('address'),              # Pata
        city=data.get('city'),                    # Shehar
        state=data.get('state'),                  # State/Province
        country=data.get('country'),              # Mulk
        postal_code=data.get('postal_code')       # Postal code
    )

    # Naye client ko database session mein add karo (abhi save nahi hua)
    db.session.add(new_client)

    # Abhi database mein permanently save karo
    db.session.commit()

    # Naye client ki details JSON mein bhejo, 201 = Successfully Created
    return jsonify(new_client.to_dict()), 201


# PUT /api/clients/1 - Existing client update karne ka route
@client_bp.route('/<int:client_id>', methods=['PUT'])
@jwt_required()
def update_client(client_id):
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Pehle check karo ke yeh client exist karta hai aur is user ka hai
    client= Client.query.filter_by(id=client_id, user_id=user_id).first()

    # Client nahi mila to 404 error
    if not client:
        return jsonify({"message": "Client not found"}), 404

    # Request body se naya data le rahe hain
    data = request.get_json()

    # Har field update karo - agar naya value nahi diya to purana rakho
    # data.get('name', client.name) = agar 'name' diya to naya, warna purana
    client.name = data.get('name', client.name)
    client.email = data.get('email', client.email)
    client.phone = data.get('phone', client.phone)
    client.company_name = data.get('company_name', client.company_name)
    client.address = data.get('address', client.address)
    client.city = data.get('city', client.city)
    client.state = data.get('state', client.state)
    client.country = data.get('country', client.country)
    client.postal_code = data.get('postal_code', client.postal_code)

    # Updated data database mein save karo
    db.session.commit()

    # Updated client ki details JSON mein bhejo
    return jsonify(client.to_dict()), 200


# DELETE /api/clients/1 - Client delete karne ka route
@client_bp.route('/<int:client_id>', methods=['DELETE'])
@jwt_required()
def delete_client(client_id):
    # Login kiye hue user ka id nikaal rahe hain
    user_id = get_jwt_identity()

    # Pehle check karo ke yeh client exist karta hai aur is user ka hai
    client = Client.query.filter_by(id=client_id, user_id=user_id).first()

    # Client nahi mila to 404 error
    if not client:
        return jsonify({"message": "Client not found"}), 404

    # Database session se client ko remove karo
    db.session.delete(client)

    # Delete ko permanently database mein apply karo
    db.session.commit()

    # Success message bhejo
    return jsonify({"message": "Client deleted successfully"}), 200