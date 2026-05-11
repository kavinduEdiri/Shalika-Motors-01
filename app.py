from flask import Flask
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from dotenv import load_dotenv
from pymongo import MongoClient
from flask_pymongo import PyMongo
import ssl
import os

load_dotenv()

app = Flask(__name__, template_folder='frontend/templates', static_folder='frontend/static')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'fallback_secret')

# Connect using MongoClient directly with SSL disabled
mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/shalika_motors')

client = MongoClient(
    mongo_uri,
    tls=True,
    tlsAllowInvalidCertificates=True,
    tlsAllowInvalidHostnames=True,
    serverSelectionTimeoutMS=30000,
    connectTimeoutMS=30000,
    socketTimeoutMS=30000,
)

# Create a wrapper so existing mongo.db.xxx calls still work
class MongoWrapper:
    def __init__(self, client, db_name):
        self.db = client[db_name]

mongo = MongoWrapper(client, 'shalika_motors')

bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'auth.login'

from backend.models.user import User

@login_manager.user_loader
def load_user(user_id):
    return User.get_by_id(user_id)

# Register blueprints
from backend.routes.auth import auth_bp
from backend.routes.dashboard import dashboard_bp
from backend.routes.store import store_bp
from backend.routes.repair import repair_bp
from backend.routes.service import service_bp
from backend.routes.ev import ev_bp
from backend.routes.payroll import payroll_bp
from backend.routes.revenue import revenue_bp

app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(store_bp)
app.register_blueprint(repair_bp)
app.register_blueprint(service_bp)
app.register_blueprint(ev_bp)
app.register_blueprint(payroll_bp)
app.register_blueprint(revenue_bp)

def init_db():
    """Initialize default users and data"""
    from backend.utils.seed import seed_data
    seed_data(mongo, bcrypt)

if __name__ == '__main__':
    with app.app_context():
        init_db()
    port = int(os.getenv('PORT', 5000))
    app.run(debug=os.getenv('DEBUG', 'True') == 'True', port=port)