from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime
import random
import string

store_bp = Blueprint('store', __name__, url_prefix='/store')


def generate_barcode_value(item_id):
    """Generate a unique barcode string based on item_id"""
    # Format: SM + 10-digit padded ObjectId fragment
    return "SM" + str(item_id)[-10:].upper().zfill(10)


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
        result = mongo.db.store_items.insert_one(item)
        # Auto-assign barcode after insert
        barcode_val = generate_barcode_value(str(result.inserted_id))
        mongo.db.store_items.update_one(
            {'_id': result.inserted_id},
            {'$set': {'barcode': barcode_val}}
        )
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
            result = mongo.db.store_bills.insert_one(bill)
            flash(f'Bill generated! Total: Rs. {total:,.2f}', 'success')
            return redirect(url_for('store.view_bill', bill_id=str(result.inserted_id)))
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


@store_bp.route('/bill/<bill_id>')
@login_required
def view_bill(bill_id):
    from app import mongo
    bill = mongo.db.store_bills.find_one({'_id': ObjectId(bill_id)})
    if not bill:
        flash('Bill not found', 'error')
        return redirect(url_for('store.bills'))
    return render_template('store/bill_detail.html', bill=bill)


# ── BARCODE API ENDPOINTS ─────────────────────────────────────────────────────

@store_bp.route('/api/items')
@login_required
def api_items():
    from app import mongo
    items = list(mongo.db.store_items.find({'qty': {'$gt': 0}}))
    for item in items:
        item['_id'] = str(item['_id'])
        # Ensure barcode exists
        if 'barcode' not in item:
            item['barcode'] = generate_barcode_value(item['_id'])
    return jsonify(items)


@store_bp.route('/api/barcode/<barcode_value>')
@login_required
def lookup_barcode(barcode_value):
    """Look up an item by its barcode value"""
    from app import mongo
    barcode_value = barcode_value.strip().upper()
    item = mongo.db.store_items.find_one({'barcode': barcode_value})
    if not item:
        # Also try lowercase / as-is
        item = mongo.db.store_items.find_one({'barcode': barcode_value.lower()})
    if not item:
        return jsonify({'found': False, 'message': 'Item not found for barcode: ' + barcode_value}), 404
    return jsonify({
        'found': True,
        '_id': str(item['_id']),
        'name': item['name'],
        'unit_price': item['unit_price'],
        'qty': item['qty'],
        'barcode': item.get('barcode', ''),
        'reorder_level': item.get('reorder_level', 0),
    })


@store_bp.route('/api/assign_barcode/<item_id>', methods=['POST'])
@login_required
def assign_barcode(item_id):
    """Assign or update barcode for an item"""
    from app import mongo
    data = request.get_json()
    barcode_val = data.get('barcode', '').strip()
    if not barcode_val:
        barcode_val = generate_barcode_value(item_id)
    # Check uniqueness
    existing = mongo.db.store_items.find_one({'barcode': barcode_val, '_id': {'$ne': ObjectId(item_id)}})
    if existing:
        return jsonify({'success': False, 'message': 'Barcode already assigned to another item'}), 409
    mongo.db.store_items.update_one({'_id': ObjectId(item_id)}, {'$set': {'barcode': barcode_val}})
    return jsonify({'success': True, 'barcode': barcode_val})


@store_bp.route('/scanner')
@login_required
def scanner():
    """Barcode scanner page"""
    from app import mongo
    items = list(mongo.db.store_items.find({'qty': {'$gt': 0}}))
    for item in items:
        item['_id'] = str(item['_id'])
    return render_template('store/scanner.html', items=items)