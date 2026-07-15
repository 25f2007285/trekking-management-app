from app import create_app, db
from app.models import User
from sqlalchemy import select
from dotenv import load_dotenv
import os

load_dotenv(dotenv_path=".env.example")

app = create_app()
with app.app_context():
    db.create_all()
    admin = db.session.scalar(select(User).where(User.role=="admin"))
    if not admin:
        print("No admin exists! Creating admin from env")
        admin = User(
            username=os.getenv("ADMIN_USERNAME"),
            role="admin",
            name=os.getenv("ADMIN_NAME"),
            status="active"
            )
        admin.set_password(os.getenv("ADMIN_PASSWORD"))
        db.session.add(admin)
        db.session.commit()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port="5000", debug=True)