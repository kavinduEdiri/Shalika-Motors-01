from flask import Blueprint, render_template
from flask_login import login_required
from datetime import datetime

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@login_required
def index():
    from app import mongo
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    stats = {
        'store_items': mongo.db.store_items.count_documents({}),
        'low_stock': mongo.db.store_items.count_documents({'$expr': {'$lte': ['$qty', '$reorder_level']}}),
        'repair_queue': mongo.db.repairs.count_documents({'status': {'$in': ['pending', 'in_progress']}}),
        'service_queue': mongo.db.services.count_documents({'status': {'$in': ['pending', 'in_progress']}}),
        'ev_queue': mongo.db.ev_sessions.count_documents({'status': {'$in': ['pending', 'charging']}}),
        'today_revenue': 0,
        'employees': mongo.db.employees.count_documents({'active': True}),
    }

    for source in ['store_bills', 'repair_bills', 'service_bills', 'ev_bills']:
        result = list(mongo.db[source].aggregate([
            {'$match': {'created_at': {'$gte': today}}},
            {'$group': {'_id': None, 'total': {'$sum': '$total_amount'}}}
        ]))
        if result:
            stats['today_revenue'] += result[0].get('total', 0)

    return render_template('dashboard/index.html', stats=stats, now=datetime.now())
