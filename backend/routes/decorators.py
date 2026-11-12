
from functools import wraps

from flask import jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from extensions import db
import models


def role_required(*allowed_roles):

    def decorator(route_function):

        @wraps(route_function)
        @jwt_required()
        def wrapper(*args, **kwargs):

            user_id = get_jwt_identity()

            user = db.session.get(models.User, int(user_id))

            if not user or not user.is_active:
                return jsonify({
                    "message": "Invalid or inactive account"
                }), 401

            if user.role.name not in allowed_roles:
                return jsonify({
                    "message": "You do not have permission"
                }), 403

            return route_function(*args, **kwargs)

        return wrapper

    return decorator
