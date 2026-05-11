from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime

store_bp = Blueprint('store', __name__, url_prefix='/store')

@store_bp.route('/')
@login_required
def index():
    from app import mongo
    items = list(mongo.db.store_items.find())
    low_stock = [i for i in items if i['qty'] <= i['reorder_level']]
    return render_template('store/index.html', items=items, low_stock=low_stock)

@store_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_item():
    from app import mongo
    if request.method == 'POST':
        item = {
            'name': request.form.get('name'),
            'unit_price': float(request.form.get('unit_price', 0)),
            'qty': int(request.form.get('qty', 0)),
            'max_order_level': int(request.form.get('max_order_level', 0)),
            'reorder_level': int(request.form.get('reorder_level', 0)),
            'created_at': datetime.now()
        }
        mongo.db.store_items.insert_one(item)
        flash('Item added successfully!', 'success')
        return redirect(url_for('store.index'))
    return render_template('store/add_item.html')

@store_bp.route('/edit/<item_id>', methods=['GET', 'POST'])
@login_required
def edit_item(item_id):
    from app import mongo
    item = mongo.db.store_items.find_one({'_id': ObjectId(item_id)})
    if request.method == 'POST':
        mongo.db.store_items.update_one({'_id': ObjectId(item_id)}, {'$set': {
            'name': request.form.get('name'),
            'unit_price': float(request.form.get('unit_price', 0)),
            'qty': int(request.form.get('qty', 0)),
            'max_order_level': int(request.form.get('max_order_level', 0)),
            'reorder_level': int(request.form.get('reorder_level', 0)),
        }})
        flash('Item updated!', 'success')
        return redirect(url_for('store.index'))
    return render_template('store/edit_item.html', item=item)

@store_bp.route('/issue', methods=['GET', 'POST'])
@login_required
def issue_items():
    from app import mongo
    items = list(mongo.db.store_items.find({'qty': {'$gt': 0}}))
    if request.method == 'POST':
        issued_items = []
        item_ids = request.form.getlist('item_id[]')
        qtys = request.form.getlist('qty[]')
        total = 0
        for i, item_id in enumerate(item_ids):
            if not item_id:
                continue
            qty = int(qtys[i])
            item = mongo.db.store_items.find_one({'_id': ObjectId(item_id)})
            if item and qty > 0 and item['qty'] >= qty:
                subtotal = item['unit_price'] * qty
                total += subtotal
                issued_items.append({
                    'item_id': item_id,
                    'name': item['name'],
                    'unit_price': item['unit_price'],
                    'qty': qty,
                    'subtotal': subtotal
                })
                mongo.db.store_items.update_one({'_id': ObjectId(item_id)}, {'$inc': {'qty': -qty}})
        if issued_items:
            bill = {
                'items': issued_items,
                'total_amount': total,
                'issued_by': current_user.name,
                'customer': request.form.get('customer', 'Walk-in'),
                'created_at': datetime.now(),
                'source': 'store'
            }
            mongo.db.store_bills.insert_one(bill)
            flash(f'Bill generated! Total: Rs. {total:,.2f}', 'success')
            return redirect(url_for('store.bills'))
        flash('No valid items selected', 'error')
    return render_template('store/issue.html', items=items)

@store_bp.route('/bills')
@login_required
def bills():
    from app import mongo
    filter_type = request.args.get('filter', 'all')
    now = datetime.now()
    query = {}
    if filter_type == 'today':
        query['created_at'] = {'$gte': now.replace(hour=0, minute=0, second=0, microsecond=0)}
    elif filter_type == 'month':
        query['created_at'] = {'$gte': now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)}
    bills_list = list(mongo.db.store_bills.find(query).sort('created_at', -1))
    return render_template('store/bills.html', bills=bills_list, filter_type=filter_type)

@store_bp.route('/api/items')
@login_required
def api_items():
    from app import mongo
    items = list(mongo.db.store_items.find({'qty': {'$gt': 0}}))
    for item in items:
        item['_id'] = str(item['_id'])
    return jsonify(items)
