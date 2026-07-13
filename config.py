import os
from dotenv import load_dotenv

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_URI = os.getenv("SQLALCHEMY_URI")
    DEBUG = True