import os
os.environ["SECRET_KEY"]="test-secret"
os.environ["OWNER_USERNAME"]="owner"
os.environ["OWNER_PASSWORD"]="test-password"
from app import app, db

def test_homepage():
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with app.app_context():
        db.drop_all()
        db.create_all()
    response=app.test_client().get("/")
    assert response.status_code == 200
    assert b"Villappally" in response.data
