from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///smartcart.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Define RFID-to-item mapping (this can also be stored in DB if needed)
rfid_to_item = {
    "AD FF 15 05": {"name": "water", "price": 10.0},
    "64 25 63 7B": {"name": "Bread", "price": 42.0},
    "BA 32 2C C1": {"name": "Eggs", "price": 45.0},
    "6A 14 57 C1": {"name": "Juice", "price": 10.0},
    "7A 11 13 C1": {"name": "Biscuits", "price": 5.0},
    "5C 08 AA 00": {"name": "Butter", "price": 62.0}
}

# SQLAlchemy Model
class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, default=1)

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    items = CartItem.query.all()
    total = sum(item.price * item.quantity for item in items)
    return render_template('index.html', items=items, total=total)

@app.route('/add_item', methods=['POST'])
def add_item():
    name = request.form.get('name')
    price = request.form.get('price')
    if name and price:
        existing_item = CartItem.query.filter_by(name=name).first()
        if existing_item:
            existing_item.quantity += 1
        else:
            new_item = CartItem(name=name, price=float(price), quantity=1)
            db.session.add(new_item)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/send_rfid', methods=['POST'])
def receive_rfid():
    tag = request.form.get('tag')
    if tag in rfid_to_item:
        item_data = rfid_to_item[tag]
        existing_item = CartItem.query.filter_by(name=item_data['name']).first()
        if existing_item:
            existing_item.quantity += 1
        else:
            new_item = CartItem(name=item_data['name'], price=item_data['price'], quantity=1)
            db.session.add(new_item)
        db.session.commit()
        return jsonify({"status": "success", "message": f"{item_data['name']} added"}), 200
    else:
        return jsonify({"status": "error", "message": "Unknown RFID tag"}), 400

@app.route('/remove_item/<int:item_id>', methods=['POST'])
def remove_item(item_id):
    item = CartItem.query.get(item_id)
    if item:
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/update_quantity/<int:item_id>', methods=['POST'])
def update_quantity(item_id):
    action = request.form.get('action')
    item = CartItem.query.get(item_id)
    if item:
        if action == 'increase':
            item.quantity += 1
        elif action == 'decrease':
            item.quantity -= 1
            if item.quantity <= 0:
                db.session.delete(item)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/checkout')
def checkout():
    items = CartItem.query.all()
    total = sum(item.price * item.quantity for item in items)
    return render_template('checkout.html', items=items, total=total)

@app.route('/verify')
def verify():
    return render_template('verify.html')

@app.route('/clear_cart', methods=['POST'])
def clear_cart():
    db.session.query(CartItem).delete()
    db.session.commit()
    return redirect(url_for('verify'))

@app.route('/confirm_payment', methods=['POST'])
def confirm_payment():
    db.session.query(CartItem).delete()
    db.session.commit()
    return redirect(url_for('verify'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
