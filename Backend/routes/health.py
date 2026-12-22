from flask_restful import Resource
from sqlalchemy import text
from Backend.utils.db import db
from Backend.utils.redis_client import cache


class Health(Resource):
    def get(self):
        """Liveness for load balancers and uptime checks. Redis is optional, the DB is not."""
        try:
            db.session.execute(text('SELECT 1'))
            database='ok'
        except Exception:
            database='down'
        status={'status':'ok' if database=='ok' else 'degraded','database':database,
                'cache':'ok' if cache.ping() else 'unavailable'}
        return status,200 if database=='ok' else 503
