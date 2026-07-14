from flask import Blueprint

trekker = Blueprint("trekker", __name__)

from . import routes