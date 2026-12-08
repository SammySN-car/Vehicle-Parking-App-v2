from flask_jwt_extended import get_jwt_identity,verify_jwt_in_request
from functools import wraps
from Backend.models.database import Users


def _role_required(role, message):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args,**kwargs):
            verify_jwt_in_request()
            user=Users.query.get(get_jwt_identity())
            # A token can outlive its account (deleted user, reset database).
            if user is None:
                return {'message':'account not found, please log in again'},401
            if user.role!=role:
                return {'message':message},403
            return fn(*args,**kwargs)
        return wrapper
    return decorator


admin_required=_role_required('admin','admins only')
user_required=_role_required('user','users only')
