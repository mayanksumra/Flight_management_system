"""
Flight Management System - Terminal App
Requires:  pip install mysql-connector-python
Run the flight_management.sql script first to create the database.
"""

import getpass
import sys
from datetime import datetime

import mysql.connector
from mysql.connector import Error

# ---------- DATABASE CONNECTION ----------

DB_HOST = "localhost"
DB_USER = "root"
DB_NAME = "flight_management"


def connect():
    password = getpass.getpass(f"Enter MySQL password for '{DB_USER}': ")
    try:
        return mysql.connector.connect(
            host=DB_HOST, user=DB_USER, password=password, database=DB_NAME
        )
    except Error as e:
        print(f"Could not connect to database: {e}")
        sys.exit(1)


# ---------- HELPERS ----------

def print_table(rows, headers):
    """Print a list of tuples as a simple aligned table."""
    if not rows:
        print("  No records found.")
        return
    rows = [[str(c) if c is not None else "-" for c in r] for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    line = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    print(line)
    print("| " + " | ".join(h.ljust(w) for h, w in zip(headers, widths)) + " |")
    print(line)
    for r in rows:
        print("| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |")
    print(line)


def ask_int(prompt):
    try:
        return int(input(prompt).strip())
    except ValueError:
        print("  Please enter a valid number.")
        return None


def ask_datetime(prompt):
    try:
        return datetime.strptime(input(prompt).strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        print("  Invalid format. Use YYYY-MM-DD HH:MM")
        return None


FLIGHT_HEADERS = ["ID", "Flight", "Airline", "From", "To",
                  "Departs", "Arrives", "Seats Left", "Total", "Price"]


# ---------- FEATURES ----------

def view_flights(conn):
    cur = conn.cursor()
    cur.execute("SELECT * FROM flight_details ORDER BY departure_time")
    print_table(cur.fetchall(), FLIGHT_HEADERS)
    cur.close()


def search_flights(conn):
    src = input("From (airport code, e.g. DEL): ").strip().upper()
    dst = input("To   (airport code, e.g. BOM): ").strip().upper()
    date = input("Date (YYYY-MM-DD, or leave blank for any): ").strip()

    query = "SELECT * FROM flight_details WHERE source = %s AND destination = %s"
    params = [src, dst]
    if date:
        query += " AND DATE(departure_time) = %s"
        params.append(date)
    query += " ORDER BY departure_time"

    cur = conn.cursor()
    try:
        cur.execute(query, params)
        print_table(cur.fetchall(), FLIGHT_HEADERS)
    except Error as e:
        print(f"  Error: {e}")
    cur.close()


def view_passengers(conn):
    cur = conn.cursor()
    cur.execute("SELECT passenger_id, name, email, phone, passport_no FROM passenger")
    print_table(cur.fetchall(), ["ID", "Name", "Email", "Phone", "Passport"])
    cur.close()


def add_passenger(conn):
    name = input("Full name: ").strip()
    email = input("Email: ").strip()
    phone = input("Phone: ").strip()
    passport = input("Passport number: ").strip()
    if not name or not email or not passport:
        print("  Name, email and passport are required.")
        return
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO passenger (name, email, phone, passport_no) VALUES (%s,%s,%s,%s)",
            (name, email, phone, passport),
        )
        conn.commit()
        print(f"  Passenger added with ID {cur.lastrowid}")
    except Error as e:
        conn.rollback()
        print(f"  Could not add passenger: {e}")
    cur.close()


def book_ticket(conn):
    passenger_id = ask_int("Passenger ID: ")
    flight_id = ask_int("Flight ID: ")
    if passenger_id is None or flight_id is None:
        return

    cur = conn.cursor()
    try:
        cur.execute("SELECT 1 FROM passenger WHERE passenger_id = %s", (passenger_id,))
        if not cur.fetchone():
            print("  Passenger not found.")
            return

        # Lock the flight row so two bookings can't take the same seat
        cur.execute(
            "SELECT available_seats, total_seats, price FROM flight "
            "WHERE flight_id = %s FOR UPDATE", (flight_id,))
        flight = cur.fetchone()
        if not flight:
            print("  Flight not found.")
            conn.rollback()
            return
        available, total, price = flight
        if available <= 0:
            print("  Sorry, this flight is fully booked.")
            conn.rollback()
            return

        cur.execute(
            "SELECT 1 FROM booking WHERE flight_id=%s AND passenger_id=%s AND status='CONFIRMED'",
            (flight_id, passenger_id))
        if cur.fetchone():
            print("  This passenger already has a booking on this flight.")
            conn.rollback()
            return

        # Find lowest free seat number
        cur.execute(
            "SELECT seat_no FROM booking WHERE flight_id=%s AND status='CONFIRMED'",
            (flight_id,))
        taken = {r[0] for r in cur.fetchall()}
        seat = next(s for s in range(1, total + 1) if s not in taken)

        cur.execute(
            "INSERT INTO booking (flight_id, passenger_id, seat_no) VALUES (%s,%s,%s)",
            (flight_id, passenger_id, seat))
        booking_id = cur.lastrowid
        cur.execute(
            "UPDATE flight SET available_seats = available_seats - 1 WHERE flight_id = %s",
            (flight_id,))
        conn.commit()
        print(f"  Booking confirmed! Booking ID: {booking_id}, Seat: {seat}, Fare: Rs. {price}")
    except Error as e:
        conn.rollback()
        print(f"  Booking failed: {e}")
    finally:
        cur.close()


def cancel_booking(conn):
    booking_id = ask_int("Booking ID to cancel: ")
    if booking_id is None:
        return
    cur = conn.cursor()
    try:
        cur.execute("SELECT flight_id, status FROM booking WHERE booking_id = %s FOR UPDATE",
                    (booking_id,))
        row = cur.fetchone()
        if not row:
            print("  Booking not found.")
        elif row[1] == "CANCELLED":
            print("  Booking is already cancelled.")
        else:
            cur.execute(
                "UPDATE booking SET status='CANCELLED', seat_no=NULL WHERE booking_id=%s",
                (booking_id,))
            cur.execute(
                "UPDATE flight SET available_seats = available_seats + 1 WHERE flight_id=%s",
                (row[0],))
            conn.commit()
            print("  Booking cancelled successfully.")
            return
        conn.rollback()
    except Error as e:
        conn.rollback()
        print(f"  Cancellation failed: {e}")
    finally:
        cur.close()


def view_passenger_bookings(conn):
    passenger_id = ask_int("Passenger ID: ")
    if passenger_id is None:
        return
    cur = conn.cursor()
    cur.execute(
        """SELECT b.booking_id, p.name, f.flight_no, s.code, d.code,
                  f.departure_time, b.seat_no, b.status
           FROM booking b
           JOIN passenger p ON b.passenger_id = p.passenger_id
           JOIN flight f    ON b.flight_id = f.flight_id
           JOIN airport s   ON f.source_id = s.airport_id
           JOIN airport d   ON f.destination_id = d.airport_id
           WHERE b.passenger_id = %s
           ORDER BY b.booking_date""", (passenger_id,))
    print_table(cur.fetchall(),
                ["Booking", "Passenger", "Flight", "From", "To", "Departs", "Seat", "Status"])
    cur.close()


def flight_passenger_list(conn):
    flight_id = ask_int("Flight ID: ")
    if flight_id is None:
        return
    cur = conn.cursor()
    cur.execute(
        """SELECT b.seat_no, p.name, p.passport_no, p.phone
           FROM booking b JOIN passenger p ON b.passenger_id = p.passenger_id
           WHERE b.flight_id = %s AND b.status = 'CONFIRMED'
           ORDER BY b.seat_no""", (flight_id,))
    print_table(cur.fetchall(), ["Seat", "Name", "Passport", "Phone"])
    cur.close()


def add_flight(conn):
    print("  (Admin) Add a new flight")
    flight_no = input("Flight number (e.g. AI999): ").strip().upper()

    cur = conn.cursor()
    cur.execute("SELECT airline_id, name FROM airline")
    print_table(cur.fetchall(), ["ID", "Airline"])
    airline_id = ask_int("Airline ID: ")

    cur.execute("SELECT airport_id, code, city FROM airport")
    print_table(cur.fetchall(), ["ID", "Code", "City"])
    source_id = ask_int("Source airport ID: ")
    dest_id = ask_int("Destination airport ID: ")

    dep = ask_datetime("Departure (YYYY-MM-DD HH:MM): ")
    arr = ask_datetime("Arrival   (YYYY-MM-DD HH:MM): ")
    seats = ask_int("Total seats: ")
    try:
        price = float(input("Price: ").strip())
    except ValueError:
        print("  Invalid price.")
        cur.close()
        return

    if None in (airline_id, source_id, dest_id, dep, arr, seats):
        cur.close()
        return
    try:
        cur.execute(
            """INSERT INTO flight (flight_no, airline_id, source_id, destination_id,
               departure_time, arrival_time, total_seats, available_seats, price)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (flight_no, airline_id, source_id, dest_id, dep, arr, seats, seats, price))
        conn.commit()
        print(f"  Flight added with ID {cur.lastrowid}")
    except Error as e:
        conn.rollback()
        print(f"  Could not add flight: {e}")
    cur.close()


# ---------- MAIN MENU ----------

MENU = """
=========================================
       FLIGHT MANAGEMENT SYSTEM
=========================================
 1. View all flights
 2. Search flights
 3. View all passengers
 4. Register new passenger
 5. Book a ticket
 6. Cancel a booking
 7. View a passenger's bookings
 8. View passenger list of a flight
 9. Add a new flight (admin)
 0. Exit
-----------------------------------------"""

ACTIONS = {
    "1": view_flights,
    "2": search_flights,
    "3": view_passengers,
    "4": add_passenger,
    "5": book_ticket,
    "6": cancel_booking,
    "7": view_passenger_bookings,
    "8": flight_passenger_list,
    "9": add_flight,
}


def main():
    conn = connect()
    print("Connected to database successfully.")
    try:
        while True:
            print(MENU)
            choice = input("Enter your choice: ").strip()
            if choice == "0":
                print("Goodbye!")
                break
            action = ACTIONS.get(choice)
            if action:
                print()
                action(conn)
            else:
                print("Invalid choice, try again.")
    except KeyboardInterrupt:
        print("\nExiting...")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
