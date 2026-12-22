import os
import tempfile

import pytest

# Must be set before Backend.app is imported anywhere.
os.environ['PARKING_DB_PATH'] = os.path.join(tempfile.mkdtemp(), 'test.db')

from Backend.app import app  # noqa: E402
from Backend.models.database import ParkingSpot, ReserveParkingSpot  # noqa: E402
from Backend.routes.auth import login_throttle  # noqa: E402
from Backend.tests.helpers import login  # noqa: E402
from Backend.utils.db import db  # noqa: E402


@pytest.fixture()
def client():
    app.config['TESTING'] = True
    login_throttle.reset()
    with app.app_context():
        for table in (ReserveParkingSpot, ParkingSpot):
            table.query.delete()
        db.session.execute(db.text("DELETE FROM Parking_lot"))
        db.session.execute(db.text("DELETE FROM USERS WHERE role='user'"))
        db.session.commit()
    return app.test_client()


@pytest.fixture()
def admin(client):
    return login(client, 'ADMIN@gmail.com', 'admin')
