"""Tests for the Event Management API."""

ALI = {"employee_name": "Ali", "employee_email": "ali@example.com"}
SARA = {"employee_name": "Sara", "employee_email": "sara@example.com"}


def test_create_event(client, auth, event_data):
    """A logged-in user can create an event."""
    response = client.post("/events", json=event_data, headers=auth)
    assert response.status_code == 201
    assert response.json()["title"] == "Python Workshop"


def test_create_requires_login(client, event_data):
    """Creating without a token is rejected."""
    assert client.post("/events", json=event_data).status_code == 401


def test_invalid_event(client, auth, event_data):
    """Blank title and zero capacity are rejected."""
    bad = {**event_data, "title": "  ", "max_capacity": 0}
    assert client.post("/events", json=bad, headers=auth).status_code == 422


def test_list_and_get_event(client, event):
    """Events are public, and unknown IDs give 404."""
    assert len(client.get("/events").json()) == 1
    assert client.get(f"/events/{event['id']}").status_code == 200
    assert client.get("/events/999").status_code == 404


def test_search_and_pagination(client, event):
    """Title, date and skip filters work."""
    assert len(client.get("/events?title=python").json()) == 1
    assert len(client.get("/events?date=2027-01-15").json()) == 1
    assert client.get("/events?title=java").json() == []
    assert client.get("/events?skip=1").json() == []


def test_update_event(client, auth, event, event_data):
    """An event can be updated."""
    changed = {**event_data, "title": "Advanced Python"}
    response = client.put(f"/events/{event['id']}", json=changed, headers=auth)
    assert response.status_code == 200
    assert response.json()["title"] == "Advanced Python"


def test_delete_event(client, auth, event):
    """A deleted event can no longer be found."""
    url = f"/events/{event['id']}"
    assert client.delete(url, headers=auth).status_code == 204
    assert client.get(url).status_code == 404


def test_registration_rules(client, event):
    """Duplicates and extra registrations are rejected."""
    url = f"/events/{event['id']}/registrations"
    assert client.post(url, json=ALI).status_code == 201
    assert client.post(url, json=ALI).status_code == 409  # duplicate
    assert client.post(url, json=SARA).status_code == 409  # event full
    assert len(client.get(url).json()) == 1


def test_register_missing_event(client):
    """Registering for an unknown event gives 404."""
    assert client.post("/events/999/registrations", json=ALI).status_code == 404


def test_invalid_email(client, event):
    """A badly formed email is rejected."""
    bad = {"employee_name": "Ali", "employee_email": "wrong"}
    url = f"/events/{event['id']}/registrations"
    assert client.post(url, json=bad).status_code == 422


def test_cancel_registration(client, event):
    """A registration can be cancelled only once."""
    url = f"/events/{event['id']}/registrations"
    registration_id = client.post(url, json=ALI).json()["id"]
    assert client.delete(f"/registrations/{registration_id}").status_code == 204
    assert client.delete(f"/registrations/{registration_id}").status_code == 404


def test_wrong_password(client, auth):
    """Login fails with a wrong password."""
    wrong = {"username": "tester", "password": "wrongpass"}
    assert client.post("/login", data=wrong).status_code == 401