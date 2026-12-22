from Backend.celery_work import celery
from Backend.utils.db import db
from Backend.models.database import ParkingLot,ReserveParkingSpot,Users
import csv
import logging
import os
import tempfile
from datetime import datetime,date,timedelta
from flask_mail import Message
from markupsafe import escape
from sqlalchemy import func,not_,distinct

log=logging.getLogger(__name__)

EXPORT_DIR=os.path.abspath(os.path.join(os.path.dirname(__file__), '../../exports'))

@celery.task(name="tasks.user_task.daily_reminders")
def daily_reminders():
    from Backend.app import app, mail
    with app.app_context():
        if ParkingLot.query.count()==0:
            return "First add a parking lot to start reminders"
        today=date.today().isoformat()
        booked_today=(db.session.query(distinct(ReserveParkingSpot.user_id))
                      .filter(func.date(ReserveParkingSpot.parking_timestamp)==today))
        # Only customers: the admin account used to get a "book a slot" mail every day.
        use=(db.session.query(Users.id,Users.email_id,Users.full_name)
             .filter(Users.role=='user',not_(Users.id.in_(booked_today))).all())

        for _,email,name in use:
            msg=Message(
                subject="Daily Parking Reminder",
                sender=app.config['MAIL_USERNAME'],
                recipients=[email],
                body=(f"Hi {name},\n\nYou haven't booked a parking slot today. Please book if needed."
                      "\n\nParking app team")
            )
            try:
                mail.send(msg)
            except Exception:
                # One bad address must not stop the rest of the batch.
                log.exception('daily reminder to %s failed', email)
        return {'status':"Daily reminders sent","count":len(use)}

@celery.task(name="tasks.user_task.monthly_reminders")
def monthly_reminders():
    from Backend.app import app, mail
    with app.app_context():
        first_day=datetime.today().replace(day=1)
        last_day=first_day-timedelta(days=1)
        previous_month=last_day.strftime('%Y-%m')
        in_month=func.strftime('%Y-%m',ReserveParkingSpot.parking_timestamp)==previous_month
        use=(db.session.query(ReserveParkingSpot.user_id,Users.email_id,Users.full_name)
             .join(Users,ReserveParkingSpot.user_id==Users.id)
             .filter(in_month).distinct().order_by(ReserveParkingSpot.user_id).all())
        user_list=[{'user_id':user_id,'email_id':email_id,'full_name':full_name} for user_id,email_id,full_name in use]
        if not user_list:
            return 'no reservation last month'
        for user in user_list:
            mine=(ReserveParkingSpot.user_id==user['user_id'],in_month)
            # Most visited first; without the ORDER BY this was simply the lowest lot id.
            lott=(db.session.query(ReserveParkingSpot.lot_id,ParkingLot.prime_location_name,ParkingLot.address,
                                   func.count().label('total'))
                  .join(ParkingLot,ReserveParkingSpot.lot_id==ParkingLot.id)
                  .filter(*mine).group_by(ReserveParkingSpot.lot_id)
                  .order_by(func.count().desc(),ReserveParkingSpot.lot_id).first())
            # Names are user/admin input: escape them before they go into the HTML mail.
            lot={'lot_id':lott[0],'prime_location_name':escape(lott[1]),'address':escape(lott[2]),'total':lott[3]}
            count,cost=(db.session.query(func.count(),func.coalesce(func.sum(ReserveParkingSpot.parking_cost),0))
                        .filter(*mine).one())
            full_name=escape(user['full_name'])
            msg=Message(
                    subject="Monthly Parking Report",
                    sender=app.config['MAIL_USERNAME'],
                    recipients=[user['email_id']],
                    html=f"""
                    <html>
                        <body>
                            <h2 style="color:#2c3e50;">Monthly Parking Report - {previous_month}</h2>
                            <p>Hi <strong>{full_name}</strong>,</p>
                            <p>Here is a summary of your parking activity last month:</p>
                            <ul>
                                <li><strong>Total Reservations:</strong> {count}</li>
                                <li><strong>Total Cost:</strong> ₹{cost}</li>
                                <li><strong>Most Visited Lot:</strong>
                                    {lot['prime_location_name']} {lot['address']}</li>
                                <li><strong>Times Visited:</strong> {lot['total']}</li>
                            </ul>
                            <p style="margin-top:20px;">Thank you for using the Parking App.</p>
                            <p style="color:gray;">- Parking App Team</p>
                        </body>
                    </html>
                """
                )
            try:
                mail.send(msg)
            except Exception:
                log.exception('monthly report to %s failed', user['email_id'])
        return {'status': "Monthly reports sent", "count": len(user_list)}

@celery.task
def export_csv(user_id):
    from Backend.app import app
    with app.app_context():
        reserve=(db.session.query(ReserveParkingSpot.id,ReserveParkingSpot.spot_id,ReserveParkingSpot.lot_id,
                                  ReserveParkingSpot.parking_timestamp,ReserveParkingSpot.leaving_timestamp,
                                  ReserveParkingSpot.parking_cost,ReserveParkingSpot.vehicle_number)
                 .filter(ReserveParkingSpot.user_id==user_id).order_by(ReserveParkingSpot.id).all())
        os.makedirs(EXPORT_DIR,exist_ok=True)

        file_name=f"user_{user_id}_export.csv"
        csv_file=os.path.join(EXPORT_DIR,file_name)

        # Write a temp file and swap it in: a download during the export, or a failed export,
        # used to serve a half-written CSV. UTF-8 so the file is the same on every OS.
        fd,tmp_path=tempfile.mkstemp(dir=EXPORT_DIR,prefix=f'.{file_name}.',suffix='.tmp')
        try:
            with os.fdopen(fd,"w",newline='',encoding='utf-8') as files:
                wri=csv.writer(files)
                wri.writerow(['Reservation ID','Spot ID','Lot ID','Parking Timestamp','Leaving Timestamp',
                              'Cost','Vehicle Number'])
                wri.writerows(reserve)
            os.replace(tmp_path,csv_file)
        except BaseException:
            os.unlink(tmp_path)
            raise
        return {'status':'completed','file_name':file_name}
