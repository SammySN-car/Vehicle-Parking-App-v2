from flask_restful import Resource
from Backend.utils.http import json_body,as_int
from flask_jwt_extended import jwt_required,get_jwt_identity
from Backend.utils.db import db
from Backend.models.database import Users
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import IntegrityError

class EditProfile(Resource):
    @jwt_required()
    def put(self,role):
        user_id=get_jwt_identity()
        data=json_body()
        password=data.get('password')
        full_name=str(data.get('full_name') or '').strip()
        address=data.get('address')
        pincode=data.get('pincode')

        # The password is optional: leaving it empty keeps the current one.
        if not all([full_name,address,pincode]):
            return {'message':'Fill all details'},400
        if as_int(pincode,minimum=0) is None:
            return {'message':'Pincode must be a number'},400
        if password is not None and not isinstance(password,str):
            return {'message':'Password must be text'},400

        userd=Users.query.get(user_id)
        if userd is None:
            return {'message':'account not found, please log in again'},401
        userd.full_name=full_name
        userd.address=address
        userd.pincode=pincode
        if password:
            userd.password=generate_password_hash(password)
        try:
            db.session.commit()
        except IntegrityError:
            # full_name is unique; taking someone else's name used to be a 500.
            db.session.rollback()
            return {'message':'That name is already registered; add a middle name or initial'},409

        return {'message':'details have been updated'},200
    
    @jwt_required()
    def get(self,role):
        user_id=get_jwt_identity()

        userd=Users.query.get(user_id)
        if userd is None:
            return {'message':'account not found, please log in again'},401
        user_details={'full_name':userd.full_name,'email_id':userd.email_id,'address':userd.address,'pincode':userd.pincode}

        return{"message":"here are the details",'user_details':user_details},200