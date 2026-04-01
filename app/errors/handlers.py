from flask import Blueprint, render_template
from flask_wtf.csrf import CSRFError

errors_bp = Blueprint('errors', __name__)


def register_errors(app):
    """Register error handlers with the app."""
    
    @app.errorhandler(404)
    def error_404(error):
        return render_template('errors/404.html', title='404 - Page Not Found'), 404
    
    @app.errorhandler(403)
    def error_403(error):
        return render_template('errors/403.html', title='403 - Forbidden'), 403
    
    @app.errorhandler(500)
    def error_500(error):
        return render_template('errors/500.html', title='500 - Server Error'), 500
    
    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return render_template('errors/csrf_error.html', 
                              title='CSRF Error',
                              error=error), 400
    
    @app.errorhandler(400)
    def error_400(error):
        return render_template('errors/400.html', title='400 - Bad Request'), 400
    
    @app.errorhandler(413)
    def error_413(error):
        return render_template('errors/413.html', title='File Too Large'), 413
