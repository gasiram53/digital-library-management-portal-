-- Active: 1787312866788@@127.0.0.1@3307@college

CREATE DATABASE IF NOT EXISTS library_db;
USE library_db;

CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS authors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL UNIQUE,
    biography TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 1. Users table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    username VARCHAR(80) UNIQUE,
    email VARCHAR(120) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'staff', 'student') NOT NULL DEFAULT 'student',
    department VARCHAR(120) NULL,
    roll_number VARCHAR(50) NULL,
    course VARCHAR(120) NULL,
    study_year VARCHAR(40) NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    failed_login_attempts INT NOT NULL DEFAULT 0,
    locked_until DATETIME NULL,
    phone VARCHAR(20),
    address TEXT,
    profile_photo VARCHAR(255) NULL,
    last_login_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_roll_number (roll_number)
) ENGINE=InnoDB;

-- 2. Books table
CREATE TABLE IF NOT EXISTS books (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    author VARCHAR(150) NOT NULL,
    isbn VARCHAR(30) UNIQUE,
    category VARCHAR(100),
    publisher VARCHAR(150),
    publication_year INT,
    total_copies INT NOT NULL DEFAULT 1,
    available_copies INT NOT NULL DEFAULT 1,
    barcode VARCHAR(80) UNIQUE NULL,
    category_id INT NULL,
    author_id INT NULL,
    shelf_number VARCHAR(50),
    description TEXT,
    language VARCHAR(80) NULL,
    ebook_path VARCHAR(255) NULL,
    cover_path VARCHAR(255) NULL,
    lost_copies INT NOT NULL DEFAULT 0,
    damaged_copies INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_books_title (title),
    INDEX idx_books_author_name (author),
    INDEX idx_books_category_name (category),
    INDEX idx_books_availability (available_copies),
    CONSTRAINT fk_books_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
    CONSTRAINT fk_books_author FOREIGN KEY (author_id) REFERENCES authors(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 3. Book issue table
CREATE TABLE IF NOT EXISTS issues (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    book_id INT NOT NULL,
    issued_by INT NULL,
    issue_date DATE NOT NULL,
    due_date DATE NOT NULL,
    status ENUM('Issued', 'Returned', 'Overdue')
        DEFAULT 'Issued',
    remarks TEXT NULL,
    updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_issues_student_status_due (student_id, status, due_date),
    INDEX idx_issues_book_status (book_id, status),
    FOREIGN KEY (student_id) REFERENCES users(id),
    FOREIGN KEY (book_id) REFERENCES books(id),
    FOREIGN KEY (issued_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 4. Book returns table
CREATE TABLE IF NOT EXISTS returns (
    id INT AUTO_INCREMENT PRIMARY KEY,
    issue_id INT NOT NULL UNIQUE,
    return_date DATE NOT NULL,
    fine_amount DECIMAL(10,2) DEFAULT 0,
    FOREIGN KEY (issue_id) REFERENCES issues(id)
) ENGINE=InnoDB;

-- 5. Reservations table
CREATE TABLE IF NOT EXISTS reservations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    book_id INT NOT NULL,
    reservation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('Pending', 'Approved', 'Cancelled')
        DEFAULT 'Pending',
    queue_position INT NOT NULL DEFAULT 0,
    INDEX idx_reservations_waitlist (book_id, status, reservation_date),
    FOREIGN KEY (student_id) REFERENCES users(id),
    FOREIGN KEY (book_id) REFERENCES books(id)
) ENGINE=InnoDB;

-- 6. Fines table
CREATE TABLE IF NOT EXISTS fines (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    issue_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    paid_amount DECIMAL(10,2) DEFAULT 0,
    status ENUM('Unpaid', 'Partially Paid', 'Paid')
        DEFAULT 'Unpaid',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_fines_student_status (student_id, status),
    FOREIGN KEY (student_id) REFERENCES users(id),
    FOREIGN KEY (issue_id) REFERENCES issues(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS library_settings (
    setting_key VARCHAR(80) PRIMARY KEY,
    setting_value VARCHAR(500) NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS staff_permissions (
    user_id INT PRIMARY KEY,
    can_manage_books TINYINT(1) NOT NULL DEFAULT 1,
    can_manage_students TINYINT(1) NOT NULL DEFAULT 0,
    can_manage_loans TINYINT(1) NOT NULL DEFAULT 1,
    can_manage_fines TINYINT(1) NOT NULL DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fine_payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fine_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    reference VARCHAR(120),
    recorded_by INT NULL,
    paid_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_fine_payments_fine_date (fine_id, paid_at),
    FOREIGN KEY (fine_id) REFERENCES fines(id),
    FOREIGN KEY (recorded_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS favorite_books (
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, book_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS book_reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    rating TINYINT NOT NULL,
    review_text TEXT,
    is_approved TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_review_user_book (user_id, book_id),
    CONSTRAINT chk_review_rating CHECK (rating BETWEEN 1 AND 5),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notifications (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(180) NOT NULL,
    message TEXT NOT NULL,
    kind VARCHAR(40) NOT NULL DEFAULT 'info',
    read_at DATETIME NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_notifications_user_created (user_id, created_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS support_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    subject VARCHAR(180) NOT NULL,
    message TEXT NOT NULL,
    request_type ENUM('Support','Feedback') NOT NULL DEFAULT 'Support',
    status ENUM('Open','In Progress','Closed') NOT NULL DEFAULT 'Open',
    response TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_support_status_created (status, created_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(80) NOT NULL,
    entity_id VARCHAR(80) NULL,
    details JSON NULL,
    ip_address VARCHAR(45) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_created (created_at),
    INDEX idx_audit_entity (entity_type, entity_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS inventory_events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    book_id INT NOT NULL,
    user_id INT NULL,
    event_type ENUM('Lost','Damaged','Found','Repaired','Stock Added') NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    fine_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
    notes TEXT,
    resolved TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_inventory_book_created (book_id, created_at),
    FOREIGN KEY (book_id) REFERENCES books(id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reading_events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    event_type ENUM('Issued','Returned','Downloaded','Viewed') NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_reading_user_created (user_id, created_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version VARCHAR(120) PRIMARY KEY,
    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Sample books
INSERT IGNORE INTO books
(title, author, isbn, category, publisher,
 publication_year, total_copies, available_copies,
 shelf_number, description)
VALUES
('Python Programming', 'John Smith', 'ISBN001',
 'Programming', 'Tech Publications', 2024, 10, 10,
 'A1', 'Introduction to Python programming'),

('Database Management Systems', 'Raghu Ramakrishnan',
 'ISBN002', 'Database', 'McGraw Hill', 2023, 8, 8,
 'B2', 'Database concepts and SQL'),

('Computer Networks', 'Andrew S. Tanenbaum',
 'ISBN003', 'Networking', 'Pearson', 2022, 5, 5,
 'C1', 'Computer networking fundamentals');

INSERT IGNORE INTO categories (name)
SELECT DISTINCT TRIM(category) FROM books WHERE category IS NOT NULL AND TRIM(category) <> '';
INSERT IGNORE INTO authors (name)
SELECT DISTINCT TRIM(author) FROM books WHERE author IS NOT NULL AND TRIM(author) <> '';
UPDATE books b JOIN categories c ON c.name = TRIM(b.category) SET b.category_id = c.id WHERE b.category_id IS NULL;
UPDATE books b JOIN authors a ON a.name = TRIM(b.author) SET b.author_id = a.id WHERE b.author_id IS NULL;

INSERT IGNORE INTO library_settings (setting_key, setting_value) VALUES
('loan_days', '14'), ('max_active_loans', '5'), ('fine_per_day', '1.00'),
('max_reservations', '5'), ('reservation_hold_days', '3'), ('library_name', 'Digital Library');
