"""Imports the Celery class from the celery library. This class provides the necessary functionality for defining and running asynchronous tasks within the application. It establishes the foundation for Celery integration in the backend."""
from celery import Celery
from celery.schedules import crontab
def make_celery():
    """Returns a Celery instance named parking_app. This instance is configured to use redis://localhost:6379/0 as the broker and redis://localhost:6379/1 as the backend. It includes Backend.tasks.user_task for task execution."""
    return Celery('parking_app',broker="redis://localhost:6379/0",backend='redis://localhost:6379/1',include=['Backend.tasks.user_task'])

celery=make_celery()
celery.conf.timezone='Asia/Kolkata'
celery.conf.beat_schedule={
    'daily-reminders-task':{
        'task':'tasks.user_task.daily_reminders',
        'schedule': crontab(hour=19,minute=5)
    },'monthly-summary-task':{
        'task':'tasks.user_task.monthly_reminders',
        'schedule': crontab(minute=0,hour=9,day_of_month=1)
    }       
}


