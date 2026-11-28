from app.repositories.quote_repository import count_dashboard, recent_quotes

def get_dashboard_data():
    return count_dashboard(), recent_quotes(8)
