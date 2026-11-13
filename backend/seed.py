from models import db, User

ADMIN_EMAIL = "admin@emp.com"
ADMIN_PASSWORD = "Admin@123"   # mention this in your README


def create_tables_and_admin(app):
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(role="admin").first():
            admin = User(full_name="System Admin", email=ADMIN_EMAIL, role="admin")
            admin.set_password(ADMIN_PASSWORD)
            db.session.add(admin)
            db.session.commit()
            print("Admin created:", ADMIN_EMAIL)