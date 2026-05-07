from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector


app = Flask(__name__)
app.secret_key = 'your_very_secret_key_change_this'

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'yash'
app.config['MYSQL_DATABASE'] = 'binmate_db'


def get_db():
    """Establishes a connection to the database."""
    try:
        db = mysql.connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DATABASE']
        )
        return db
    except mysql.connector.Error as err:
        print(f"Error connecting to database: {err}")
        return None

@app.route('/')
def home():
    """Redirects to dashboard if logged in, else to login."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handles user login."""
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        db = get_db()
        if not db:
            flash('Database connection error.', 'danger')
            return render_template('login.html')
            
        cursor = db.cursor(dictionary=True)
        
       
        cursor.execute("SELECT * FROM users WHERE email = %s AND password = %s", (email, password))
        user = cursor.fetchone()
        
        if user:
        
            session['user_id'] = user['id']
            session['email'] = user['email']
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')
            
        cursor.close()
        db.close()

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
   
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
       
        
        db = get_db()
        if not db:
            flash('Database connection error.', 'danger')
            return render_template('register.html')
            
        cursor = db.cursor()
        
        try:
           
            cursor.execute(
                "INSERT INTO users (email, password, total_points, city_rank, waste_recycled, issues_resolved) VALUES (%s, %s, %s, %s, %s, %s)",
                (email, password, 0, 'N/A', 0, 0)
            )
            db.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
            
        except mysql.connector.Error as err:
            if err.errno == 1062:
                flash('Email address already registered.', 'danger')
            else:
                flash(f'An error occurred: {err}', 'danger')
            db.rollback()
            
        finally:
            cursor.close()
            db.close()

    return render_template('register.html')

@app.route('/dashboard')
def dashboard():
    """Shows the main application dashboard."""
    if 'user_id' not in session:
        flash('You must be logged in to view this page.', 'danger')
        return redirect(url_for('login'))
    
    db = get_db()
    if not db:
        flash('Database connection error.', 'danger')
        return redirect(url_for('login'))
        
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
    user = cursor.fetchone()
    cursor.close()
    db.close()
    
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('logout'))
        
    return render_template('index.html', user=user)

@app.route('/logout')
def logout():
    """Logs the user out."""
    session.pop('user_id', None)
    session.pop('email', None)
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))



@app.route('/update_points', methods=['POST'])
def update_points():
    """Adds points to a user's total."""
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not logged in'}), 401

    try:
        data = request.get_json()
        points_to_add = int(data.get('points'))
        user_id = session['user_id']

        if points_to_add <= 0:
            return jsonify({'success': False, 'error': 'Invalid points value'}), 400

        db = get_db()
        if not db:
            return jsonify({'success': False, 'error': 'Database connection error'}), 500
            
        cursor = db.cursor(dictionary=True)
        
      
        cursor.execute("UPDATE users SET total_points = total_points + %s WHERE id = %s", (points_to_add, user_id))
        db.commit()
        
       
        cursor.execute("SELECT total_points FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        new_total = user['total_points']
        
        cursor.close()
        db.close()
        
        return jsonify({'success': True, 'new_total': new_total})

    except Exception as e:
        print(f"Error in update_points: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/redeem_item', methods=['POST'])
def redeem_item():
    """Redeems an item from the marketplace, deducting points."""
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not logged in'}), 401

    try:
        data = request.get_json()
        item_cost = int(data.get('cost'))
        user_id = session['user_id']

        if item_cost <= 0:
            return jsonify({'success': False, 'error': 'Invalid item cost'}), 400

        db = get_db()
        if not db:
            return jsonify({'success': False, 'error': 'Database connection error'}), 500
            
        cursor = db.cursor(dictionary=True)
        
 
        cursor.execute("SELECT total_points FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        current_points = user['total_points']
        
        if current_points >= item_cost:
          
            new_total = current_points - item_cost
            cursor.execute("UPDATE users SET total_points = %s WHERE id = %s", (new_total, user_id))
            db.commit()
            
            cursor.close()
            db.close()
            return jsonify({'success': True, 'new_total': new_total})
        else:
         
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Not enough points!'})

    except Exception as e:
        print(f"Error in redeem_item: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)