from Backend.utils.db import db
from flask import request
from flask_restful import Resource
from werkzeug.security import generate_password_hash,check_password_hash
import os
import re
from flask_jwt_extended import create_access_token
from Backend.models.database import Users
from Backend.utils.http import json_body,as_int
from Backend.utils.rate_limit import FailureThrottle
from sqlalchemy.exc import IntegrityError

EMAIL_RE=re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')

login_throttle=FailureThrottle(
    max_failures=int(os.getenv('LOGIN_MAX_FAILURES', 5)),
    window_seconds=int(os.getenv('LOGIN_WINDOW_SECONDS', 300)),
)

class Register(Resource):
    def post(self):
        data=json_body()
        full_name=data.get('full_name')
        email_id=data.get('email_id')
        password=data.get('password')
        address=data.get('address')
        pincode=data.get('pincode')

        if not all([full_name,email_id,password,address,pincode]):
            return {'message':'Require all details'},400
        if not EMAIL_RE.match(str(email_id)):
            return {'message':'Enter a valid email address'},400
        if as_int(pincode,minimum=0) is None:
            return {'message':'Pincode must be a number'},400

        userd=Users.query.filter_by(email_id=email_id).first()
        if userd:
            return {"message":'User already exist'},409
        
        hashed_password=generate_password_hash(password)
        uses=Users(
            full_name=full_name,email_id=email_id,password=hashed_password,address=address,pincode=pincode
        )
        db.session.add(uses)
        try:
            db.session.commit()
        except IntegrityError:
            # full_name is unique in the schema; report it instead of a 500.
            db.session.rollback()
            return {'message':'That name is already registered; add a middle name or initial'},409

        return {'message':'registered successfully'},201
    
class Login(Resource):
    def post(self):
        data=json_body()
        email_id=data.get('email_id')
        password=data.get('password')

        if not all([email_id,password]):
            return {'message':'require all details'},400

        throttle_key=(request.remote_addr,str(email_id).lower())
        wait=login_throttle.retry_after(throttle_key)
        if wait:
            return {'message':'Too many failed sign-in attempts, try again later','retry_after':wait},429,{'Retry-After':str(wait)}

        user=Users.query.filter_by(email_id=email_id).first()
        if not user or not check_password_hash(user.password,password):
            login_throttle.fail(throttle_key)
            return {"message":'wrong details'},401

        login_throttle.reset(throttle_key)
        access_token=create_access_token(identity=str(user.id))

        return {'message':'logged in','token':access_token,'role':user.role,'id':user.id},200
    
