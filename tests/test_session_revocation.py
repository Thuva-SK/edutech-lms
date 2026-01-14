import pytest
from app import app, db
from models import User


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def create_user(email, password, role="student", is_confirmed=True):
    user = User(
        username=email.split("@")[0],
        email=email,
        role=role,
        is_confirmed=is_confirmed,
        status="active",
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def login(client, email, password):
    res = client.post("/api/login", json={"email": email, "password": password})
    assert res.status_code == 200
    data = res.get_json()
    return data["token"]


def test_revoke_and_logout_flow(client):
    with app.app_context():
        # Create admin and student
        admin = create_user("admin@test.local", "adminpass", role="admin")
        admin.is_confirmed = True
        db.session.commit()

        student = create_user("student@test.local", "studentpass", role="student")
        student.is_confirmed = True
        db.session.commit()

        # Login student and verify access
        student_token = login(client, "student@test.local", "studentpass")
        headers = {"Authorization": f"Bearer {student_token}"}
        res = client.get("/api/student/dashboard", headers=headers)
        assert res.status_code == 200

        # Login admin
        admin_token = login(client, "admin@test.local", "adminpass")
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        # Admin revokes student sessions
        res = client.post(
            f"/api/admin/users/{student.id}/revoke_sessions", headers=admin_headers
        )
        assert res.status_code == 200

        # Old student token should now be rejected
        res = client.get("/api/student/dashboard", headers=headers)
        assert res.status_code == 401

        # Student logs in again to get new token
        new_token = login(client, "student@test.local", "studentpass")
        new_headers = {"Authorization": f"Bearer {new_token}"}
        res = client.get("/api/student/dashboard", headers=new_headers)
        assert res.status_code == 200

        # Student calls logout endpoint to revoke own tokens
        res = client.post("/api/logout", headers=new_headers)
        assert res.status_code == 200

        # Token should now be rejected
        res = client.get("/api/student/dashboard", headers=new_headers)
        assert res.status_code == 401
