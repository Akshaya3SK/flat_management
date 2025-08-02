import psycopg2
from flask import Flask, render_template, request, redirect, url_for, flash, session

# Create Flask app
app1 = Flask(__name__)
app1.secret_key = 'your_secret_key'  # Use a secure secret key for session management

# Route for the index page (Home)
@app1.route("/", methods=["GET", "POST"])
def index():
    return render_template("index.html")

@app1.route("/visitors")
def visitor():
    return render_template("visitors.html")

# Route for tenant login page
@app1.route("/tenant_log", methods=["GET", "POST"])
def tenant_log():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        
        try:
            conn = psycopg2.connect(database="apartments0", user="postgres", password="akshpsql", host="localhost", port="5432")
            cur = conn.cursor()
            
            # Query to validate username and fetch tenant information
            query = """
                SELECT t.username, t.tenantid, flat.floor
                FROM tenants t
                JOIN lease ON t.tenantid = lease.tenantid
                JOIN flat ON flat.flatid = lease.flatid
                WHERE t.username = %s AND t.password = %s
            """
            cur.execute(query, (username, password))
            tenant = cur.fetchone()
            
            cur.close()
            conn.close()
            
            if tenant:
                session['username'] = tenant[0]
                session['tenantid'] = tenant[1]
                session['floor'] = tenant[2]  # Store the tenant's floor in session
                return redirect(url_for('tenants_dashboard'))
            else:
                flash("Invalid username or password.")
        
        except (Exception, psycopg2.DatabaseError) as error:
            flash(f"Error occurred during login: {error}")
    
    return render_template("tenant_log.html")


# Route for the tenants dashboard (after successful login)
@app1.route("/tenants_dashboard", methods=["GET", "POST"])
def tenants_dashboard():
    if 'username' not in session:
        return redirect(url_for('tenant_log'))
    
    floor = session.get('floor') 
    print(floor) 
    flats = []  # List to store flats on the tenant's floor

    try:
        conn = psycopg2.connect(database="apartments0", user="postgres", password="akshpsql", host="localhost", port="5432")
        cur = conn.cursor()
        
        # Query to fetch flats on the tenant's floor
        query = """
            SELECT t.tenantid, t.username, t.contactinfo
             FROM tenants t
             JOIN lease ON lease.tenantid = t.tenantid
             JOIN flat ON flat.flatid = lease.flatid
             WHERE flat.floor = %s
        """
        cur.execute(query, (floor,))
        rows = cur.fetchall()
        print(rows)
        
        if rows:
            for row in rows:
                flats.append({'tenantid': row[0], 'name': row[1], 'contactinfo': row[2]})
        else:
            flash("No flats found on this floor.")

        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        flash(f"Error occurred while fetching data: {error}")
    finally:
        if conn is not None:
            conn.close()
    
    return render_template("tenants_dashboard.html", tenants=flats)



@app1.route("/raise_request", methods=["POST"])
def raise_request():
    # Check if the user is logged in
    if 'username' not in session:
        return jsonify({"error": "User not logged in"}), 403

    # Get JSON data from the request
    data = request.get_json()
    if not data or "workCategory" not in data:
        return jsonify({"error": "Work category is required"}), 400

    work_category = data["workCategory"]

    try:
        # Connect to the database
        conn = psycopg2.connect(
            database="apartments0",
            user="postgres",
            password="akshpsql",
            host="localhost",
            port="5432"
        )
        cur = conn.cursor()

        # Fetch tenant and flat details from the database
        username = session.get("username")  # Tenant username from session
        cur.execute("select tenants.tenantid,lease.flatid from lease join tenants on tenants.tenantid=lease.tenantid WHERE tenants.username = %s", (username,))
        tenant_details = cur.fetchone()

        if not tenant_details:
            return jsonify({"error": "Tenant details not found"}), 404

        tenantid, flatid = tenant_details

        # Insert the request into the maintenancerequests table
        query = """
            INSERT INTO maintenancerequests (tenantid, flatid, description, requestdate)
            VALUES (%s, %s, %s, NOW())
        """
        cur.execute(query, (tenantid, flatid, work_category))
        conn.commit()

        # Close the cursor and connection
        cur.close()
        conn.close()

        return jsonify({"message": "Request submitted successfully!"}), 200

    except psycopg2.Error as db_error:
        print("Database error:", db_error)  # Log the error message
        return jsonify({"error": f"A database error occurred: {db_error.pgerror}"}), 500


    except Exception as e:
        # General error handling
        print("Error:", e)
        return jsonify({"error": "An error occurred while submitting the request"}), 500


# Route for admin login
@app1.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        
        # Connect to PostgreSQL database
        try:
            conn = psycopg2.connect(database="apartments0", user="postgres", password="akshpsql", host="localhost", port="5432")
            cur = conn.cursor()
            
            # Query to validate admin credentials
            query = "SELECT * FROM Admins WHERE username = %s AND password = %s"
            cur.execute(query, (username, password))
            admin = cur.fetchone()
            
            cur.close()
            conn.close()
            
            if admin:
                # Set session for admin and redirect to the administration page
                session['admin_username'] = username
                return redirect(url_for('adminis_dashboard'))
            else:
                flash("Invalid admin username or password.")
        
        except (Exception, psycopg2.DatabaseError) as error:
            flash(f"Error occurred during login: {error}")
    
    return render_template("admin_login.html")


@app1.route("/administration", methods=["GET", "POST"])
def adminis_dashboard():
    tenants = []
    workers = []
    try:
        # Connect to the PostgreSQL database
        conn = psycopg2.connect(database="apartments0", user="postgres", password="akshpsql", host="localhost", port="5432")
        cur = conn.cursor()

        # Fetch tenants
        cur.execute("""
            SELECT t.tenantid, t.username, t.contactinfo, f.flatid, f.floor 
            FROM tenants t 
            JOIN lease l ON l.tenantid = t.tenantid 
            JOIN flat f ON f.flatid = l.flatid;
        """)
        tenants_rows = cur.fetchall()

        for row in tenants_rows:
            tenants.append({
                'tenantid': row[0],
                'name': row[1],
                'contactinfo': row[2],
                'flatid': row[3],
                'floor': str(row[4])
            })

        # Fetch workers
        cur.execute("SELECT workerid, num_days, reason, granted_leave FROM worker_request;")
        workers_rows = cur.fetchall()

        for row in workers_rows:
            workers.append({
                'workerid': row[0],
                'num_days': row[1],
                'reason': row[2],
                'granted_leave': row[3] if row[3] is not None else 0
            })

        cur.close()

    except (Exception, psycopg2.DatabaseError) as error:
        flash(f"Error occurred while fetching data: {error}")
        print("Error:", error)

    finally:
        if conn is not None:
            conn.close()

    return render_template("adminstration.html", tenantsData=tenants, workerdata=workers)




# Route to log out the admin
@app1.route("/admin_logout")
def admin_logout():
    session.pop('admin_username', None)  # Clear the admin session
    flash("Logged out successfully.")
    return redirect(url_for('admin_login'))

# Route for worker login
@app1.route("/worker_login", methods=["GET", "POST"])
def worker_login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        
        # Connect to PostgreSQL database
        try:
            conn = psycopg2.connect(database="apartments0", user="postgres", password="akshpsql", host="localhost", port="5432")
            cur = conn.cursor()
            
            # Query to validate worker credentials
            query = "SELECT * FROM Workers WHERE username = %s AND password = %s"
            cur.execute(query, (username, password))
            worker = cur.fetchone()
            
            cur.close()
            conn.close()
            
            if worker:
                # Set session for worker and redirect to the worker dashboard
                session['worker_username'] = username
                return redirect(url_for('worker_dashboard'))
            else:
                flash("Invalid worker username or password.")
        
        except (Exception, psycopg2.DatabaseError) as error:
            flash(f"Error occurred during login: {error}")
    
    return render_template("worker_login.html")


@app1.route("/worker", methods=["GET", "POST"])
def worker_dashboard():
    if 'worker_username' not in session:
        return redirect(url_for('worker_login'))

    workers = []  # Initialize workers list to avoid issues when no data is found
    requests=[]
    try:
        # Connect to the PostgreSQL database
        conn = psycopg2.connect(database="apartments0", user="postgres", password="akshpsql", host="localhost", port="5432")
        cur = conn.cursor()  # Create a new cursor

        # Execute the SELECT statement to fetch workers
        cur.execute("""
             SELECT workerid, username, contactnumber, workertype, shifttiming 
             FROM workers;
        """)

        # Fetch all rows of the query result set
        rows = cur.fetchall()

        if rows:
            for row in rows:
                workers.append({
                    'workerid': row[0],
                    'name': row[1],
                    'contactnumber': row[2],
                    'workertype': row[3],
                    'shifttiming': row[4]
                })
        else:
            flash("No worker found.")

        cur.close()  # Close the cursor after use

        cur = conn.cursor()  # Create a new cursor

        # Execute the SELECT statement to fetch workers
        cur.execute("""
             select tenantid,flatid,description,requestdate from maintenancerequests
        """)

        # Fetch all rows of the query result set
        rows = cur.fetchall()

        if rows:
            for row in rows:
                requests.append({
                    'tenantid': row[0],
                    'flatid': row[1],
                    'description': row[2],
                    'requestdate': row[3],
                })
        else:
            flash("No request found.")

        cur.close()  # Close the cursor after use
    

    except (Exception, psycopg2.DatabaseError) as error:
        flash(f"Error occurred while fetching data: {error}")
        print("Error:", error)

    finally:
        if conn is not None:
            conn.close()  # Close the connection

    return render_template("worker_dashboard.html", workers=workers,requests=requests)

from flask import Flask, request, jsonify

@app1.route("/add_worker", methods=["POST"])
def add_worker():
    if request.method == "POST":
        # Get data from the JSON request
        data = request.get_json()
        workerid = data['workerid']
        reason = data['reason']
        num_days = data['num_days']

        try:
            # Connect to the PostgreSQL database
            conn = psycopg2.connect(database="apartments0", user="postgres", password="akshpsql", host="localhost", port="5432")
            cur = conn.cursor()

            # Insert worker data into the database
            cur.execute("""
                INSERT INTO worker_request (workerid, num_days, reason)
                VALUES (%s, %s, %s)
            """, (workerid, num_days, reason))
            
            # Commit the transaction
            conn.commit()

            # Respond with a success message
            return jsonify({"message": "Leave request submitted successfully!"})

        except (Exception, psycopg2.DatabaseError) as error:
            print(f"Error occurred while submitting leave request: {error}")
            return jsonify({"message": "Error submitting leave request."})

        finally:
            if conn:
                cur.close()
                conn.close()



@app1.route("/add_tenant", methods=["POST"])
def add_tenant():
    data = request.json
    tenantid = data.get("tenantid")
    username = data.get("username")
    contactinfo = data.get("contactinfo")
    email = data.get("email")
    password = data.get("password")
    rentamount = data.get("rentamount")
    startdate = data.get("startdate")
    enddate = data.get("enddate")
    leaseid=data.get("leaseid")
    flatid=data.get("flatid")
    
    try:
        # Connect to PostgreSQL database
        conn = psycopg2.connect(database="apartments0", user="postgres", password="akshpsql", host="localhost", port="5432")
        cur = conn.cursor()

       
       

        # Step 2: Insert tenant details into the tenants table, including the allocated flatid
        cur.execute("""
            INSERT INTO tenants (tenantid, username, contactinfo, email, password)
            VALUES (%s, %s, %s, %s, %s)
        """, (tenantid, username, contactinfo, email, password))

        # Step 3: Create a lease record for the tenant
        cur.execute("""
            INSERT INTO lease (leaseid, flatid, tenantid, startdate, enddate, rentamount)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (leaseid, flatid, tenantid, startdate, enddate, rentamount))

        # Step 4: Update the status of the flat to "Occupied"
        cur.execute("""
            UPDATE flat
            SET status = 'Occupied'
            WHERE flatid = %s
        """, (flatid,))

        # Commit the transaction
        conn.commit()
        response = {"message": "Tenant added and assigned to flat successfully!"}

    except Exception as e:
        print("Error:", e)
        response = {"message": "Failed to add tenant."}
        conn.rollback()  # Rollback in case of an error
    finally:
        cur.close()
        conn.close()

    return jsonify(response)

# Main entry point to run the Flask application
if __name__ == '__main__':
    app1.run(debug=True)
