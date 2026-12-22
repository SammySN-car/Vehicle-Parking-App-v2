from flask_restful import Resource
from Backend.utils.http import json_body
from flask_jwt_extended import jwt_required,get_jwt_identity
from Backend.utils.db import db
from Backend.models.database import ReserveParkingSpot,ParkingLot,ParkingSpot
from Backend.utils.jwt_utils import user_required
from sqlalchemy import func,String


def _bookable_lots():
    """Lots with at least one free spot, with that count as 'available'."""
    return (db.session.query(ParkingLot.id,ParkingLot.prime_location_name,ParkingLot.address,ParkingLot.price,
                             ParkingLot.pincode,func.count(ParkingSpot.id).label('available'))
            .join(ParkingSpot,ParkingSpot.lot_id==ParkingLot.id)
            .filter(ParkingSpot.status=='A')
            .group_by(ParkingLot.id))


def _lot_dicts(rows):
    return [{'id':id,'prime_location_name':name,'address':address,'price':price,'pincode':pincode,
             'available':available} for id,name,address,price,pincode,available in rows]


class UserInfoSearch(Resource):
    @jwt_required()
    @user_required
    def get(self):
        user_id=get_jwt_identity()
        # Joined on the reservation's own lot_id: going through Parking_spot hid every booking
        # whose spot was later removed from the lot.
        mine=(db.session.query(ReserveParkingSpot,ParkingLot.prime_location_name,ParkingLot.price)
              .join(ParkingLot,ParkingLot.id==ReserveParkingSpot.lot_id)
              .filter(ReserveParkingSpot.user_id==user_id)
              .order_by(ReserveParkingSpot.id.desc()).all())
        released=[{'id':r.id,'prime_location_name':name,'vehicle_number':r.vehicle_number,
                   'leaving_timestamp':r.leaving_timestamp,'parking_timestamp':r.parking_timestamp,
                   'parking_cost':r.parking_cost} for r,name,_ in mine if r.leaving_timestamp]
        booked=[{'id':r.id,'prime_location_name':name,'vehicle_number':r.vehicle_number,
                 'parking_timestamp':r.parking_timestamp,'price':price} for r,name,price in mine
                if not r.leaving_timestamp]
        return {'released':released,'booked':booked,'details':_lot_dicts(_bookable_lots().all())},200

    @jwt_required()
    @user_required
    def post(self):
        data=json_body()
        search_term=str(data.get('search_term') or '').strip()
        if not search_term:
            return {'message':'wrong input'},400
        pattern=f'%{search_term}%'
        rows=_bookable_lots().filter(ParkingLot.prime_location_name.ilike(pattern)
                                     |func.cast(ParkingLot.pincode,String).ilike(pattern)).all()
        return {'lots':_lot_dicts(rows),'search_term':search_term},200
