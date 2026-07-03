# Flask core library import kar rahe hain - web application banane ke liye
from flask import Flask

# Flask SQLAlchemy import kar rahe hain - Python se database se baat karne ke liye
from flask_sqlalchemy import SQLAlchemy

# Flask Migrate import kar rahe hain - database tables banane aur update karne ke liye
from flask_migrate import Migrate

# JWT Manager import kar rahe hain - login tokens handle karne ke liye
from flask_jwt_extended import JWTManager

# Bcrypt import kar rahe hain - passwords ko encrypt karne ke liye
from flask_bcrypt import Bcrypt

# Flask Mail import kar rahe hain - email bhejne ke liye
from flask_mail import Mail

# CORS import kar rahe hain - React frontend ko backend se baat karne dene ke liye
# CORS ke bina browser React ki request block kar deta hai
from flask_cors import CORS

# Apni config file se Config class import kar rahe hain
# Config mein database URL, JWT secret, mail settings wagera hain
from config import Config


# ---- Saari extensions globally bana rahe hain ----
# Abhi sirf object ban rahe hain, app se connect baad mein honge

# Database object - saare models aur queries is se chalenge
db = SQLAlchemy()

# Migrate object - flask db migrate / flask db upgrade commands ke liye
migrate = Migrate()

# JWT object - token banana aur verify karna is se hoga
jwt = JWTManager()

# Bcrypt object - password hash karna aur check karna is se hoga
bcrypt = Bcrypt()

# Mail object - email bhejne ke liye is ka use hoga
mail = Mail()


# ---- Application Factory Function ----
# Yeh function poori Flask application bana kar return karta hai
# Factory pattern use kiya hai taake testing mein alag app bana sakein
def create_app():

    # Flask application ka object bana rahe hain
    # __name__ = current package ka naam (app folder)
    # template_folder = HTML templates kahan hain (PDF ke liye use hota hai)
    app = Flask(__name__, template_folder='templates')

    # Config class se saari settings app mein load kar rahe hain
    # Jaise database URL, JWT secret key, mail settings wagera
    app.config.from_object(Config)
   
    app.config['MAIL_DEFAULT_SENDER'] = app.config['MAIL_USERNAME']
    # ---- Extensions ko app se connect kar rahe hain ----

    # Database ko app se jodo
    db.init_app(app)

    # Migrate ko app aur database dono se jodo
    migrate.init_app(app, db)

    # JWT Manager ko app se jodo
    jwt.init_app(app)

    # Bcrypt ko app se jodo
    bcrypt.init_app(app)

    # Mail ko app se jodo
    mail.init_app(app)

    # CORS enable kar rahe hain - React frontend (localhost:5173) se
    # backend (localhost:5000) par requests aane dene ke liye
    CORS(app)

    # ---- Saare Models import kar rahe hain ----
    # Yeh imports yahan karne ki wajah:
    # Agar upar karein to circular import error aa sakta hai
    # Models import hone se SQLAlchemy ko pata chalta hai ke tables kaise banani hain
    from app.models import user, client, invoice, invoice_item, payment, company_settings, email_log

    # ---- Saare Route Blueprints import kar rahe hain ----
    # Blueprint = ek group of related routes
    from app.routes.auth_routes import auth_bp          # Register, Login, Logout routes
    from app.routes.client_routes import client_bp      # Client CRUD routes
    from app.routes.invoice_routes import invoice_bp    # Invoice CRUD + PDF + Email routes
    from app.routes.dashboard_routes import dashboard_bp # Dashboard analytics routes

    # ---- Blueprints ko app mein register kar rahe hain ----
    # url_prefix = har route ke aage yeh lagega automatically

    # Auth routes: /api/auth/login, /api/auth/register etc
    app.register_blueprint(auth_bp, url_prefix='/api/auth')

    # Client routes: /api/clients/, /api/clients/1 etc
    app.register_blueprint(client_bp, url_prefix='/api/clients')

    # Invoice routes: /api/invoices/, /api/invoices/1/pdf etc
    app.register_blueprint(invoice_bp, url_prefix='/api/invoices')

    # Dashboard routes: /api/dashboard/ etc
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')

    # Tayyar app return kar rahe hain
    # run.py is return hone wale app ko use karta hai server start karne ke liye
    return app