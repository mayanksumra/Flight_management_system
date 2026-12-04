-- ============================================
-- Flight Management System - MySQL Database
-- ============================================

DROP DATABASE IF EXISTS flight_management;
CREATE DATABASE flight_management;
USE flight_management;

-- ---------- TABLES ----------

CREATE TABLE airline (
    airline_id INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    code       CHAR(2) NOT NULL UNIQUE
);

CREATE TABLE airport (
    airport_id INT AUTO_INCREMENT PRIMARY KEY,
    code       CHAR(3) NOT NULL UNIQUE,
    name       VARCHAR(100) NOT NULL,
    city       VARCHAR(50) NOT NULL,
    country    VARCHAR(50) NOT NULL
);

CREATE TABLE flight (
    flight_id       INT AUTO_INCREMENT PRIMARY KEY,
    flight_no       VARCHAR(10) NOT NULL UNIQUE,
    airline_id      INT NOT NULL,
    source_id       INT NOT NULL,
    destination_id  INT NOT NULL,
    departure_time  DATETIME NOT NULL,
    arrival_time    DATETIME NOT NULL,
    total_seats     INT NOT NULL CHECK (total_seats > 0),
    available_seats INT NOT NULL CHECK (available_seats >= 0),
    price           DECIMAL(10,2) NOT NULL CHECK (price > 0),
    FOREIGN KEY (airline_id)     REFERENCES airline(airline_id),
    FOREIGN KEY (source_id)      REFERENCES airport(airport_id),
    FOREIGN KEY (destination_id) REFERENCES airport(airport_id),
    CHECK (source_id <> destination_id),
    CHECK (arrival_time > departure_time)
);

CREATE TABLE passenger (
    passenger_id INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    email        VARCHAR(100) NOT NULL UNIQUE,
    phone        VARCHAR(15),
    passport_no  VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE booking (
    booking_id   INT AUTO_INCREMENT PRIMARY KEY,
    flight_id    INT NOT NULL,
    passenger_id INT NOT NULL,
    seat_no      INT NULL,  -- NULL when booking is cancelled (frees the seat)
    booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status       ENUM('CONFIRMED','CANCELLED') NOT NULL DEFAULT 'CONFIRMED',
    FOREIGN KEY (flight_id)    REFERENCES flight(flight_id),
    FOREIGN KEY (passenger_id) REFERENCES passenger(passenger_id),
    UNIQUE (flight_id, seat_no)
);

-- ---------- VIEW ----------

CREATE VIEW flight_details AS
SELECT f.flight_id, f.flight_no, al.name AS airline,
       s.code AS source, d.code AS destination,
       f.departure_time, f.arrival_time,
       f.available_seats, f.total_seats, f.price
FROM flight f
JOIN airline al ON f.airline_id = al.airline_id
JOIN airport s  ON f.source_id = s.airport_id
JOIN airport d  ON f.destination_id = d.airport_id;

-- ---------- SAMPLE DATA ----------

INSERT INTO airline (name, code) VALUES
('Air India', 'AI'),
('IndiGo', '6E'),
('Vistara', 'UK'),
('SpiceJet', 'SG');

INSERT INTO airport (code, name, city, country) VALUES
('DEL', 'Indira Gandhi International Airport', 'Delhi', 'India'),
('BOM', 'Chhatrapati Shivaji Maharaj International Airport', 'Mumbai', 'India'),
('BLR', 'Kempegowda International Airport', 'Bengaluru', 'India'),
('MAA', 'Chennai International Airport', 'Chennai', 'India'),
('CCU', 'Netaji Subhas Chandra Bose International Airport', 'Kolkata', 'India'),
('HYD', 'Rajiv Gandhi International Airport', 'Hyderabad', 'India');

INSERT INTO flight (flight_no, airline_id, source_id, destination_id,
                    departure_time, arrival_time, total_seats, available_seats, price) VALUES
('AI101', 1, 1, 2, '2026-12-20 06:00:00', '2026-12-20 08:10:00', 5, 5, 5500.00),
('6E202', 2, 1, 3, '2026-12-20 09:30:00', '2026-12-20 12:15:00', 5, 5, 6200.00),
('UK303', 3, 2, 1, '2026-12-21 14:00:00', '2026-12-21 16:10:00', 5, 5, 5800.00),
('SG404', 4, 3, 4, '2026-12-22 07:45:00', '2026-12-22 08:50:00', 5, 5, 3200.00),
('AI505', 1, 5, 1, '2026-12-23 18:00:00', '2026-12-23 20:20:00', 5, 5, 5100.00),
('6E606', 2, 6, 2, '2026-12-24 11:00:00', '2026-12-24 12:35:00', 5, 5, 4100.00);

INSERT INTO passenger (name, email, phone, passport_no) VALUES
('Rahul Sharma', 'rahul@example.com', '9876543210', 'P1234567'),
('Priya Singh',  'priya@example.com', '9123456780', 'P7654321');
