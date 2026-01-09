-- Create payments table to track payment history
CREATE TABLE payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    payment_date DATE NOT NULL,
    due_date DATE NOT NULL,
    status ENUM('Paid', 'Pending', 'Overdue') DEFAULT 'Pending',
    payment_method VARCHAR(50),
    notes VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE,
    INDEX idx_member_id (member_id),
    INDEX idx_due_date (due_date),
    INDEX idx_status (status)
);

-- Add last_payment_date column to members table if it doesn't exist
ALTER TABLE members ADD COLUMN last_payment_date DATE DEFAULT NULL;
ALTER TABLE members ADD COLUMN next_due_date DATE DEFAULT NULL;
