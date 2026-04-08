import os
import subprocess
import sqlite3
import json
import datetime
from flask import Flask, request, render_template, session, redirect, url_for

app = Flask(__name__)
app.secret_key = 'nutrismart_secret_key'

def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS plans (id INTEGER PRIMARY KEY, user_id INTEGER, plan_data TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS progress (id INTEGER PRIMARY KEY, user_id INTEGER, date TEXT, weight REAL, followed_plan INTEGER)''')
    conn.commit()
    conn.close()

init_db()

@app.before_request
def require_login():
    allowed_routes = ['login', 'signup', 'static']
    if request.endpoint and request.endpoint not in allowed_routes and 'user_id' not in session:
        return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute('SELECT id, password FROM users WHERE username=?', (username,))
        user = c.fetchone()
        conn.close()
        if user and user[1] == password:
            session['user_id'] = user[0]
            session['username'] = username
            return redirect(url_for('home'))
        else:
            return render_template('login.html', error='Invalid Credentials')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        try:
            c.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, password))
            conn.commit()
            conn.close()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            conn.close()
            return render_template('signup.html', error='Username already exists')
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/tracker', methods=['GET', 'POST'])
def tracker():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        weight = float(request.form['weight'])
        followed = 1 if 'followed' in request.form else 0
        date_entered = request.form['date']
        
        c.execute('SELECT id FROM progress WHERE user_id=? AND date=?', (session['user_id'], date_entered))
        existing = c.fetchone()
        if existing:
            c.execute('UPDATE progress SET weight=?, followed_plan=? WHERE id=?', (weight, followed, existing[0]))
        else:
            c.execute('INSERT INTO progress (user_id, date, weight, followed_plan) VALUES (?, ?, ?, ?)', 
                      (session['user_id'], date_entered, weight, followed))
        conn.commit()
    
    c.execute('SELECT date, weight, followed_plan FROM progress WHERE user_id=? ORDER BY date ASC', (session['user_id'],))
    data = c.fetchall()
    
    dates = [row[0] for row in data]
    weights = [row[1] for row in data]
    followed_days = sum(1 for row in data if row[2] == 1)
    total_days = len(data)
    adherence = round((followed_days / total_days * 100)) if total_days > 0 else 0
    
    c.execute('SELECT plan_data FROM plans WHERE user_id=? ORDER BY id DESC LIMIT 1', (session['user_id'],))
    latest_plan_row = c.fetchone()
    conn.close()
    
    all_dates = list(dates)
    actual_data = list(weights)
    projected_data = [None] * len(dates)
    
    if latest_plan_row:
        plan_data = json.loads(latest_plan_row[0])
        category = plan_data.get('category', 'Normal')
        
        change_per_month = 0
        if "Overweight" in category:
            change_per_month = -2.0
        elif "Underweight" in category:
            change_per_month = 2.0
            
        if len(actual_data) > 0:
            last_weight = actual_data[-1]
            last_date = datetime.datetime.strptime(all_dates[-1], '%Y-%m-%d').date()
            projected_data[-1] = last_weight
            
            for m in range(1, 7):
                d = last_date + datetime.timedelta(days=30*m)
                all_dates.append(d.isoformat())
                actual_data.append(None)
                projected_data.append(round(last_weight + (change_per_month * m), 1))
        else:
            cw = plan_data.get('current_weight')
            if cw:
                last_weight = float(cw)
                last_date = datetime.date.today()
                
                all_dates.append(last_date.isoformat())
                actual_data.append(None)
                projected_data.append(last_weight)
                
                for m in range(1, 7):
                    d = last_date + datetime.timedelta(days=30*m)
                    all_dates.append(d.isoformat())
                    actual_data.append(None)
                    projected_data.append(round(last_weight + (change_per_month * m), 1))
                    
    today_str = datetime.date.today().isoformat()
    return render_template('tracker.html', 
                           dates=json.dumps(all_dates), 
                           actual_weights=json.dumps(actual_data),
                           projected_weights=json.dumps(projected_data),
                           adherence=adherence, 
                           today=today_str)

@app.route('/my_plans')
def my_plans():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('SELECT id, plan_data FROM plans WHERE user_id=? ORDER BY id DESC', (session['user_id'],))
    rows = c.fetchall()
    conn.close()
    
    plans = []
    for row in rows:
        p = json.loads(row[1])
        p['db_id'] = row[0]
        plans.append(p)
        
    return render_template('plans.html', plans=plans)

@app.route('/delete_plan/<int:plan_id>', methods=['POST'])
def delete_plan(plan_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('DELETE FROM plans WHERE id=? AND user_id=?', (plan_id, session['user_id']))
    conn.commit()
    conn.close()
    
    return redirect(url_for('my_plans'))


@app.route('/')
def home():
    return render_template('home.html')

@app.route('/planner')
def planner():
    return render_template('index.html')

@app.route('/database')
def database():
    foods = [
        {"name": "Oats", "calories": 150, "protein": 5, "quantity": 40, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Poha", "calories": 200, "protein": 4, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Moong Dal Chilla", "calories": 180, "protein": 10, "quantity": 100, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Milk", "calories": 120, "protein": 8, "quantity": 200, "unit": "ml", "type": "Veg", "meal": "Breakfast"},
        {"name": "Banana", "calories": 100, "protein": 1, "quantity": 120, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Omelette", "calories": 150, "protein": 12, "quantity": 100, "unit": "g", "type": "Non-Veg", "meal": "Breakfast"},
        {"name": "Boiled Egg", "calories": 70, "protein": 6, "quantity": 50, "unit": "g", "type": "Non-Veg", "meal": "Breakfast"},
        {"name": "Idli", "calories": 120, "protein": 4, "quantity": 100, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Plain Dosa", "calories": 150, "protein": 4, "quantity": 100, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Upma", "calories": 180, "protein": 5, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Aloo Paratha", "calories": 250, "protein": 6, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Apple", "calories": 95, "protein": 0, "quantity": 180, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Papaya", "calories": 60, "protein": 1, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Almonds", "calories": 160, "protein": 6, "quantity": 30, "unit": "g", "type": "Veg", "meal": "Breakfast"},
        {"name": "Black Coffee", "calories": 5, "protein": 0, "quantity": 250, "unit": "ml", "type": "Veg", "meal": "Breakfast"},
        {"name": "Masala Tea", "calories": 80, "protein": 2, "quantity": 150, "unit": "ml", "type": "Veg", "meal": "Breakfast"},
        {"name": "Paneer Bhurji", "calories": 200, "protein": 15, "quantity": 100, "unit": "g", "type": "Veg", "meal": "Breakfast"},

        {"name": "Roti", "calories": 100, "protein": 3, "quantity": 35, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Dal Tadka", "calories": 150, "protein": 9, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Paneer Curry", "calories": 250, "protein": 14, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Rice", "calories": 150, "protein": 3, "quantity": 120, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Curd", "calories": 100, "protein": 4, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Chicken Curry", "calories": 250, "protein": 20, "quantity": 200, "unit": "g", "type": "Non-Veg", "meal": "Lunch"},
        {"name": "Fish Fry", "calories": 200, "protein": 15, "quantity": 150, "unit": "g", "type": "Non-Veg", "meal": "Lunch"},
        {"name": "Mutton Rogan Josh", "calories": 300, "protein": 25, "quantity": 200, "unit": "g", "type": "Non-Veg", "meal": "Lunch"},
        {"name": "Rajma", "calories": 220, "protein": 12, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Chole", "calories": 250, "protein": 10, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Bhindi Masala", "calories": 120, "protein": 3, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Aloo Gobi", "calories": 140, "protein": 4, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Cucumber Salad", "calories": 30, "protein": 1, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Buttermilk", "calories": 60, "protein": 3, "quantity": 200, "unit": "ml", "type": "Veg", "meal": "Lunch"},
        {"name": "Soya Chunks Curry", "calories": 200, "protein": 20, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Brown Rice", "calories": 170, "protein": 4, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Palak Paneer", "calories": 230, "protein": 12, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Egg Curry", "calories": 200, "protein": 12, "quantity": 200, "unit": "g", "type": "Non-Veg", "meal": "Lunch"},
        {"name": "Chicken Biryani", "calories": 350, "protein": 18, "quantity": 250, "unit": "g", "type": "Non-Veg", "meal": "Lunch"},
        {"name": "Mutton Biryani", "calories": 400, "protein": 20, "quantity": 250, "unit": "g", "type": "Non-Veg", "meal": "Lunch"},
        {"name": "Guava", "calories": 68, "protein": 2, "quantity": 100, "unit": "g", "type": "Veg", "meal": "Lunch"},
        {"name": "Grapes", "calories": 70, "protein": 1, "quantity": 100, "unit": "g", "type": "Veg", "meal": "Lunch"},

        {"name": "Mixed Veg", "calories": 120, "protein": 3, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Roti", "calories": 100, "protein": 3, "quantity": 35, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Tomato Soup", "calories": 80, "protein": 2, "quantity": 200, "unit": "ml", "type": "Veg", "meal": "Dinner"},
        {"name": "Tofu", "calories": 150, "protein": 16, "quantity": 100, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Grilled Chicken", "calories": 200, "protein": 25, "quantity": 150, "unit": "g", "type": "Non-Veg", "meal": "Dinner"},
        {"name": "Fish Curry", "calories": 180, "protein": 14, "quantity": 180, "unit": "g", "type": "Non-Veg", "meal": "Dinner"},
        {"name": "Lauki Sabzi", "calories": 80, "protein": 2, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Baingan Bharta", "calories": 110, "protein": 3, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Dal Makhani", "calories": 280, "protein": 10, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Raita", "calories": 90, "protein": 4, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Green Salad", "calories": 40, "protein": 2, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Paneer Tikka", "calories": 220, "protein": 16, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Chicken Tikka", "calories": 180, "protein": 22, "quantity": 150, "unit": "g", "type": "Non-Veg", "meal": "Dinner"},
        {"name": "Moong Dal Khichdi", "calories": 200, "protein": 8, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Veg Pulao", "calories": 220, "protein": 5, "quantity": 200, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Orange", "calories": 60, "protein": 1, "quantity": 130, "unit": "g", "type": "Veg", "meal": "Dinner"},
        {"name": "Watermelon", "calories": 40, "protein": 1, "quantity": 150, "unit": "g", "type": "Veg", "meal": "Dinner"}
    ]
    return render_template('database.html', foods=foods)

@app.route('/bmi')
def bmi():
    return render_template('bmi.html')

@app.route('/about')
def about():
    return render_template('about.html')

# Dynamic auto-compile is handled inside the /run route

import re

def parse_result(text):
    data = {
        'bmi': '',
        'category': '',
        'target_cals': '',
        'preference': '',
        'meals': [],
        'raw': text,
        'error': None
    }
    
    total_day_protein_sum = 0.0
    try:
        if "No foods available" in text and "==========================================" not in text:
            data['error'] = "Not enough data or error in calculation."
            return data

        bmi_match = re.search(r'YOUR BMI RESULT: ([\d.]+) \((.*?)\)', text)
        if bmi_match:
            data['bmi'] = bmi_match.group(1)
            data['category'] = bmi_match.group(2)
            
        cals_match = re.search(r'TARGET DAILY CALORIES: (\d+) kcal', text)
        if cals_match:
            data['target_cals'] = cals_match.group(1)
            
        pref_match = re.search(r'DIET PREFERENCE: (.*)', text)
        if pref_match:
            data['preference'] = pref_match.group(1).strip()
            
        parts = re.split(r'--- (.*?) \(Target: ~(.*?) kcal\) ---', text)
        for i in range(1, len(parts), 3):
            meal_name = parts[i]
            meal_target = parts[i+1]
            content = parts[i+2].strip()
            
            items = []
            total_protein = ''
            
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('-'):
                    items.append(line[1:].strip())
                elif line.startswith('Total Protein'):
                    parts_line = line.split(': ')
                    if len(parts_line) > 1:
                        total_protein = parts_line[1]
                        try:
                            val = float(total_protein.replace('g', '').strip())
                            total_day_protein_sum += val
                        except:
                            pass
                    
            data['meals'].append({
                'name': meal_name,
                'target': meal_target,
                'foods': items,
                'total_protein': total_protein
            })
            
        data['daily_total_protein'] = round(total_day_protein_sum, 1)
    except Exception as e:
        data['error'] = "Failed to parse results: " + str(e)
        
    return data

@app.route('/custom')
def custom():
    return render_template('custom.html')

@app.route('/run', methods=['POST'])
def run():
    name = request.form.get('name', 'User')
    weight = request.form['weight']
    height = request.form['height']
    diet_pref = request.form['diet_pref']
    algo = request.form['algo']
    goal = request.form['goal']

    # Calculate water natively handling dummy payloads (-1 weight)
    w = float(weight)
    water_liters = round((w * 35) / 1000, 1) if w > 0 else 2.5

    c_file_path = os.path.join(os.getcwd(), "diet.c")
    exe_path = os.path.join(os.getcwd(), "diet.exe")

    needs_compile = False
    if not os.path.exists(exe_path):
        needs_compile = True
    elif os.path.getmtime(c_file_path) > os.path.getmtime(exe_path):
        needs_compile = True
        
    if needs_compile:
        subprocess.run(f'gcc "{c_file_path}" -o "{exe_path}"', shell=True)

    result = subprocess.run(
        [exe_path, str(weight), str(height), str(diet_pref), str(algo), str(goal)],
        capture_output=True,
        text=True,
        shell=True
    )
    
    parsed_data = parse_result(result.stdout)
    parsed_data['name'] = name
    parsed_data['water'] = water_liters
    parsed_data['current_weight'] = weight

    # Save to database
    if 'user_id' in session:
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute('INSERT INTO plans (user_id, plan_data) VALUES (?, ?)', 
                  (session['user_id'], json.dumps(parsed_data)))
        conn.commit()
        conn.close()

    return render_template('result.html', data=parsed_data)

if __name__ == '__main__':
    app.run(debug=True, port=8000)