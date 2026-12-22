from flask_restful import Resource
from sqlalchemy import func
from flask_jwt_extended import jwt_required,get_jwt_identity
from Backend.utils.db import db
from Backend.utils.jwt_utils import user_required
from Backend.utils.redis_client import cache,user_summary_key
from Backend.models.database import ParkingLot, ReserveParkingSpot
import json

class UserSummary(Resource):
    @jwt_required()
    @user_required
    def get(self):
        user_id=get_jwt_identity()
        # Keyed per user: one shared key showed the first caller's history to everyone.
        cache_k=user_summary_key(user_id)
        cached_d=cache.get(cache_k)
        if cached_d:
            return {'message':'from cache','summary':json.loads(cached_d)}
        # Joined on the reservation's lot_id: going through Parking_spot dropped every booking
        # whose spot was later removed from the lot.
        details=(db.session.query(ParkingLot.id,ParkingLot.prime_location_name,func.count().label('used'),
                                  func.coalesce(func.sum(ReserveParkingSpot.parking_cost),0))
                 .join(ReserveParkingSpot,ReserveParkingSpot.lot_id==ParkingLot.id)
                 .filter(ReserveParkingSpot.user_id==user_id,ReserveParkingSpot.leaving_timestamp.isnot(None))
                 .group_by(ParkingLot.id).all())
        summary=[{'lot_id':lot_id,'name':name,'used':used,'spent':spent} for lot_id,name,used,spent in details]
        if not summary:
            return {'message':'no data to use','summary':[]},200
        cache.setex(cache_k,300,json.dumps(summary))
        return {'message': 'Success', 'summary': summary}, 200
