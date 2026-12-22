from flask import Flask
from flask_cors import CORS
from flask_restful import Api
from flask_jwt_extended import JWTManager
from flask_mail import Mail
from Backend.utils.db import db
from dotenv import load_dotenv
load_dotenv()
import datetime
import os
from werkzeug.security import generate_password_hash


app=Flask(__name__)
cors_origins=[o.strip() for o in os.getenv('CORS_ORIGINS', 'http://localhost:5173').split(',') if o.strip()]
CORS(app, resources={r"/*": {"origins": cors_origins}}, supports_credentials=True)
app.config['MAIL_SERVER']=os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT']=int(os.getenv('MAIL_PORT', 465))
app.config['MAIL_USERNAME']=os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD']=os.getenv('MAIL_PASSWORD')
app.config['MAIL_USE_TLS']=os.getenv('MAIL_USE_TLS', 'False').lower() == 'true'
app.config['MAIL_USE_SSL']=os.getenv('MAIL_USE_SSL', 'True').lower() == 'true'

mail=Mail(app)

app.config['JWT_SECRET_KEY']=os.getenv('JWT_SECRET_KEY', 'dev-only-change-me')
app.config['JWT_TOKEN_LOCATION'] = ['headers']
app.config['JWT_HEADER_NAME'] = 'Authorization'
app.config['JWT_HEADER_TYPE'] = 'Bearer'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = datetime.timedelta(hours=float(os.getenv('JWT_EXPIRES_HOURS', 24)))
jwt=JWTManager(app)

# PARKING_DB_PATH lets tests use a throwaway database.
db_path = os.getenv('PARKING_DB_PATH') or os.path.join(os.path.dirname(__file__), 'data', 'parking.db')
os.makedirs(os.path.dirname(db_path), exist_ok=True)

app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
db.init_app(app)

from Backend.models.database import Users

with app.app_context():
    db.create_all()
    # create_all skips tables that already exist, so indexes added later need this.
    for table in db.metadata.sorted_tables:
        for index in table.indexes:
            index.create(db.engine, checkfirst=True)
    if not Users.query.filter_by(role='admin').first():
        adm=Users(
            full_name='ADMIN',
            email_id=os.getenv('ADMIN_EMAIL', 'ADMIN@gmail.com'),
            password=generate_password_hash(os.getenv('ADMIN_PASSWORD', 'admin')),
            address="ADMINS HOME",
            pincode='000000',
            role='admin'
        )
        db.session.add(adm)
        db.session.commit()
        print("Admin user created")
from Backend.routes.auth import Register,Login
from Backend.routes.admin_lot import AddLot,EditLot,DeleteLot,ViewLots
from Backend.routes.admin_search import AdminSearch
from Backend.routes.admin_user import AdminUser
from Backend.routes.edit_profile import EditProfile
from Backend.routes.admin_spot import AdminSpot
from Backend.routes.admin_summary import AdminSummary
from Backend.routes.user_info_search import UserInfoSearch
from Backend.routes.user_lot import UserLotBook,UserReleaseBook
from Backend.routes.user_summary import UserSummary
from Backend.routes.csv_export import CSVExport,CSVDownload
from Backend.routes.admin_reservations import AdminReservations
from Backend.routes.health import Health

api=Api(app)

api.add_resource(Register,'/register')
api.add_resource(Login,'/')
api.add_resource(AddLot,'/admin/add_lot')
api.add_resource(EditLot,'/admin/edit_lot/<int:lot_id>')
api.add_resource(DeleteLot,'/admin/delete_lot/<int:lot_id>')
api.add_resource(ViewLots,'/admin/home')
api.add_resource(AdminSearch,'/admin/search')
api.add_resource(AdminUser,'/admin/users')
api.add_resource(EditProfile,'/<string:role>/edit_profile')
api.add_resource(AdminSpot,'/admin/spot/<int:spot_id>')
api.add_resource(AdminSummary,'/admin/summary')
api.add_resource(UserInfoSearch,'/user/home')
api.add_resource(UserSummary,'/user/summary')
api.add_resource(UserLotBook,'/user/book/<int:lot_id>')
api.add_resource(UserReleaseBook,'/user/release/<int:reservation_id>')
api.add_resource(CSVExport,'/user/export_csv')
api.add_resource(CSVDownload,'/user/export_csv/<string:file_name>')
api.add_resource(AdminReservations,'/admin/reservations')
api.add_resource(Health,'/health')

if __name__=='__main__':
    app.run(debug=True,port=5000)

