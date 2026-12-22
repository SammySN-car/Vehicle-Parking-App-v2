from flask_restful import Resource
from flask_jwt_extended import jwt_required
from Backend.utils.db import db
from Backend.utils.jwt_utils import admin_required
from sqlalchemy import func
from Backend.models.database import ParkingLot,ParkingSpot,ReserveParkingSpot
from Backend.utils.redis_client import cache,ADMIN_SUMMARY_KEY
import json

class AdminSummary(Resource):
    @jwt_required()
    @admin_required
    def get(self):
        cached_d=cache.get(ADMIN_SUMMARY_KEY)
        if cached_d:
            return {'message':'from cache','summary':json.loads(cached_d)}
        # Three grouped queries instead of three per lot. Revenue is keyed on the reservation's
        # own lot_id, so it survives spots being removed from the lot.
        counts={}
        for lot_id,status,n in (db.session.query(ParkingSpot.lot_id,ParkingSpot.status,func.count())
                                .group_by(ParkingSpot.lot_id,ParkingSpot.status)):
            counts[(lot_id,status)]=n
        revenue_by_lot=dict(db.session.query(ReserveParkingSpot.lot_id,func.sum(ReserveParkingSpot.parking_cost))
                            .filter(ReserveParkingSpot.leaving_timestamp.isnot(None))
                            .group_by(ReserveParkingSpot.lot_id))
        summary_data=[]
        total_occupied=0
        total_available=0
        total_revenue=0
        for lot in ParkingLot.query.order_by(ParkingLot.id):
            occupied=counts.get((lot.id,'O'),0)
            available=counts.get((lot.id,'A'),0)
            revenue=revenue_by_lot.get(lot.id) or 0

            total_available+=available
            total_occupied+=occupied
            total_revenue+=revenue
            summary_data.append({
                'lot_id':lot.id,
                'name':lot.prime_location_name,
                'available':available,
                'occupied':occupied,
                'revenue':revenue
            })
        # Lists stay empty when there are no lots (this used to raise UnboundLocalError).
        summary={'loty':[d['lot_id'] for d in summary_data],
                 'names':[d['name'] for d in summary_data],
                 'revenuety':[d['revenue'] for d in summary_data],
                 'occupiedity':[d['occupied'] for d in summary_data],
                 'availablety':[d['available'] for d in summary_data],
                 'total_available':total_available,'total_occupied':total_occupied,'total_revenue':total_revenue}
        cache.setex(ADMIN_SUMMARY_KEY,300,json.dumps(summary))
        return {'message':'here are the details','summary':summary},200
