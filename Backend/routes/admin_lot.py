from flask_restful import Resource
from flask_jwt_extended import jwt_required
from Backend.utils.db import db
from Backend.models.database import ParkingLot,ParkingSpot
from Backend.utils.jwt_utils import admin_required
from Backend.utils.redis_client import forget_summaries
from Backend.utils.http import json_body,as_int
from sqlalchemy import text


def _lot_fields():
    """Validated lot fields from the request body, or an error response tuple."""
    data=json_body()
    fields={k:data.get(k) for k in ('prime_location_name','price','address','pincode','maximum_number_of_spots')}
    if not all(fields.values()):
        return None,({'message':'require all details'},400)
    for key,minimum in (('price',1),('pincode',0),('maximum_number_of_spots',1)):
        number=as_int(fields[key],minimum=minimum)
        if number is None:
            return None,({'message':f'{key} must be a whole number of at least {minimum}'},400)
        fields[key]=number
    return fields,None

class AddLot(Resource):
    @jwt_required()
    @admin_required
    def post(self):
        fields,error=_lot_fields()
        if error:
            return error
        lot=ParkingLot(**fields)
        db.session.add(lot)
        db.session.flush()

        for _ in range(fields['maximum_number_of_spots']):
            spot=ParkingSpot(
                lot_id=lot.id
            )
            db.session.add(spot)
        
        db.session.commit()
        forget_summaries()

        return {'message':'lot added successfully'},201
    
class EditLot(Resource):
    @jwt_required()
    @admin_required
    def put(self,lot_id):
        fields,error=_lot_fields()
        if error:
            return error
        lot=ParkingLot.query.get(lot_id)
        if not lot:
            return {'message':'Parking lot not found'},404
        maximum_number_of_spots=fields['maximum_number_of_spots']
        lots=lot.maximum_number_of_spots
        for key,value in fields.items():
            setattr(lot,key,value)

        if maximum_number_of_spots > lots:
            for _ in range(maximum_number_of_spots - lots):
                spot=ParkingSpot(lot_id=lot.id)
                db.session.add(spot)
        elif maximum_number_of_spots<lots:
            free=ParkingSpot.query.filter_by(lot_id=lot_id,status='A').count()
            to_remove=lots-maximum_number_of_spots
            if to_remove<=free:
                # Drop the highest-numbered free bays so the remaining layout stays put.
                free_spots=(ParkingSpot.query.filter_by(lot_id=lot_id,status='A')
                            .order_by(ParkingSpot.id.desc()).limit(to_remove).all())
                for spot in free_spots:
                    db.session.delete(spot)
            else:
                db.session.rollback()
                return {'message':'Free up spot first to delete'},409
        db.session.commit()
        forget_summaries()
        return {'message':'changes have been made successfully'},200
    
    @jwt_required()
    @admin_required
    def get(self,lot_id):
        lot=ParkingLot.query.get(lot_id)
        if not lot:
            return {'message':'Parking lot not found'},404
        lot_details={'prime_location_name':lot.prime_location_name,'price':lot.price,'address':lot.address,'pincode':lot.pincode,'maximum_number_of_spots':lot.maximum_number_of_spots}
        return {'message':"here are the details",'lot_details':lot_details},200
    
class DeleteLot(Resource):
    @jwt_required()
    @admin_required
    def delete(self,lot_id):
        count=ParkingSpot.query.filter_by(lot_id=lot_id,status='O').count()
        if count>0:
            return {'message':'Cannot delete because all spots are not available'},409
        obj=ParkingLot.query.filter_by(id=lot_id).first()
        if not obj:
            return {'message':'Parking lot not found'},404
        db.session.delete(obj)
        db.session.commit()
        forget_summaries()
        return {'message':'lot deleted successfully'},200

class ViewLots(Resource):
    @jwt_required()
    @admin_required
    def get(self):
        sql = text("""
                    SELECT pl.*,
                        (SELECT COUNT(*) FROM Parking_spot ps WHERE ps.lot_id = pl.id AND ps.status = 'A') AS Available,
                        (SELECT COUNT(*) FROM Parking_spot ps WHERE ps.lot_id = pl.id AND ps.status = 'O') AS Occupied
                    FROM Parking_lot pl
                """)
        full_lots = [dict(row._mapping) for row in db.session.execute(sql)]
        spots_by_lot = {}
        for spot in ParkingSpot.query.order_by(ParkingSpot.id).all():
            spots_by_lot.setdefault(spot.lot_id, []).append({'id':spot.id,'lot_id':spot.lot_id,'status':spot.status})
        for lot in full_lots:
            lot['spots'] = spots_by_lot.get(lot['id'], [])
        return {'message':"Here are the details",'all_lot':full_lots},200
        