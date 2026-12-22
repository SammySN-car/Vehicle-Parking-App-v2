from flask import request
from flask_restful import Resource
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from Backend.utils.db import db
from Backend.utils.http import page_args,paginate
from Backend.utils.jwt_utils import admin_required
from Backend.models.database import Users

class AdminUser(Resource):
    @jwt_required()
    @admin_required
    def get(self):
        """Non-admin users. Optional ?q= (name/email substring), ?page= and ?per_page=."""
        paging=page_args()
        if paging is None:
            return {'message':'page and per_page must be positive whole numbers'},400
        query=db.session.query(Users.id,Users.email_id,Users.full_name,Users.address,Users.pincode).filter(Users.role!='admin')
        q=(request.args.get('q') or '').strip()
        if q:
            query=query.filter(or_(Users.full_name.ilike(f'%{q}%'),Users.email_id.ilike(f'%{q}%')))
        rows,total=paginate(query.order_by(Users.id),*paging)
        users=[{'id':user.id,'email_id':user.email_id,'full_name':user.full_name,'address':user.address,
                'pincode':user.pincode} for user in rows]
        return {"message":"Here are the details","users":users,"total":total,"page":paging[0],"per_page":paging[1]},200
