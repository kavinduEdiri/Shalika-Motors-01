from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime

service_bp = Blueprint('service', __name__, url_prefix='/service')

@service_bp.route('/')
@login_required
def index():
    from app import mongo
    queue = list(mongo.db.services.find({'status': {'$in': ['pending', 'in_progress']}}).sort('created_at', 1))
    service_types = list(mongo.db.service_types.find())
    mechanics = list(mongo.db.employees.find({'active': True}))
    completed = list(mongo.db.services.find({'status': 'completed'}).sort('created_at', -1).limit(10))
    return render_template('service/index.html', queue=queue, service_types=service_types, mechanics=mechanics, completed=completed)

@service_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_vehicle():
    from app import mongo
    service_types = list(mongo.db.service_types.find())
    mechanics = list(mongo.db.employees.find({'active': True}))
    if request.method == 'POST':
        service_type_id = request.form.get('service_type_id')
        st = mongo.db.service_types.find_one({'_id': ObjectId(service_type_id)})
        service = {
            'vehicle_no': request.form.get('vehicle_no'),
            'vehicle_type': request.form.get('vehicle_type'),
            'owner_name': request.form.get('owner_name'),
            'owner_phone': request.form.get('owner_phone'),
            'service_type': st['name'] if st else '',
            'service_type_id': service_type_id,
            'base_price': st['price'] if st else 0,
            'mechanic': request.form.get('mechanic'),
            'status': 'pending',
            'store_items_used': [],
            'created_at': datetime.now()
        }
        mongo.db.services.insert_one(service)
        flash('Vehicle added to service queue!', 'success')
        return redirect(url_for('service.index'))
    return render_template('service/add_vehicle.html', service_types=service_types, mechanics=mechanics)

@service_bp.route('/update/<service_id>', methods=['POST'])
@login_required
def update_status(service_id):
    from app import mongo
    status = request.form.get('status')
    mongo.db.services.update_one({'_id': ObjectId(service_id)}, {'$set': {'status': status, 'updated_at': datetime.now()}})
    return redirect(url_for('service.index'))

@service_bp.route('/add-items/<service_id>', methods=['POST'])
@login_required
def add_items(service_id):
    from app import mongo
    item_id = request.form.get('item_id')
    qty = int(request.form.get('qty', 1))
    item = mongo.db.store_items.find_one({'_id': ObjectId(item_id)})
    if item and item['qty'] >= qty:
        mongo.db.store_items.update_one({'_id': ObjectId(item_id)}, {'$inc': {'qty': -qty}})
        mongo.db.services.update_one({'_id': ObjectId(service_id)}, {'$push': {'store_items_used': {
            'item_id': item_id, 'name': item['name'],
            'unit_price': item['unit_price'], 'qty': qty,
            'subtotal': item['unit_price'] * qty
        }}})
        return jsonify({'success': True})
    return jsonify({'success': False})

@service_bp.route('/bill/<service_id>', methods=['GET', 'POST'])
@login_required
def generate_bill(service_id):
    from app import mongo
    svc = mongo.db.services.find_one({'_id': ObjectId(service_id)})
    items_total = sum(i['subtotal'] for i in svc.get('store_items_used', []))
    total = svc.get('base_price', 0) + items_total
    if request.method == 'POST':
        mongo.db.services.update_one({'_id': ObjectId(service_id)}, {'$set': {
            'items_total': items_total, 'total_amount': total,
            'status': 'completed', 'completed_at': datetime.now()
        }})
        bill = {
            'service_id': service_id,
            'vehicle_no': svc['vehicle_no'],
            'owner_name': svc['owner_name'],
            'service_type': svc['service_type'],
            'base_price': svc['base_price'],
            'items_total': items_total,
            'total_amount': total,
            'created_at': datetime.now(),
            'source': 'service'
        }
        mongo.db.service_bills.insert_one(bill)
        flash(f'Bill generated! Total: Rs. {total:,.2f}', 'success')
        return redirect(url_for('service.index'))
    return render_template('service/bill.html', svc=svc, items_total=items_total, total=total)

@service_bp.route('/service-types', methods=['GET', 'POST'])
@login_required
def service_types():
    from app import mongo
    if request.method == 'POST':
        st = {
            'name': request.form.get('name'),
            'category': request.form.get('category'),
            'price': float(request.form.get('price', 0))
        }
        mongo.db.service_types.insert_one(st)
        flash('Service type added!', 'success')
    types = list(mongo.db.service_types.find())
    return render_template('service/service_types.html', types=types)

@service_bp.route('/service-types/delete/<type_id>')
@login_required
def delete_service_type(type_id):
    from app import mongo
    mongo.db.service_types.delete_one({'_id': ObjectId(type_id)})
    flash('Service type deleted!', 'success')
    return redirect(url_for('service.service_types'))
