"""Tests for health, validation, login throttling, paging and the reservations list."""
import pytest

from Backend.app import app
from Backend.routes.auth import login_throttle
from Backend.tests.helpers import login, make_lot, make_user, register
from Backend.utils.db import db


def test_health_reports_database_ok(client):
    res = client.get('/health')
    assert res.status_code == 200
    body = res.get_json()
    assert body['status'] == 'ok' and body['database'] == 'ok'
    assert body['cache'] in ('ok', 'unavailable')


def test_indexes_exist_on_hot_columns(client):
    with app.app_context():
        names = {row[0] for row in db.session.execute(db.text("SELECT name FROM sqlite_master WHERE type='index'"))}
    assert {'ix_spot_lot_status', 'ix_reservation_user', 'ix_reservation_spot_open', 'ix_reservation_lot'} <= names


def test_missing_or_non_json_body_is_400_not_500(client, admin):
    assert client.post('/', data='nope', content_type='text/plain').status_code == 400
    assert client.post('/register').status_code == 400
    assert client.post('/admin/add_lot', headers=admin, data='x', content_type='text/plain').status_code == 400
    assert client.post('/admin/search', headers=admin).status_code == 400


@pytest.mark.parametrize('field,value', [('price', 'abc'), ('price', -5), ('maximum_number_of_spots', 'ten'),
                                         ('maximum_number_of_spots', 2.5), ('pincode', 'x1')])
def test_lot_numbers_are_validated(client, admin, field, value):
    body = {'prime_location_name': 'P', 'address': 'A', 'pincode': 400001, 'price': 10, 'maximum_number_of_spots': 2}
    body[field] = value
    res = client.post('/admin/add_lot', headers=admin, json=body)
    assert res.status_code == 400
    assert field in res.get_json()['message']


def test_numeric_strings_are_still_accepted_for_lots(client, admin):
    res = client.post('/admin/add_lot', headers=admin, json={
        'prime_location_name': 'S', 'address': 'A', 'pincode': '400001', 'price': '30', 'maximum_number_of_spots': '3'})
    assert res.status_code == 201
    lot = client.get('/admin/home', headers=admin).get_json()['all_lot'][0]
    assert lot['price'] == 30 and len(lot['spots']) == 3


def test_edit_lot_refusal_does_not_leave_half_applied_changes(client, admin):
    lot = make_lot(client, admin, spots=1, name='Edit')
    user = make_user(client)
    client.post(f'/user/book/{lot}', headers=user, json={'vehicle_number': 'AB1'})
    res = client.put(f'/admin/edit_lot/{lot}', headers=admin, json={
        'prime_location_name': 'Renamed', 'address': 'A', 'pincode': 1, 'price': 99, 'maximum_number_of_spots': 1})
    assert res.status_code == 200
    # Shrinking below the taken spots is refused and nothing changes.
    make_lot(client, admin, spots=2, name='Busy')
    all_lots = client.get('/admin/home', headers=admin).get_json()['all_lot']
    busy = [x for x in all_lots if x['prime_location_name'] == 'Busy'][0]
    client.post(f"/user/book/{busy['id']}", headers=user, json={'vehicle_number': 'AB2'})
    client.post(f"/user/book/{busy['id']}", headers=user, json={'vehicle_number': 'AB3'})
    res = client.put(f"/admin/edit_lot/{busy['id']}", headers=admin, json={
        'prime_location_name': 'Shrunk', 'address': 'A', 'pincode': 1, 'price': 1, 'maximum_number_of_spots': 1})
    assert res.status_code == 409
    details = client.get(f"/admin/edit_lot/{busy['id']}", headers=admin).get_json()['lot_details']
    assert details['prime_location_name'] == 'Busy' and details['maximum_number_of_spots'] == 2


def test_register_validates_email_and_pincode(client):
    bad_email = client.post('/register', json={'full_name': 'Z', 'email_id': 'not-an-email', 'password': 'pw',
                                               'address': 'A', 'pincode': '400001'})
    assert bad_email.status_code == 400
    bad_pin = client.post('/register', json={'full_name': 'Z', 'email_id': 'z@example.com', 'password': 'pw',
                                             'address': 'A', 'pincode': 'abc'})
    assert bad_pin.status_code == 400


def test_login_is_throttled_after_repeated_failures(client):
    make_user(client)
    for _ in range(login_throttle.max_failures):
        assert client.post('/', json={'email_id': 'asha@example.com', 'password': 'wrong'}).status_code == 401
    res = client.post('/', json={'email_id': 'asha@example.com', 'password': 'pw'})
    assert res.status_code == 429
    assert int(res.headers['Retry-After']) > 0
    # Other accounts are not affected.
    login(client, 'ADMIN@gmail.com', 'admin')


def test_successful_login_clears_earlier_failures(client):
    make_user(client)
    for _ in range(login_throttle.max_failures - 1):
        client.post('/', json={'email_id': 'asha@example.com', 'password': 'wrong'})
    login(client, 'asha@example.com', 'pw')
    for _ in range(login_throttle.max_failures - 1):
        client.post('/', json={'email_id': 'asha@example.com', 'password': 'wrong'})
    login(client, 'asha@example.com', 'pw')


def test_admin_users_keeps_full_list_by_default_and_supports_search_and_paging(client, admin):
    for i in range(3):
        assert register(client, f'User {i}', f'user{i}@example.com').status_code == 201
    everyone = client.get('/admin/users', headers=admin).get_json()
    assert len(everyone['users']) == everyone['total'] == 3
    page = client.get('/admin/users?page=2&per_page=2', headers=admin).get_json()
    assert [u['email_id'] for u in page['users']] == ['user2@example.com'] and page['total'] == 3
    found = client.get('/admin/users?q=USER1', headers=admin).get_json()
    assert [u['email_id'] for u in found['users']] == ['user1@example.com']
    assert client.get('/admin/users?page=0', headers=admin).status_code == 400


def test_admin_reservations_lists_and_filters(client, admin):
    lot_a = make_lot(client, admin, spots=2, name='A')
    lot_b = make_lot(client, admin, spots=1, name='B')
    user = make_user(client)
    first = client.post(f'/user/book/{lot_a}', headers=user, json={'vehicle_number': 'MH01'}).get_json()
    client.post(f"/user/release/{first['reservation_id']}", headers=user, json={})
    client.post(f'/user/book/{lot_b}', headers=user, json={'vehicle_number': 'KA02'})

    everything = client.get('/admin/reservations', headers=admin).get_json()
    assert everything['total'] == 2
    newest = everything['reservations'][0]
    assert newest['vehicle_number'] == 'KA02' and newest['prime_location_name'] == 'B'
    assert newest['email_id'] == 'asha@example.com'

    active = client.get('/admin/reservations?status=active', headers=admin).get_json()['reservations']
    assert [r['vehicle_number'] for r in active] == ['KA02']
    released = client.get(f'/admin/reservations?status=released&lot_id={lot_a}',
                          headers=admin).get_json()['reservations']
    assert released[0]['parking_cost'] == 40
    assert client.get('/admin/reservations?vehicle=ka', headers=admin).get_json()['total'] == 1
    assert client.get('/admin/reservations?status=bogus', headers=admin).status_code == 400
    assert client.get('/admin/reservations?lot_id=x', headers=admin).status_code == 400


def test_admin_reservations_is_admin_only(client):
    user = make_user(client)
    assert client.get('/admin/reservations', headers=user).status_code == 403
    assert client.get('/admin/reservations').status_code == 401
