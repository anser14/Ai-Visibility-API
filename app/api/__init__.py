from __future__ import annotations

from flask import Blueprint


api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")


def register_routes():
    from app.api.profiles import bp as profiles_bp
    from app.api.queries import bp as queries_bp

    api_v1.register_blueprint(profiles_bp)
    api_v1.register_blueprint(queries_bp)

    return api_v1
