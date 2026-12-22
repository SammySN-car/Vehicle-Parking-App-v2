from flask_restful import Resource
from Backend.utils.http import json_body
from flask_jwt_extended import jwt_required,get_jwt_identity
from Backend.utils.db import db
from Backend.utils.jwt_utils import user_required
from Backend.utils.redis_client import forget_summaries
from Backend.models.database import ParkingLot,ParkingSpot,ReserveParkingSpot
from datetime import datetime
from sqlalchemy import update

TIME_FORMAT="%Y-%m-%d %H:%M:%S"
CLAIM_ATTEMPTS=5


def _first_free_spot(lot_id):
    return ParkingSpot.query.filter_by(lot_id=lot_id,status='A').order_by(ParkingSpot.id).first()


def _claim_free_spot(lot_id):
    """Mark a free spot of the lot taken and return it, or None when the lot is full.

    The UPDATE only matches while the spot is still free, so two requests that read the
    same free spot cannot both take it: the loser sees rowcount 0 and tries the next one.
    """
    for _ in range(CLAIM_ATTEMPTS):
        spot=_first_free_spot(lot_id)
        if spot is None:
            return None
        claimed=db.session.execute(
            update(ParkingSpot).where(ParkingSpot.id==spot.id,ParkingSpot.status=='A').values(status='O')
        ).rowcount
        if claimed:
            db.session.refresh(spot)
            return spot
    return None


def _hours_and_cost(reservation, now):
    start_time=datetime.strptime(reservation.parking_timestamp, TIME_FORMAT)
    hours=max(1, int((now - start_time).total_seconds() // 3600))
    lot=ParkingLot.query.get(reservation.lot_id)
    return hours, hours * lot.price


def _own_reservation(reservation_id):
    """The caller's reservation, or an error response tuple."""
    reservation=ReserveParkingSpot.query.get(reservation_id)
    if not reservation or str(reservation.user_id)!=str(get_jwt_identity()):
        return None, ({'message':'Reservation not found'},404)
    return reservation, None


class UserLotBook(Resource):
    @jwt_required()
    @user_required
    def post(self,lot_id):
        user_id=get_jwt_identity()
        data=json_body()
        vehicle_number=(data.get('vehicle_number') or '').strip().upper()
        if not vehicle_number:
            return {"message": "Enter a vehicle number"}, 400
        if not ParkingLot.query.get(lot_id):
            return {'message':'Parking lot not found'},404
        if ReserveParkingSpot.query.filter_by(vehicle_number=vehicle_number,leaving_timestamp=None).first():
            return {'message':'This vehicle is already parked; release it first'},409
        # The server picks the spot: a client-sent id could belong to another lot or be taken.
        spot=_claim_free_spot(lot_id)
        if not spot:
            return {'message':'No free spot left in this lot'},409
        reserve=ReserveParkingSpot(
            lot_id=lot_id,
            spot_id=spot.id,
            user_id=user_id,
            vehicle_number=vehicle_number,
            parking_timestamp=datetime.now().strftime(TIME_FORMAT)
        )
        db.session.add(reserve)
        db.session.commit()
        forget_summaries(user_id)
        return {'message':'Slot has been booked','reservation_id':reserve.id,'spot_id':spot.id},201

    @jwt_required()
    @user_required
    def get(self,lot_id):
        lot=ParkingLot.query.get(lot_id)
        if not lot:
            return {'message':'Parking lot not found'},404
        spots=ParkingSpot.query.filter_by(lot_id=lot_id,status='A').order_by(ParkingSpot.id).first()
        if spots:
            spot = {
                'id': spots.id,
                'lot_id': spots.lot_id,
                'status': spots.status
            }
            lot_details={'id':lot.id,'prime_location_name':lot.prime_location_name,'address':lot.address,
                         'pincode':lot.pincode,'price':lot.price,
                         'available':ParkingSpot.query.filter_by(lot_id=lot_id,status='A').count(),
                         'maximum_number_of_spots':lot.maximum_number_of_spots}
            return {'message':"spot can be booked now",'spot':spot,'lot':lot_details},200
        else:
            return {'message':'No free spot left in this lot'},409

class UserReleaseBook(Resource):
    @jwt_required()
    @user_required
    def post(self,reservation_id):
        reserve,error=_own_reservation(reservation_id)
        if error:
            return error
        if reserve.leaving_timestamp:
            return {'message':'This reservation is already released'},409
        now=datetime.now()
        _,parking_cost=_hours_and_cost(reserve, now)
        # Only close it if nobody else did meanwhile: a second concurrent release would
        # otherwise overwrite the bill and free a spot that may already be re-booked.
        closed=db.session.execute(
            update(ReserveParkingSpot)
            .where(ReserveParkingSpot.id==reserve.id,ReserveParkingSpot.leaving_timestamp.is_(None))
            .values(parking_cost=parking_cost,leaving_timestamp=now.strftime(TIME_FORMAT))
        ).rowcount
        if not closed:
            db.session.rollback()
            return {'message':'This reservation is already released'},409
        db.session.execute(update(ParkingSpot).where(ParkingSpot.id==reserve.spot_id).values(status='A'))
        db.session.commit()
        forget_summaries(reserve.user_id)
        return {"message": "Spot released successfully",'parking_cost':parking_cost}, 200

    @jwt_required()
    @user_required
    def get(self,reservation_id):
        reservation,error=_own_reservation(reservation_id)
        if error:
            return error
        now=datetime.now()
        if reservation.leaving_timestamp:
            leaving_timestamp,parking_cost=reservation.leaving_timestamp,reservation.parking_cost
            hours=None
        else:
            leaving_timestamp=now.strftime(TIME_FORMAT)
            hours,parking_cost=_hours_and_cost(reservation, now)
        lot=ParkingLot.query.get(reservation.lot_id)
        return {'message':'reservation details','reservation': {
            'id': reservation.id,
            'user_id': reservation.user_id,
            'spot_id': reservation.spot_id,
            'lot_id': reservation.lot_id,
            'prime_location_name': lot.prime_location_name if lot else None,
            'price': lot.price if lot else None,
            'parking_timestamp': reservation.parking_timestamp,
            'vehicle_number': reservation.vehicle_number,
            'leaving_timestamp':reservation.leaving_timestamp,
            'parking_cost':reservation.parking_cost
        },'leaving_timestamp':leaving_timestamp,'parking_cost':parking_cost,'hours':hours},200
