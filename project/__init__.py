# FILE GUIDE: Flask application setup: registers pages/API routes, central error handlers, and security protections.
"""Flask application factory: presentation routes → application logic → SQL data layer."""
from __future__ import annotations
import hmac
import os
import secrets
from datetime import date, datetime
from flask import Flask, jsonify, render_template, request, session
from dotenv import load_dotenv
from pymysql.err import IntegrityError, OperationalError, ProgrammingError, DataError, InternalError
from .services import DomainError


# PURPOSE: Configure the Flask application and register all components.
def create_app(test_config=None):
    """Create app."""
    load_dotenv()
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config.update(
        SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get(
            'SESSION_COOKIE_SECURE', '').lower() == 'true',
        JSON_SORT_KEYS=False,
        MAX_CONTENT_LENGTH=32 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    from .routes.auth import bp as auth_bp
    from .routes.staff import bp as staff_bp
    from .routes.books import bp as books_bp
    from .routes.members import bp as member_bp
    from .routes.loans import bp as loan_bp
    from .routes.events import bp as event_bp
    from .routes.public import bp as public_bp
    from .routes.member_portal import bp as member_portal_bp
    for bp in [auth_bp, staff_bp, books_bp, member_bp, loan_bp, event_bp, public_bp, member_portal_bp]:
        app.register_blueprint(bp)

    # PURPOSE: Provide home functionality.
    @app.route('/')
    def home():
        """Home."""
        return render_template('public_home.html')

    # PURPOSE: Provide staff home functionality.
    @app.route('/staff/login')
    @app.route('/staff')
    def staff_home():
        """Staff home."""
        return render_template('index.html')

    # PURPOSE: Provide member home functionality.
    @app.route('/member/login')
    @app.route('/member')
    def member_home():
        """Member home."""
        return render_template('member.html')

    # PURPOSE: Provide privacy page functionality.
    @app.route('/privacy')
    def privacy_page():
        return render_template('privacy.html')

    # PURPOSE: Provide terms page functionality.
    @app.route('/terms')
    def terms_page():
        return render_template('terms.html')

    # PURPOSE: Provide public events page functionality.
    @app.route('/events/register')
    def public_events_page():
        """Public events page."""
        return render_template('public.html')

    # PURPOSE: Provide csrf guard functionality.
    @app.before_request
    def csrf_guard():
        # Same-origin JSON API and synchronizer-token protection on every mutation.
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            token = session.get('csrf_token')
            supplied = request.headers.get('X-CSRF-Token', '')
            if not token or not hmac.compare_digest(token, supplied):
                return jsonify(error='Invalid CSRF token; reload the page.'), 403

    # PURPOSE: Provide security headers functionality.
    @app.after_request
    def security_headers(response):
        """Security headers."""
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        response.headers['Cache-Control'] = 'no-store'
        return response

    # PURPOSE: Provide domain error functionality.
    @app.errorhandler(DomainError)
    def domain_error(exc):
        """Domain error."""
        return jsonify(error=str(exc)), exc.status

    # PURPOSE: Provide integrity error functionality.
    @app.errorhandler(IntegrityError)
    def integrity_error(exc):
        """Integrity error."""
        errno = exc.args[0] if exc.args else None
        if errno == 1062:
            return jsonify(error='This email, ISBN or registration already exists. Check for duplicates.'), 409
        if errno in (1451, 1452):
            return jsonify(error='The related database record is missing or still referenced.'), 400
        return jsonify(error='Database validation failed.'), 400

    # PURPOSE: Provide operation error functionality.
    @app.errorhandler(OperationalError)
    def operation_error(exc):
        # MySQL SIGNAL SQLSTATE '45000' is surfaced as 1644.
        errno = exc.args[0] if exc.args else None
        if errno == 1644:
            return jsonify(error=str(exc.args[1]) if len(exc.args) > 1 else 'Database rule rejected the request.'), 400
        app.logger.exception('MySQL operation error')
        return jsonify(error='Database operation failed; check the server connection and schema.'), 500

    # PURPOSE: Provide sql error functionality.
    @app.errorhandler(ProgrammingError)
    @app.errorhandler(DataError)
    @app.errorhandler(InternalError)
    def sql_error(exc):
        app.logger.exception('Database query or schema error')
        return jsonify(error='Database query failed. Check the Flask terminal and run the database check script.'), 500

    # PURPOSE: Provide api error functionality.
    @app.errorhandler(Exception)
    def api_error(exc):
        # Never send HTML tracebacks to JavaScript API clients.
        # Preserve HTTP errors (such as 403 and 404) and log unexpected failures.
        from werkzeug.exceptions import HTTPException
        if isinstance(exc, HTTPException):
            if request.path.startswith('/api/'):
                return jsonify(error=exc.description), exc.code
            return exc
        app.logger.exception('Unexpected application error')
        if request.path.startswith('/api/'):
            return jsonify(error='Unexpected server error. Check the Flask terminal.'), 500
        return 'Unexpected server error', 500

    # PURPOSE: Provide not found functionality.
    @app.errorhandler(404)
    def not_found(_exc):
        """Not found."""
        if request.path.startswith('/api/'):
            return jsonify(error='Page or API endpoint not found.'), 404
        return render_template('public_home.html'), 404

    # PURPOSE: Provide encode json functionality.
    def encode_json(obj):
        """Encode json."""
        if isinstance(obj, (date, datetime)):
            return obj.isoformat()
        from decimal import Decimal

        if isinstance(obj, Decimal):
            return float(obj)
        raise TypeError(f'Cannot JSON encode {type(obj).__name__}')

    app.json.default = encode_json
    return app
