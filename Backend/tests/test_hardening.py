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


def _book_and_release(client, user, lot, plate):
    rid = client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': plate}).get_json()['reservation_id']
    client.post(f'/user/release/{rid}', headers=user, json={})
    return rid


def test_shrinking_a_lot_keeps_booking_history_and_revenue(client, admin):
    lot = make_lot(client, admin, spots=2)
    user = make_user(client)
    rid = _book_and_release(client, user, lot, 'MH01')
    # Remove both bays, including the one that was used.
    for spot in client.get('/admin/home', headers=admin).get_json()['all_lot'][0]['spots']:
        assert client.delete(f"/admin/spot/{spot['id']}", headers=admin).status_code == 200

    history = client.get('/user/home', headers=user).get_json()['released']
    assert [r['id'] for r in history] == [rid]
    assert client.get('/admin/summary', headers=admin).get_json()['summary']['total_revenue'] == 40
    assert client.get('/user/summary', headers=user).get_json()['summary'][0]['spent'] == 40
    assert client.get('/admin/reservations', headers=admin).get_json()['total'] == 1


def test_edit_lot_shrink_removes_the_highest_free_bays_and_keeps_history(client, admin):
    lot = make_lot(client, admin, spots=3)
    user = make_user(client)
    _book_and_release(client, user, lot, 'MH01')
    before = [s['id'] for s in client.get('/admin/home', headers=admin).get_json()['all_lot'][0]['spots']]
    res = client.put(f'/admin/edit_lot/{lot}', headers=admin, json={
        'prime_location_name': 'Central', 'address': 'Main Rd', 'pincode': 400001, 'price': 40,
        'maximum_number_of_spots': 1})
    assert res.status_code == 200
    after = [s['id'] for s in client.get('/admin/home', headers=admin).get_json()['all_lot'][0]['spots']]
    assert after == before[:1]
    assert len(client.get('/user/home', headers=user).get_json()['released']) == 1


def test_admin_summary_counts_each_lot(client, admin):
    lot_a = make_lot(client, admin, spots=2, name='A')
    make_lot(client, admin, spots=3, name='B')
    user = make_user(client)
    client.post(f'/user/book/{lot_a}', headers=user, json={'vehicle_number': 'KA01'})
    summary = client.get('/admin/summary', headers=admin).get_json()['summary']
    assert summary['names'] == ['A', 'B']
    assert summary['occupiedity'] == [1, 0] and summary['availablety'] == [1, 3]
    assert summary['total_available'] == 4 and summary['total_occupied'] == 1


def test_deleting_a_lot_still_removes_its_spots_and_reservations(client, admin):
    lot = make_lot(client, admin, spots=2)
    user = make_user(client)
    _book_and_release(client, user, lot, 'MH01')
    assert client.delete(f'/admin/delete_lot/{lot}', headers=admin).status_code == 200
    with app.app_context():
        left = [db.session.execute(text(f'SELECT COUNT(*) FROM {t}')).scalar()
                for t in ('Parking_spot', 'Reserve_parking_spot')]
    assert left == [0, 0]


def test_email_case_does_not_create_a_second_account(client):
    make_user(client, 'Asha', 'asha@example.com')
    res = client.post('/register', json={'full_name': 'Other', 'email_id': ' ASHA@Example.com ', 'password': 'pw',
                                         'address': 'A', 'pincode': '1'})
    assert res.status_code == 409
    # Signing in with different casing reaches the same account.
    assert client.post('/', json={'email_id': 'Asha@Example.COM', 'password': 'pw'}).status_code == 200


def test_non_text_password_is_rejected_not_a_crash(client):
    make_user(client)
    assert client.post('/', json={'email_id': 'asha@example.com', 'password': 123}).status_code == 401
    res = client.post('/register', json={'full_name': 'N', 'email_id': 'n@example.com', 'password': 123,
                                         'address': 'A', 'pincode': '1'})
    assert res.status_code == 400


def test_renaming_yourself_to_a_taken_name_is_a_conflict(client):
    make_user(client, 'Asha', 'asha@example.com')
    ravi = make_user(client, 'Ravi', 'ravi@example.com')
    res = client.put('/user/edit_profile', headers=ravi, json={'full_name': 'Asha', 'address': 'A', 'pincode': '1'})
    assert res.status_code == 409


def test_admin_location_search_needs_a_term(client, admin):
    make_lot(client, admin, name='None Street')
    res = client.post('/admin/search', headers=admin, json={'search_by': 'prime_location_name'})
    assert res.status_code == 400


def test_daily_reminders_skip_the_admin(client, admin, monkeypatch):
    from Backend.app import mail
    from Backend.tasks.user_task import daily_reminders
    make_lot(client, admin)
    make_user(client)
    sent = []
    monkeypatch.setattr(mail, 'send', lambda msg: sent.extend(msg.recipients))
    result = daily_reminders()
    assert sent == ['asha@example.com']
    assert result['count'] == 1


def test_csv_export_writes_utf8_and_replaces_atomically(client, admin, monkeypatch, tmp_path):
    import csv

    from Backend.models.database import Users
    from Backend.tasks import user_task
    monkeypatch.setattr(user_task, 'EXPORT_DIR', str(tmp_path))
    lot = make_lot(client, admin)
    user = make_user(client)
    _book_and_release(client, user, lot, 'MH01')
    with app.app_context():
        user_id = Users.query.filter_by(email_id='asha@example.com').first().id

    assert user_task.export_csv(user_id)['file_name'] == f'user_{user_id}_export.csv'
    target = tmp_path / f'user_{user_id}_export.csv'
    rows = list(csv.reader(target.open(encoding='utf-8', newline='')))
    assert rows[0][0] == 'Reservation ID' and rows[1][-1] == 'MH01'
    good = target.read_bytes()

    # A failing export must leave the previous file intact and no temp files behind.
    class Boom:
        def __init__(self, f):
            self.f = f

        def writerow(self, row):
            self.f.write('partial')
            raise RuntimeError('disk full')

    monkeypatch.setattr(user_task.csv, 'writer', Boom)
    try:
        user_task.export_csv(user_id)
    except RuntimeError:
        pass
    assert target.read_bytes() == good
    assert sorted(p.name for p in tmp_path.iterdir()) == [target.name]


def test_monthly_report_names_the_most_visited_lot_and_escapes_html(client, admin, monkeypatch):
    from datetime import datetime, timedelta

    from Backend.app import mail
    from Backend.tasks.user_task import monthly_reminders
    rarely = make_lot(client, admin, name='Rarely')
    often = make_lot(client, admin, name='<b>Often</b>')
    user = make_user(client, '<i>Asha</i>', 'asha@example.com')
    for lot, plate in ((rarely, 'A1'), (often, 'B1'), (often, 'B2')):
        _book_and_release(client, user, lot, plate)
    last_month = (datetime.today().replace(day=1) - timedelta(days=1)).strftime('%Y-%m-15 10:00:00')
    with app.app_context():
        db.session.execute(text('UPDATE Reserve_parking_spot SET parking_timestamp=:t'), {'t': last_month})
        db.session.commit()
    sent = []
    monkeypatch.setattr(mail, 'send', sent.append)

    assert monthly_reminders()['count'] == 1
    html = sent[0].html
    assert '&lt;b&gt;Often&lt;/b&gt;' in html and '<b>Often' not in html
    assert '&lt;i&gt;Asha&lt;/i&gt;' in html
    assert 'Total Reservations:</strong> 3' in html
