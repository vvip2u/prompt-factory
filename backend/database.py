from mongoengine import connect, disconnect
import os

def db_connect():
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/prompt_db")
    connect(host=uri)

def db_disconnect():
    disconnect()
