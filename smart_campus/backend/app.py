from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
try:
    from .database import get_db_connection
except ImportError:
    from database import get_db_connection
import os
from decimal import Decimal, InvalidOperation


app = Flask(__name__)
CORS(app)


# =========================
# PROJECT DIRECTORIES
# =========================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

PAGES_DIR = os.path.join(BASE_DIR, "pages")
CSS_DIR = os.path.join(BASE_DIR, "css")
JS_DIR = os.path.join(BASE_DIR, "js")


# =========================
# SERVE FRONTEND FILES
# =========================

@app.route("/pages/<path:filename>")
def serve_pages(filename):
    return send_from_directory(
        PAGES_DIR,
        filename
    )


@app.route("/css/<path:filename>")
def serve_css(filename):
    return send_from_directory(
        CSS_DIR,
        filename
    )


@app.route("/js/<path:filename>")
def serve_js(filename):
    return send_from_directory(
        JS_DIR,
        filename
    )

@app.route("/test")
def test():
    return "Smart Campus test page is working!"


@app.route("/")
def home():
    return jsonify({
        "message": "Smart Campus Backend is Running!",
        "status": "success"
    })


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    identifier = str(data.get("identifier") or data.get("email") or data.get("register_number") or "").strip()
    password = data.get("password")

    if not identifier or not password:
        return jsonify({
            "status": "error",
            "message": "Email/register number and password are required"
        }), 400

    connection = None

    try:
        connection = get_db_connection()
        ensure_fee_tables(connection)

        with connection.cursor() as cursor:
            sql = """
                SELECT id, name, email, role, register_number
                FROM users
                WHERE (email = %s OR register_number = %s) AND password = %s
            """

            cursor.execute(sql, (identifier, identifier, password))
            user = cursor.fetchone()

        if user:
            return jsonify({
                "status": "success",
                "message": "Login successful",
                "user": user
            }), 200

        return jsonify({
            "status": "error",
            "message": "Invalid email or password"
        }), 401

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "Database error",
            "error": str(e)
        }), 500

    finally:
        if connection:
            connection.close()
        
# =========================
# ANNOUNCEMENTS API
# =========================

@app.route("/api/announcements", methods=["GET"])
def get_announcements():
    try:
        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            SELECT 
                a.id,
                a.title,
                a.message,
                a.posted_by,
                a.target_role,
                a.created_at,
                u.name AS posted_by_name
            FROM announcements a
            LEFT JOIN users u ON a.posted_by = u.id
            ORDER BY a.created_at DESC
        """)

        announcements = cursor.fetchall()

        cursor.close()
        db.close()

        result = []

        for announcement in announcements:
            result.append({
                "id": announcement["id"],
                "title": announcement["title"],
                "message": announcement["message"],
                "posted_by": announcement["posted_by"],
                "target_role": announcement["target_role"],
                "created_at": str(announcement["created_at"]),
                "posted_by_name": announcement["posted_by_name"]
            })

        return {
            "status": "success",
            "announcements": result
        }, 200

    except Exception as e:
        return {
            "status": "error",
            "message": "Database error",
            "error": str(e)
        }, 500

@app.route("/api/announcements", methods=["POST"])
def create_announcement():
    try:
        data = request.get_json()

        title = data.get("title")
        message = data.get("message")
        posted_by = data.get("posted_by")
        target_role = data.get("target_role", "all")

        if not title or not message or not posted_by:
            return {
                "status": "error",
                "message": "Title, message and posted_by are required"
            }, 400

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO announcements
            (title, message, posted_by, target_role)
            VALUES (%s, %s, %s, %s)
        """, (title, message, posted_by, target_role))

        db.commit()

        announcement_id = cursor.lastrowid

        cursor.close()
        db.close()

        return {
            "status": "success",
            "message": "Announcement created successfully",
            "announcement_id": announcement_id
        }, 201

    except Exception as e:
        return {
            "status": "error",
            "message": "Database error",
            "error": str(e)
        }, 500

# =========================
# UPDATE ANNOUNCEMENT
# =========================

    
@app.route("/api/announcements/<int:announcement_id>", methods=["PUT"])
def update_announcement(announcement_id):
    try:
        data = request.get_json()
        title = data.get("title")
        message = data.get("message")
        target_role = data.get("target_role")

        if not title or not message:
            return {
                "status": "error",
                "message": "Title and message are required"
            }, 400

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            UPDATE announcements
            SET title = %s,
                message = %s,
                target_role = %s
            WHERE id = %s
        """, (title, message, target_role, announcement_id))

        db.commit()

        if cursor.rowcount == 0:
            cursor.close()
            db.close()

            return {
                "status": "error",
                "message": "Announcement not found"
            }, 404

        cursor.close()
        db.close()

        return {
            "status": "success",
            "message": "Announcement updated successfully"
        }, 200

    except Exception as e:
        return {
            "status": "error",
            "message": "Database error",
            "error": str(e)
        }, 500


@app.route("/api/announcements/<int:announcement_id>", methods=["DELETE"])
def delete_announcement(announcement_id):
    try:
        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            DELETE FROM announcements
            WHERE id = %s
        """, (announcement_id,))

        db.commit()

        if cursor.rowcount == 0:
            cursor.close()
            db.close()

            return {
                "status": "error",
                "message": "Announcement not found"
            }, 404

        cursor.close()
        db.close()

        return {
            "status": "success",
            "message": "Announcement deleted successfully"
        }, 200

    except Exception as e:
        return {
            "status": "error",
            "message": "Database error",
            "error": str(e)
        }, 500

# =========================
# FEES AND PAYMENTS API
# =========================

def ensure_fee_tables(db):
    cursor = db.cursor()
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN register_number VARCHAR(50) UNIQUE")
        db.commit()
    except Exception as error:
        if "duplicate column" not in str(error).lower() and "1060" not in str(error):
            db.rollback()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_fees (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL UNIQUE,
            tuition_fee DECIMAL(10, 2) NOT NULL DEFAULT 0,
            examination_fee DECIMAL(10, 2) NOT NULL DEFAULT 0,
            library_fee DECIMAL(10, 2) NOT NULL DEFAULT 0,
            hostel_fee DECIMAL(10, 2) NOT NULL DEFAULT 0,
            due_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_student_fees_user FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    for column, definition in {
        "university": "VARCHAR(150) NOT NULL DEFAULT 'Dr. Manmohan Singh Bengaluru City University (BCU)'",
        "college": "VARCHAR(150) NOT NULL DEFAULT 'RJS First Grade College'",
        "course": "VARCHAR(50) NOT NULL DEFAULT 'BCA'",
        "academic_year": "VARCHAR(20) NOT NULL DEFAULT '2026-2027'",
        "semester": "VARCHAR(30) NOT NULL DEFAULT '5th Semester'",
        "other_fee": "DECIMAL(10, 2) NOT NULL DEFAULT 0"
    }.items():
        try:
            cursor.execute(f"ALTER TABLE student_fees ADD COLUMN {column} {definition}")
            db.commit()
        except Exception as error:
            if "duplicate column" not in str(error).lower() and "1060" not in str(error):
                db.rollback()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fee_payments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            amount DECIMAL(10, 2) NOT NULL,
            payment_method VARCHAR(30) NOT NULL,
            transaction_id VARCHAR(80) NOT NULL UNIQUE,
            status ENUM('success', 'failed', 'refund_requested', 'refunded') NOT NULL,
            failure_reason VARCHAR(255) NULL,
            paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_fee_payments_user FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    for column, definition in {
        "receipt_number": "VARCHAR(80) NULL UNIQUE",
        "refund_status": "ENUM('not_requested', 'requested', 'refunded', 'rejected') NOT NULL DEFAULT 'not_requested'"
    }.items():
        try:
            cursor.execute(f"ALTER TABLE fee_payments ADD COLUMN {column} {definition}")
            db.commit()
        except Exception as error:
            if "duplicate column" not in str(error).lower() and "1060" not in str(error):
                db.rollback()
    cursor.execute("UPDATE fee_payments SET receipt_number = transaction_id WHERE receipt_number IS NULL")
    db.commit()
    db.commit()
    cursor.close()


def fee_summary(row, payments):
    total = sum(float(row[key] or 0) for key in ("tuition_fee", "examination_fee", "library_fee", "hostel_fee", "other_fee"))
    paid = sum(float(payment["amount"] or 0) for payment in payments if payment["status"] in ("success", "refund_requested"))
    balance = max(total - paid, 0)
    from datetime import date
    due_date = str(row["due_date"])
    return {
        "fee_id": row["id"],
        "details": {"Tuition Fee": float(row["tuition_fee"]), "Examination Fee": float(row["examination_fee"]), "Library Fee": float(row["library_fee"]), "Hostel Fee": float(row["hostel_fee"]), "Other Fees": float(row["other_fee"])},
        "total_fee": total, "paid_amount": paid, "remaining_balance": balance, "due_date": due_date,
        "payment_status": "Paid" if balance == 0 else ("Overdue" if due_date < date.today().isoformat() else "Partially paid")
    }


@app.route("/api/students/<int:student_id>/fees", methods=["GET"])
def get_student_fees(student_id):
    db = None
    try:
        db = get_db_connection()
        ensure_fee_tables(db)
        cursor = db.cursor()
        cursor.execute("SELECT id, name, register_number FROM users WHERE id = %s AND role = 'student'", (student_id,))
        student = cursor.fetchone()
        if not student:
            return jsonify({"status": "error", "message": "Student account not found"}), 404
        cursor.execute("SELECT * FROM student_fees WHERE student_id = %s", (student_id,))
        fee = cursor.fetchone()
        if not fee:
            cursor.execute("INSERT INTO student_fees (student_id, tuition_fee, examination_fee, library_fee, hostel_fee, due_date) VALUES (%s, 70000, 5000, 3000, 7000, '2026-09-30')", (student_id,))
            db.commit()
            cursor.execute("SELECT * FROM student_fees WHERE student_id = %s", (student_id,))
            fee = cursor.fetchone()
        cursor.execute("SELECT id, amount, payment_method, transaction_id, receipt_number, status, refund_status, failure_reason, paid_at FROM fee_payments WHERE student_id = %s ORDER BY paid_at DESC", (student_id,))
        payments = cursor.fetchall()
        result = fee_summary(fee, payments)
        result["student_id"] = student["id"]
        result["student_name"] = student["name"]
        result["register_number"] = student["register_number"]
        result.update({key: fee[key] for key in ("university", "college", "course", "academic_year", "semester")})
        result["payments"] = [{**payment, "amount": float(payment["amount"]), "paid_at": str(payment["paid_at"]), "receipt_number": payment["receipt_number"] or payment["transaction_id"], "refund_status": payment["refund_status"]} for payment in payments]
        return jsonify({"status": "success", "fees": result})
    except Exception as error:
        return jsonify({"status": "error", "message": "Unable to load fee details", "error": str(error)}), 500
    finally:
        if db:
            db.close()


@app.route("/api/students/<int:student_id>/payments", methods=["POST"])
def create_fee_payment(student_id):
    db = None
    try:
        data = request.get_json(silent=True) or {}
        try:
            amount = Decimal(str(data.get("amount", ""))).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return jsonify({"status": "error", "message": "Enter a valid payment amount"}), 400
        if amount <= 0 or not data.get("payment_method"):
            return jsonify({"status": "error", "message": "Amount and payment method are required"}), 400
        db = get_db_connection()
        ensure_fee_tables(db)
        cursor = db.cursor()
        cursor.execute("SELECT * FROM student_fees WHERE student_id = %s FOR UPDATE", (student_id,))
        fee = cursor.fetchone()
        if not fee:
            return jsonify({"status": "error", "message": "Fee record not found"}), 404
        cursor.execute("SELECT COALESCE(SUM(amount), 0) AS paid FROM fee_payments WHERE student_id = %s AND status IN ('success', 'refund_requested')", (student_id,))
        paid = Decimal(str(cursor.fetchone()["paid"] or 0))
        total = sum((Decimal(str(fee[key])) for key in ("tuition_fee", "examination_fee", "library_fee", "hostel_fee", "other_fee")), Decimal("0"))
        if amount > total - paid:
            return jsonify({"status": "error", "message": "Payment exceeds the remaining balance"}), 400
        failed = bool(data.get("simulate_failure"))
        transaction_id = "SC-" + os.urandom(6).hex().upper()
        cursor.execute("INSERT INTO fee_payments (student_id, amount, payment_method, transaction_id, receipt_number, status, failure_reason) VALUES (%s, %s, %s, %s, %s, %s, %s)", (student_id, amount, data["payment_method"], transaction_id, transaction_id, "failed" if failed else "success", "Payment gateway declined the transaction" if failed else None))
        db.commit()
        return jsonify({"status": "success", "message": "Payment failed" if failed else "Payment successful", "transaction_id": transaction_id, "payment_status": "failed" if failed else "success"}), 201
    except Exception as error:
        if db:
            db.rollback()
        return jsonify({"status": "error", "message": "Payment could not be processed", "error": str(error)}), 500
    finally:
        if db:
            db.close()


@app.route("/api/payments/<int:payment_id>/refund", methods=["POST"])
def request_payment_refund(payment_id):
    db = None
    try:
        db = get_db_connection()
        ensure_fee_tables(db)
        cursor = db.cursor()
        cursor.execute("UPDATE fee_payments SET status = 'refund_requested', refund_status = 'requested' WHERE id = %s AND status = 'success'", (payment_id,))
        db.commit()
        if cursor.rowcount == 0:
            return jsonify({"status": "error", "message": "Only successful payments can be refunded"}), 400
        return jsonify({"status": "success", "message": "Refund request submitted"})
    except Exception as error:
        return jsonify({"status": "error", "message": "Refund request failed", "error": str(error)}), 500
    finally:
        if db:
            db.close()


@app.route("/api/fees/register/<path:register_number>", methods=["GET"])
def get_fees_by_register_number(register_number):
    db = None
    try:
        db = get_db_connection()
        ensure_fee_tables(db)
        cursor = db.cursor()
        cursor.execute("SELECT id FROM users WHERE UPPER(register_number) = %s AND role = 'student'", (register_number.strip().upper(),))
        student = cursor.fetchone()
        if not student:
            return jsonify({"status": "error", "message": "No student found for that register number"}), 404
        return get_student_fees(student["id"])
    except Exception as error:
        return jsonify({"status": "error", "message": "Register-number lookup failed", "error": str(error)}), 500
    finally:
        if db:
            db.close()
        
if __name__ == "__main__":
    app.run(debug=True)