"""Regression tests for concurrency, data-loss and edge-case bugs."""
from sqlalchemy import text

from Backend.app import app
from Backend.routes import user_lot
from Backend.tests.helpers import make_lot, make_user
from Backend.utils.db import db


def _take_spot_elsewhere(spot_id):
    """What a concurrent request does: mark the spot taken on another connection."""
    with db.engine.begin() as conn:
        conn.execute(text("UPDATE Parking_spot SET status='O' WHERE id=:id"), {'id': spot_id})


def test_booking_does_not_hand_out_a_spot_taken_by_a_concurrent_request(client, admin, monkeypatch):
    lot = make_lot(client, admin, spots=2)
    user = make_user(client)
    original = user_lot._first_free_spot
    stolen = []

    def stale_read(lot_id):
        spot = original(lot_id)
        if not stolen:
            # Another request books this spot between our read and our write.
            stolen.append(spot.id)
            _take_spot_elsewhere(spot.id)
        return spot

    monkeypatch.setattr(user_lot, '_first_free_spot', stale_read)
    res = client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': 'MH01'})
    assert res.status_code == 201
    assert res.get_json()['spot_id'] != stolen[0]


def test_booking_reports_full_when_every_spot_is_taken_concurrently(client, admin, monkeypatch):
    lot = make_lot(client, admin, spots=1)
    user = make_user(client)
    original = user_lot._first_free_spot

    def stale_read(lot_id):
        spot = original(lot_id)
        if spot is not None:
            _take_spot_elsewhere(spot.id)
        return spot

    monkeypatch.setattr(user_lot, '_first_free_spot', stale_read)
    assert client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': 'MH01'}).status_code == 409


def test_concurrent_second_release_does_not_rewrite_the_bill(client, admin, monkeypatch):
    lot = make_lot(client, admin, spots=1)
    user = make_user(client)
    rid = client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': 'MH01'}).get_json()['reservation_id']
    original = user_lot._own_reservation

    def released_meanwhile(reservation_id):
        reservation, error = original(reservation_id)
        with db.engine.begin() as conn:
            conn.execute(text("UPDATE Reserve_parking_spot SET leaving_timestamp='2020-01-01 00:00:00', "
                              "parking_cost=7 WHERE id=:id"), {'id': reservation_id})
        return reservation, error

    monkeypatch.setattr(user_lot, '_own_reservation', released_meanwhile)
    assert client.post(f'/user/release/{rid}', headers=user, json={}).status_code == 409
    with app.app_context():
        cost = db.session.execute(text('SELECT parking_cost FROM Reserve_parking_spot WHERE id=:id'),
                                  {'id': rid}).scalar()
    assert cost == 7


def test_a_vehicle_cannot_be_parked_twice_at_once(client, admin):
    lot = make_lot(client, admin, spots=2)
    user = make_user(client)
    first = client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': 'mh01'})
    assert first.status_code == 201
    assert client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': 'MH01 '}).status_code == 409
    client.post(f"/user/release/{first.get_json()['reservation_id']}", headers=user, json={})
    assert client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': 'MH01'}).status_code == 201
