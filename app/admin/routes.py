from . import admin

@admin.route("/dashboard")
def admin_dashboard():
    return "<html>Hi</html>"