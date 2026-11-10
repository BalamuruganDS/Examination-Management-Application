
from functools import wraps
from flask import session, jsonify

from extensions import db
import models


def role_required(*allowed_roles):

    def decorator(route_function):

        @wraps(route_function)
        def wrapper(*args, **kwargs):

            user_id = session.get("user_id")

            # Check login
            if not user_id:
                return jsonify({
                    "message": "Please log in first"
                }), 401

            # Get logged-in user
            user = db.session.get(models.User, user_id)

            if not user or not user.is_active:
                session.clear()
                return jsonify({
                    "message": "Invalid or inactive account"
                }), 401

            # Check user role
            if user.role.name not in allowed_roles:
                return jsonify({
                    "message": "You do not have permission"
                }), 403

            return route_function(*args, **kwargs)

        return wrapper

    return decorator
