import mimetypes
from flask import Flask, render_template, request, redirect, url_for, flash
from dotenv import load_dotenv
from logging.config import dictConfig
import logging
from api.urls import api_bp
import os
from flask_sqlalchemy import SQLAlchemy
from api.constants import ALLOWED_HOSTS, AUTH_SECRET, DATABASE_URI
from flask_login import LoginManager, UserMixin, login_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
load_dotenv()
mimetypes.add_type('text/javascript', '.js')

dictConfig(
    {
        "version": 1,
        "formatters": {
            "default": {
                "format": "[%(asctime)s] %(levelname)s > %(module)s: %(message)s",
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
                "formatter": "default",
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "filename": "log/app.log",
                "maxBytes": 1000000,
                "backupCount": 10,
                "formatter": "default",
            },
        },
        "root": {"level": "DEBUG", "handlers": ["console", "file"]},
    }
)

app = Flask(__name__)

# Essential configuration for cookies and sessions
app.config['SECRET_KEY'] = AUTH_SECRET
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URI
print(DATABASE_URI)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

#  Security -----------------------------------*********
class User(UserMixin, db.Model):
    # Explicitly sets the table name to "users"
    __tablename__ = 'users'
    # Required fields for Flask-Login and authentication
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)  # Often required for modern apps
    password_hash = db.Column(db.String(256), nullable=False)

    # Optional but highly recommended operational fields
    is_active = db.Column(db.Boolean, default=True)  # Used by Flask-Login to block banned users
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.login_view = 'login'  # Redirects unauthorized users here
login_manager.init_app(app)

# Required user loader function for Flask-Login session tracking
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
#  End of Security ----------------------------*********

@app.before_request
def access_validation():
    public_endpoints = ['login', 'static']
    if request.endpoint in public_endpoints:
        return  # Allow the request to pass through normally
    if not current_user.is_authenticated:
        return redirect(url_for('login'))

def create_app():
    # Urls Registration
    app.register_blueprint(api_bp)
    #
    app.jinja_env.variable_start_string = '[['
    app.jinja_env.variable_end_string = ']]'
    app.logger.setLevel(logging.DEBUG if os.getenv(
        "FLASK_DEBUG", "true").lower() == "true" else logging.INFO)
    app.config['ALLOWED_HOSTS'] = ALLOWED_HOSTS
    with app.app_context():
        # This scans your models and creates the "users" table if it doesn't exist
        db.create_all()
    return app

# Dashboard
@app.route('/')
def index():
    data = {
        'title': 'Dashboard'
    }
    return render_template('dashboard/index.html', **data)

# features: Dialer Service
@app.route('/call_service')
def call_service():
    data = {
        'title': 'Dialer Service'
    }
    return render_template('call_service/index.html', **data)

# features: Test Zone
@app.route('/test_zone')
def test_zone():
    data = {
        'title': 'Test Zone'
    }
    return render_template('test_zone/index.html', **data)

# features: Conversation Log
@app.route('/conversations_log')
def conversations_log():
    data = {
        'title': 'Conversations'
    }
    return render_template('conversations_log/index.html', **data)

# features: Statistics
@app.route('/statistics')
def statistics():
    data = {
        'title': 'Statistics'
    }
    return render_template('statistics/index.html', **data)

# features: Settings
@app.route('/settings')
def settings():
    data = {
        'title': 'Settings'
    }
    return render_template('settings/index.html', **data)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        # Verify the user exists and the password match the hash
        if user and user.check_password(password):
            login_user(user)  # Creates the session cookie
            return redirect(url_for('/'))

        flash('Invalid credentials.')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        # Check if user already exists
        if User.query.filter_by(username=username).first():
            flash('Username already exists.')
            return redirect(url_for('register'))

        new_user = User(username=username)
        new_user.set_password(password)  # Store secure hash, never plain text
        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))

    return render_template('register_first.html')
    '''
        <form method="POST">
            <h2>Register</h2>
            <input type="text" name="username" placeholder="Username" required><br>
            <input type="password" name="password" placeholder="Password" required><br>
            <button type="submit">Sign Up</button>
        </form>
    '''

if __name__ == "__main__":
    main_app = create_app()
    main_app.run(port=5000, debug=True)