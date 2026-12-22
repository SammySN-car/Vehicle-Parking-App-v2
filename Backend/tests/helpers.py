def login(client, email, password):
    res = client.post('/', json={'email_id': email, 'password': password})
    assert res.status_code == 200, res.get_json()
    return {'Authorization': f"Bearer {res.get_json()['token']}"}


def register(client, name, email):
    return client.post('/register', json={'full_name': name, 'email_id': email, 'password': 'pw',
                                          'address': 'Street 1', 'pincode': '400001'})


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
