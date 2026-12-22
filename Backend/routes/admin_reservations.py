from flask import request
from flask_restful import Resource
from flask_jwt_extended import jwt_required
from Backend.utils.db import db
from Backend.utils.http import as_int,page_args,paginate
from Backend.utils.jwt_utils import admin_required
from Backend.models.database import ParkingLot,ReserveParkingSpot,Users


class AdminReservations(Resource):
    @jwt_required()
    @admin_required
    def get(self):
        """All reservations, newest first.

        Filters: ?status=active|released, ?lot_id=, ?user_id=, ?vehicle= (substring).
        Paging: ?page= and ?per_page= (default 50, max 100).
        """
        paging=page_args(default_per_page=50)
        if paging is None:
            return {'message':'page and per_page must be positive whole numbers'},400
        query=(db.session.query(ReserveParkingSpot,ParkingLot.prime_location_name,Users.email_id)
               .join(ParkingLot,ParkingLot.id==ReserveParkingSpot.lot_id)
               .join(Users,Users.id==ReserveParkingSpot.user_id))

        status=request.args.get('status')
        if status=='active':
            query=query.filter(ReserveParkingSpot.leaving_timestamp.is_(None))
        elif status=='released':
            query=query.filter(ReserveParkingSpot.leaving_timestamp.isnot(None))
        elif status:
            return {'message':"status must be 'active' or 'released'"},400

        for name,column in (('lot_id',ReserveParkingSpot.lot_id),('user_id',ReserveParkingSpot.user_id)):
            raw=request.args.get(name)
            if raw is not None:
                value=as_int(raw,minimum=1)
                if value is None:
                    return {'message':f'{name} must be a positive whole number'},400
                query=query.filter(column==value)

        vehicle=(request.args.get('vehicle') or '').strip()
        if vehicle:
            query=query.filter(ReserveParkingSpot.vehicle_number.ilike(f'%{vehicle}%'))

        rows,total=paginate(query.order_by(ReserveParkingSpot.id.desc()),*paging)
        reservations=[{
            'id':r.id,
            'user_id':r.user_id,
            'email_id':email,
            'lot_id':r.lot_id,
            'prime_location_name':lot_name,
            'spot_id':r.spot_id,
            'vehicle_number':r.vehicle_number,
            'parking_timestamp':r.parking_timestamp,
            'leaving_timestamp':r.leaving_timestamp,
            'parking_cost':r.parking_cost,
        } for r,lot_name,email in rows]
        return {'message':'here are the details','reservations':reservations,
                'total':total,'page':paging[0],'per_page':paging[1]},200
