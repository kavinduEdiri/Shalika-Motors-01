from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from functools import wraps
from datetime import datetime, timedelta

revenue_bp = Blueprint('revenue', __name__, url_prefix='/revenue')

def super_admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_super_admin():
            flash('Access denied. Super Admin only.', 'error')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated

def get_revenue_data(mongo, start_date, end_date):
    sources = {
        'store': mongo.db.store_bills,
        'repair': mongo.db.repair_bills,
        'service': mongo.db.service_bills,
        'ev': mongo.db.ev_bills,
    }
    result = {}
    total = 0
    for name, collection in sources.items():
        pipeline = [
            {'$match': {'created_at': {'$gte': start_date, '$lte': end_date}}},
            {'$group': {'_id': None, 'total': {'$sum': '$total_amount'}, 'count': {'$sum': 1}}}
        ]
        agg = list(collection.aggregate(pipeline))
        amount = agg[0]['total'] if agg else 0
        count = agg[0]['count'] if agg else 0
        result[name] = {'amount': amount, 'count': count}
        total += amount
    result['total'] = total
    return result

@revenue_bp.route('/')
@login_required
@super_admin_required
def index():
    from app import mongo
    filter_type = request.args.get('filter', 'today')
    now = datetime.now()

    if filter_type == 'today':
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
        label = 'Today'
    elif filter_type == 'month':
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end = now
        label = now.strftime('%B %Y')
    elif filter_type == 'custom':
        start_str = request.args.get('start', now.strftime('%Y-%m-%d'))
        end_str = request.args.get('end', now.strftime('%Y-%m-%d'))
        start = datetime.strptime(start_str, '%Y-%m-%d')
        end = datetime.strptime(end_str, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        label = f'{start_str} to {end_str}'
    else:
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
        label = 'Today'

    revenue = get_revenue_data(mongo, start, end)

    daily_data = []
    for i in range(29, -1, -1):
        day = now - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day.replace(hour=23, minute=59, second=59)
        day_rev = get_revenue_data(mongo, day_start, day_end)
        daily_data.append({
            'date': day.strftime('%d %b'),
            'total': day_rev['total'],
            'store': day_rev['store']['amount'],
            'repair': day_rev['repair']['amount'],
            'service': day_rev['service']['amount'],
            'ev': day_rev['ev']['amount'],
        })

    sorted_days = sorted(daily_data, key=lambda x: x['total'], reverse=True)
    peak_days = sorted_days[:5]
    low_days = sorted_days[-5:][::-1]

    return render_template('revenue/index.html',
        revenue=revenue, label=label, filter_type=filter_type,
        daily_data=daily_data, peak_days=peak_days, low_days=low_days,
        start=start.strftime('%Y-%m-%d'), end=end.strftime('%Y-%m-%d'))
