import logging
from flask import Flask, render_template

from config import Config
from models.db import get_backend_info, init_db
from routes import get_csrf_token
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.booking_routes import booking_bp
from routes.main_routes import main_bp

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    with app.app_context():
        init_db()

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_globals():
        return {
            "csrf_token": get_csrf_token,
            "app_name": Config.APP_NAME,
            "db_info": get_backend_info(),
        }

    @app.template_filter("inr")
    def format_inr(value):
        try:
            return f"₹{float(value):,.2f}"
        except (TypeError, ValueError):
            return "₹0.00"

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("error.html", code=403, title="Access Denied", message=str(error)), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, title="Page Not Found", message="The requested railway page or PNR record could not be found."), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("error.html", code=500, title="Internal Server Error", message="An unexpected error occurred. Please try again."), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
