from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import current_user, login_user, logout_user  # type: ignore[import-untyped]

from api.sys_config import GOOGLE_REDIRECT_URI
from portal.auth import is_allowed_email, oauth
from security import get_or_create_user

portal_bp = Blueprint("portal", __name__)

# Dashboard
@portal_bp.route('/')
def index():
    data = {
        'title': 'Dashboard'
    }
    return render_template('dashboard/index.html', **data)

# features: Dialer Service
@portal_bp.route('/call_service')
def call_service():
    data = {
        'title': 'Dialer Service'
    }
    return render_template('call_service/index.html', **data)

# features: Test Zone
@portal_bp.route('/test_zone')
def test_zone():
    data = {
        'title': 'Test Zone'
    }
    return render_template('test_zone/index.html', **data)

# features: Conversation Log
@portal_bp.route('/conversations_log')
def conversations_log():
    data = {
        'title': 'Conversations'
    }
    return render_template('conversations_log/index.html', **data)

# features: Statistics
@portal_bp.route('/statistics')
def statistics():
    data = {
        'title': 'Statistics'
    }
    return render_template('statistics/index.html', **data)

# features: Settings
@portal_bp.route('/settings')
def settings():
    data = {
        'title': 'Settings'
    }
    return render_template('settings/index.html', **data)


@portal_bp.route('/login')
def login():
    if current_user.is_authenticated:
        return redirect(url_for('portal.index'))
    data = {
        'title': 'Sign in to continue',
    }
    return render_template('login.html', **data)


@portal_bp.route('/auth/google')
def google_login():
    redirect_uri = GOOGLE_REDIRECT_URI or url_for(
        'portal.google_callback', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@portal_bp.route('/auth/google/callback')
def google_callback():
    token = oauth.google.authorize_access_token()
    userinfo = token.get('userinfo') or oauth.google.userinfo(token=token)

    email = (userinfo.get('email') or '').strip().lower()
    if not userinfo.get('email_verified'):
        flash('Your Google account email is not verified.')
        return redirect(url_for('portal.login'))
    if not is_allowed_email(email):
        flash('Your email domain is not authorized to use this application.')
        return redirect(url_for('portal.login'))

    user = get_or_create_user(
        email=email,
        full_name=userinfo.get('name'),
        google_sub=userinfo.get('sub'),
    )
    login_user(user)
    return redirect(url_for('portal.index'))


@portal_bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('portal.login'))
