from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime

repair_bp = Blueprint('repair', __name__, url_prefix='/repair')

@repair_bp.route('/')
@login_required
def index():
    from app import mongo
    queue = list(mongo.db.repairs.find({'status': {'$in': ['pending', 'in_progress']}}).sort('created_at', 1))
    completed = list(mongo.db.repairs.find({'status': 'completed'}).sort('created_at', -1).limit(10))
    mechanics = list(mongo.db.employees.find({'active': True}))
    return render_template('repair/index.html', queue=queue, completed=completed, mechanics=mechanics)

@repair_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_vehicle():
    from app import mongo
    mechanics = list(mongo.db.employees.find({'active': True}))
    if request.method == 'POST':
        repair = {
            'vehicle_no': request.form.get('vehicle_no'),
            'vehicle_type': request.form.get('vehicle_type'),
            'owner_name': request.form.get('owner_name'),
            'owner_phone': request.form.get('owner_phone'),
            'issue_description': request.form.get('issue_description'),
            'mechanic': request.form.get('mechanic'),
            'status': 'pending',
            'store_items_used': [],
            'service_charge': 0,
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }
        mongo.db.repairs.insert_one(repair)
        flash('Vehicle added to repair queue!', 'success')
        return redirect(url_for('repair.index'))
    return render_template('repair/add_vehicle.html', mechanics=mechanics)

@repair_bp.route('/update/<repair_id>', methods=['POST'])
@login_required
def update_status(repair_id):
    from app import mongo
    status = request.form.get('status')
    mongo.db.repairs.update_one({'_id': ObjectId(repair_id)}, {'$set': {'status': status, 'updated_at': datetime.now()}})
    flash('Status updated!', 'success')
    return redirect(url_for('repair.index'))

@repair_bp.route('/add-items/<repair_id>', methods=['POST'])
@login_required
def add_items(repair_id):
    from app import mongo
    item_id = request.form.get('item_id')
    qty = int(request.form.get('qty', 1))
    item = mongo.db.store_items.find_one({'_id': ObjectId(item_id)})
    if item and item['qty'] >= qty:
        mongo.db.store_items.update_one({'_id': ObjectId(item_id)}, {'$inc': {'qty': -qty}})
        mongo.db.repairs.update_one({'_id': ObjectId(repair_id)}, {'$push': {'store_items_used': {
            'item_id': item_id, 'name': item['name'],
            'unit_price': item['unit_price'], 'qty': qty,
            'subtotal': item['unit_price'] * qty
        }}})
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Insufficient stock'})

@repair_bp.route('/bill/<repair_id>', methods=['GET', 'POST'])
@login_required
def generate_bill(repair_id):
    from app import mongo
    repair = mongo.db.repairs.find_one({'_id': ObjectId(repair_id)})
    items_total = sum(i['subtotal'] for i in repair.get('store_items_used', []))
    if request.method == 'POST':
        service_charge = float(request.form.get('service_charge', 0))
        total = items_total + service_charge
        mongo.db.repairs.update_one({'_id': ObjectId(repair_id)}, {'$set': {
            'service_charge': service_charge, 'total_amount': total,
            'status': 'completed', 'completed_at': datetime.now()
        }})
        bill = {
            'repair_id': repair_id,
            'vehicle_no': repair['vehicle_no'],
            'owner_name': repair['owner_name'],
            'items_total': items_total,
            'service_charge': service_charge,
            'total_amount': total,
            'created_at': datetime.now(),
            'source': 'repair'
        }
        mongo.db.repair_bills.insert_one(bill)
        flash(f'Bill generated! Total: Rs. {total:,.2f}', 'success')
        return redirect(url_for('repair.index'))
    return render_template('repair/bill.html', repair=repair, items_total=items_total)

@repair_bp.route('/api/store-items')
@login_required
def api_store_items():
    from app import mongo
    items = list(mongo.db.store_items.find({'qty': {'$gt': 0}}))
    for i in items:
        i['_id'] = str(i['_id'])
    return jsonify(items)
