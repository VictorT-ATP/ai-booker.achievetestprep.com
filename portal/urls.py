from flask import Blueprint, abort, current_app, render_template, request
portal_bp = Blueprint("portal", __name__)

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

        user = get_user(username)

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
        if get_user(username=username):
            flash('Username already exists.')
            return redirect(url_for('register'))

        new_user = User(username=username)
        new_user.set_password(password)  # Store secure hash, never plain text
        new_user.save()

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