"""API regression tests. Run from the repository root: python -m pytest Backend/tests"""
import os
import tempfile

import pytest

_DB_DIR = tempfile.mkdtemp()
os.environ['PARKING_DB_PATH'] = os.path.join(_DB_DIR, 'test.db')

from Backend.app import app  # noqa: E402  (needs the env var first)
from Backend.models.database import ParkingSpot, ReserveParkingSpot  # noqa: E402
from Backend.utils.db import db  # noqa: E402


@pytest.fixture()
def client():
    app.config['TESTING'] = True
    with app.app_context():
        for table in (ReserveParkingSpot, ParkingSpot):
            table.query.delete()
        db.session.execute(db.text("DELETE FROM Parking_lot"))
        db.session.execute(db.text("DELETE FROM USERS WHERE role='user'"))
        db.session.commit()
    return app.test_client()


def login(client, email, password):
    res = client.post('/', json={'email_id': email, 'password': password})
    assert res.status_code == 200, res.get_json()
    return {'Authorization': f"Bearer {res.get_json()['token']}"}


def register(client, name, email):
    return client.post('/register', json={'full_name': name, 'email_id': email, 'password': 'pw',
                                          'address': 'Street 1', 'pincode': '400001'})


@pytest.fixture()
def admin(client):
    return login(client, 'ADMIN@gmail.com', 'admin')


def make_lot(client, admin, spots=2, name='Central'):
    res = client.post('/admin/add_lot', headers=admin, json={
        'prime_location_name': name, 'address': 'Main Rd', 'pincode': 400001,
        'price': 40, 'maximum_number_of_spots': spots})
    assert res.status_code == 201
    lots = client.get('/admin/home', headers=admin).get_json()['all_lot']
    return [lot for lot in lots if lot['prime_location_name'] == name][0]['id']


def make_user(client, name='Asha', email='asha@example.com'):
    assert register(client, name, email).status_code == 201
    return login(client, email, 'pw')


def test_booking_picks_a_free_spot_in_the_lot_even_if_the_client_sends_another(client, admin):
    lot_a = make_lot(client, admin, spots=1, name='A')
    lot_b = make_lot(client, admin, spots=1, name='B')
    user = make_user(client)
    with app.app_context():
        spot_in_b = ParkingSpot.query.filter_by(lot_id=lot_b).first().id
    res = client.post(f'/user/book/{lot_a}', headers=user, json={'id': spot_in_b, 'vehicle_number': 'mh01ab1234'})
    assert res.status_code == 201
    with app.app_context():
        reservation = ReserveParkingSpot.query.get(res.get_json()['reservation_id'])
        assert reservation.lot_id == lot_a
        assert ParkingSpot.query.get(reservation.spot_id).lot_id == lot_a
        assert reservation.vehicle_number == 'MH01AB1234'
    # The lot is now full.
    assert client.post(f'/user/book/{lot_a}', headers=user, json={'vehicle_number': 'X'}).status_code == 409


def test_a_user_cannot_read_or_release_someone_elses_reservation(client, admin):
    lot = make_lot(client, admin)
    owner = make_user(client)
    other = make_user(client, 'Ravi', 'ravi@example.com')
    rid = client.post(f'/user/book/{lot}', headers=owner, json={'vehicle_number': 'KA05'}).get_json()['reservation_id']
    assert client.get(f'/user/release/{rid}', headers=other).status_code == 404
    assert client.post(f'/user/release/{rid}', headers=other, json={}).status_code == 404
    assert client.post(f'/user/release/{rid}', headers=owner, json={}).status_code == 200
    # Releasing twice is refused instead of recomputing the bill.
    assert client.post(f'/user/release/{rid}', headers=owner, json={}).status_code == 409


def test_user_summary_is_per_user(client, admin):
    lot = make_lot(client, admin)
    first = make_user(client)
    second = make_user(client, 'Ravi', 'ravi@example.com')
    rid = client.post(f'/user/book/{lot}', headers=first, json={'vehicle_number': 'KA05'}).get_json()['reservation_id']
    client.post(f'/user/release/{rid}', headers=first, json={})
    assert len(client.get('/user/summary', headers=first).get_json()['summary']) == 1
    assert client.get('/user/summary', headers=second).get_json()['summary'] == []


def test_admin_summary_with_no_lots_is_empty_not_an_error(client, admin):
    res = client.get('/admin/summary', headers=admin)
    assert res.status_code == 200
    assert res.get_json()['summary']['loty'] == []


def test_spot_view_shows_the_open_reservation_and_delete_updates_capacity(client, admin):
    lot = make_lot(client, admin, spots=2)
    user = make_user(client)
    first = client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': 'OLD1'}).get_json()
    client.post(f"/user/release/{first['reservation_id']}", headers=user, json={})
    second = client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': 'NEW2'}).get_json()
    assert second['spot_id'] == first['spot_id']
    spot = client.get(f"/admin/spot/{second['spot_id']}", headers=admin).get_json()['spots']
    assert spot['occupied']['vehicle_number'] == 'NEW2'

    lots = client.get('/admin/home', headers=admin).get_json()['all_lot']
    free = [s['id'] for s in lots[0]['spots'] if s['status'] == 'A'][0]
    assert client.delete(f'/admin/spot/{free}', headers=admin).status_code == 200
    lot_row = client.get('/admin/home', headers=admin).get_json()['all_lot'][0]
    assert lot_row['maximum_number_of_spots'] == len(lot_row['spots']) == 1


def test_profile_update_keeps_the_password_when_left_empty(client):
    user = make_user(client)
    res = client.put('/user/edit_profile', headers=user,
                     json={'full_name': 'Asha K', 'address': 'New St', 'pincode': '400002', 'password': ''})
    assert res.status_code == 200
    login(client, 'asha@example.com', 'pw')


def test_duplicate_name_is_a_clear_conflict(client):
    make_user(client)
    res = register(client, 'Asha', 'asha2@example.com')
    assert res.status_code == 409


def test_missing_lot_is_404(client, admin):
    assert client.get('/admin/edit_lot/999', headers=admin).status_code == 404
    assert client.delete('/admin/delete_lot/999', headers=admin).status_code == 404
