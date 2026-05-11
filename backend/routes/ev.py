from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime

ev_bp = Blueprint('ev', __name__, url_prefix='/ev')

@ev_bp.route('/')
@login_required
def index():
    from app import mongo
    queue = list(mongo.db.ev_sessions.find({'status': {'$in': ['pending', 'charging']}}).sort('created_at', 1))
    completed = list(mongo.db.ev_sessions.find({'status': 'completed'}).sort('created_at', -1).limit(10))
    prices = list(mongo.db.ev_prices.find())
    return render_template('ev/index.html', queue=queue, completed=completed, prices=prices)

@ev_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_vehicle():
    from app import mongo
    prices = list(mongo.db.ev_prices.find())
    if request.method == 'POST':
        vehicle_type = request.form.get('vehicle_type')
        price_data = mongo.db.ev_prices.find_one({'vehicle_type': vehicle_type})
        session = {
            'vehicle_no': request.form.get('vehicle_no'),
            'vehicle_type': vehicle_type,
            'owner_name': request.form.get('owner_name'),
            'owner_phone': request.form.get('owner_phone'),
            'units_requested': float(request.form.get('units_requested', 0)),
            'price_per_unit': price_data['price_per_unit'] if price_data else 0,
            'status': 'pending',
            'created_at': datetime.now()
        }
        session['estimated_cost'] = session['units_requested'] * session['price_per_unit']
        mongo.db.ev_sessions.insert_one(session)
        flash('EV vehicle added to charging queue!', 'success')
        return redirect(url_for('ev.index'))
    return render_template('ev/add_vehicle.html', prices=prices)

@ev_bp.route('/update/<session_id>', methods=['POST'])
@login_required
def update_status(session_id):
    from app import mongo
    status = request.form.get('status')
    mongo.db.ev_sessions.update_one({'_id': ObjectId(session_id)}, {'$set': {'status': status, 'updated_at': datetime.now()}})
    return redirect(url_for('ev.index'))

@ev_bp.route('/bill/<session_id>', methods=['GET', 'POST'])
@login_required
def generate_bill(session_id):
    from app import mongo
    session = mongo.db.ev_sessions.find_one({'_id': ObjectId(session_id)})
    if request.method == 'POST':
        actual_units = float(request.form.get('actual_units', session.get('units_requested', 0)))
        total = actual_units * session['price_per_unit']
        mongo.db.ev_sessions.update_one({'_id': ObjectId(session_id)}, {'$set': {
            'actual_units': actual_units, 'total_amount': total,
            'status': 'completed', 'completed_at': datetime.now()
        }})
        bill = {
            'session_id': session_id,
            'vehicle_no': session['vehicle_no'],
            'owner_name': session['owner_name'],
            'vehicle_type': session['vehicle_type'],
            'actual_units': actual_units,
            'price_per_unit': session['price_per_unit'],
            'total_amount': total,
            'created_at': datetime.now(),
            'source': 'ev'
        }
        mongo.db.ev_bills.insert_one(bill)
        flash(f'Bill generated! Total: Rs. {total:,.2f}', 'success')
        return redirect(url_for('ev.index'))
    return render_template('ev/bill.html', session=session)

@ev_bp.route('/prices', methods=['GET', 'POST'])
@login_required
def manage_prices():
    from app import mongo
    if request.method == 'POST':
        price = {
            'vehicle_type': request.form.get('vehicle_type'),
            'price_per_unit': float(request.form.get('price_per_unit', 0)),
            'unit': 'kWh'
        }
        mongo.db.ev_prices.insert_one(price)
        flash('Charging price added!', 'success')
    prices = list(mongo.db.ev_prices.find())
    return render_template('ev/prices.html', prices=prices)

@ev_bp.route('/prices/delete/<price_id>')
@login_required
def delete_price(price_id):
    from app import mongo
    mongo.db.ev_prices.delete_one({'_id': ObjectId(price_id)})
    flash('Price deleted!', 'success')
    return redirect(url_for('ev.manage_prices'))

@ev_bp.route('/api/price/<vehicle_type>')
@login_required
def get_price(vehicle_type):
    from app import mongo
    price = mongo.db.ev_prices.find_one({'vehicle_type': vehicle_type})
    if price:
        return jsonify({'price_per_unit': price['price_per_unit']})
    return jsonify({'price_per_unit': 0})
