from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from pymongo import MongoClient
from datetime import datetime, timedelta
from bson.objectid import ObjectId
import os

app = Flask(__name__)
app.secret_key = 'hbugsfe6ryghfytifnu'  # Change this to a random secret key

# MongoDB connection
client = MongoClient('mongodb+srv://nava:nava@cluster0.2yny3bj.mongodb.net/')
db = client['sports_rental_db']
equipment_collection = db['equipment']
rentals_collection = db['rentals']

# Sample equipment data (will be inserted on first run)
SAMPLE_EQUIPMENT = [
    {'name': 'Football', 'category': 'Ball Sports', 'daily_rate': 5.00, 'available': True},
    {'name': 'Basketball', 'category': 'Ball Sports', 'daily_rate': 5.00, 'available': True},
    {'name': 'Tennis Racket', 'category': 'Racket Sports', 'daily_rate': 8.00, 'available': True},
    {'name': 'Badminton Set', 'category': 'Racket Sports', 'daily_rate': 6.00, 'available': True},
    {'name': 'Cricket Bat', 'category': 'Cricket', 'daily_rate': 7.00, 'available': True},
    {'name': 'Cricket Ball', 'category': 'Cricket', 'daily_rate': 3.00, 'available': True},
    {'name': 'Bicycle', 'category': 'Cycling', 'daily_rate': 15.00, 'available': True},
    {'name': 'Helmet', 'category': 'Safety', 'daily_rate': 4.00, 'available': True},
]

def initialize_database():
    """Initialize database with sample data if empty"""
    if equipment_collection.count_documents({}) == 0:
        equipment_collection.insert_many(SAMPLE_EQUIPMENT)
        print("Sample equipment data inserted!")

@app.route('/')
def home():
    """Home page showing available equipment"""
    initialize_database()
    available_equipment = list(equipment_collection.find({'available': True}))
    return render_template('home.html', equipment=available_equipment)

@app.route('/rent/<equipment_id>', methods=['GET', 'POST'])
def rent_equipment(equipment_id):
    """Rent equipment form and processing"""
    equipment = equipment_collection.find_one({'_id': ObjectId(equipment_id)})
    
    if not equipment or not equipment['available']:
        flash('Equipment not available!', 'error')
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        customer_name = request.form['customer_name']
        customer_email = request.form['customer_email']
        rental_days = int(request.form['rental_days'])
        
        # Calculate dates and charges
        rental_date = datetime.now()
        due_date = rental_date + timedelta(days=rental_days)
        total_charge = equipment['daily_rate'] * rental_days
        
        # Create rental record
        rental = {
            'equipment_id': ObjectId(equipment_id),
            'equipment_name': equipment['name'],
            'customer_name': customer_name,
            'customer_email': customer_email,
            'rental_date': rental_date,
            'due_date': due_date,
            'rental_days': rental_days,
            'daily_rate': equipment['daily_rate'],
            'total_charge': total_charge,
            'returned': False
        }
        
        # Insert rental and mark equipment as unavailable
        rentals_collection.insert_one(rental)
        equipment_collection.update_one(
            {'_id': ObjectId(equipment_id)},
            {'$set': {'available': False}}
        )
        
        flash(f'Equipment rented successfully! Total charge: ${total_charge:.2f}', 'success')
        return redirect(url_for('my_rentals'))
    
    return render_template('rent.html', equipment=equipment)

@app.route('/rentals')
def my_rentals():
    """View all current rentals"""
    current_rentals = list(rentals_collection.find({'returned': False}))
    
    # Calculate overdue status
    for rental in current_rentals:
        rental['is_overdue'] = rental['due_date'] < datetime.now()
        rental['days_overdue'] = max(0, (datetime.now() - rental['due_date']).days)
    
    return render_template('rentals.html', rentals=current_rentals)

@app.route('/return/<rental_id>')
def return_equipment(rental_id):
    """Return rented equipment"""
    rental = rentals_collection.find_one({'_id': ObjectId(rental_id)})
    
    if rental and not rental['returned']:
        # Mark rental as returned
        rentals_collection.update_one(
            {'_id': ObjectId(rental_id)},
            {'$set': {'returned': True, 'return_date': datetime.now()}}
        )
        
        # Mark equipment as available
        equipment_collection.update_one(
            {'_id': rental['equipment_id']},
            {'$set': {'available': True}}
        )
        
        flash('Equipment returned successfully!', 'success')
    
    return redirect(url_for('my_rentals'))

@app.route('/admin')
def admin():
    """Admin page to manage equipment and view all rentals"""
    all_equipment = list(equipment_collection.find())
    all_rentals = list(rentals_collection.find())
    
    # Calculate statistics
    total_equipment = len(all_equipment)
    available_equipment = len([eq for eq in all_equipment if eq['available']])
    rented_equipment = total_equipment - available_equipment
    total_revenue = sum(rental['total_charge'] for rental in all_rentals)
    
    stats = {
        'total_equipment': total_equipment,
        'available_equipment': available_equipment,
        'rented_equipment': rented_equipment,
        'total_revenue': total_revenue
    }
    
    return render_template('admin.html', equipment=all_equipment, rentals=all_rentals, stats=stats)

@app.route('/add_equipment', methods=['POST'])
def add_equipment():
    """Add new equipment"""
    name = request.form['name']
    category = request.form['category']
    daily_rate = float(request.form['daily_rate'])
    
    new_equipment = {
        'name': name,
        'category': category,
        'daily_rate': daily_rate,
        'available': True
    }
    
    equipment_collection.insert_one(new_equipment)
    flash('Equipment added successfully!', 'success')
    return redirect(url_for('admin'))

if __name__ == '__main__':
    app.run(debug=True)