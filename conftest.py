"""Shared pytest setup.

app.py connects to MongoDB as soon as it is imported, and test_app.py starts by
deleting every student. To make sure the tests can never touch the real
database, we swap the MongoDB client for an in-memory fake (mongomock) BEFORE
app.py is imported. This also means CI needs no database to run the tests.
"""
import os

import flask_pymongo
import mongomock

# Set first, so load_dotenv() in app.py will not use the real values from .env
os.environ["MONGO_URI"] = "mongodb://localhost:27017/test_student_db"
os.environ["SECRET_KEY"] = "test-secret-key"


def _fake_mongo_client(uri, *args, **kwargs):
    return mongomock.MongoClient(uri)


flask_pymongo.MongoClient = _fake_mongo_client
