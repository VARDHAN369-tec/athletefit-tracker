-- AthleteFit Local MySQL Database Schema
-- Academic / Localhost Running Athlete Performance & Nutrition Platform

CREATE DATABASE IF NOT EXISTS athletefit CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE athletefit;

-- 1. Users table (Simple local authentication)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    token VARCHAR(128) UNIQUE NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Athletes table (Sport is Running)
CREATE TABLE IF NOT EXISTS athletes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    age INT NULL,
    gender VARCHAR(30) NULL,
    height_cm DECIMAL(6,2) NULL,
    weight_kg DECIMAL(6,2) NOT NULL DEFAULT 70.00,
    sport VARCHAR(30) NOT NULL DEFAULT 'Running',
    running_event VARCHAR(60) NULL,
    running_goal VARCHAR(60) NOT NULL DEFAULT 'endurance',
    dietary_preference VARCHAR(60) NULL,
    allergies TEXT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. Daily Morning Check-in table
CREATE TABLE IF NOT EXISTS daily_checkins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    athlete_id INT NOT NULL,
    date DATE NOT NULL,
    mood INT NOT NULL,
    sleep_hours DECIMAL(4,2) NOT NULL,
    sleep_quality INT NOT NULL,
    recovery INT NOT NULL,
    energy INT NOT NULL,
    motivation INT NOT NULL DEFAULT 5,
    stress INT NOT NULL,
    soreness INT NOT NULL,
    fatigue INT NOT NULL DEFAULT 0,
    pain INT NOT NULL DEFAULT 0,
    injury BOOLEAN NOT NULL DEFAULT FALSE,
    rest_requirement INT NOT NULL DEFAULT 0,
    readiness_score INT NULL,
    recovery_score INT NULL,
    UNIQUE KEY uq_checkin_day (athlete_id, date),
    FOREIGN KEY (athlete_id) REFERENCES athletes(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 4. Predefined Foods database
CREATE TABLE IF NOT EXISTS foods (
    id INT AUTO_INCREMENT PRIMARY KEY,
    food_name VARCHAR(160) NOT NULL,
    category VARCHAR(80) NOT NULL,
    serving_description VARCHAR(120) NOT NULL,
    serving_quantity DECIMAL(8,2) NOT NULL,
    serving_unit VARCHAR(30) NOT NULL,
    calories DECIMAL(8,2) NOT NULL,
    protein_g DECIMAL(8,2) NOT NULL,
    carbohydrates_g DECIMAL(8,2) NOT NULL,
    fat_g DECIMAL(8,2) NOT NULL,
    fiber_g DECIMAL(8,2) NULL,
    sugar_g DECIMAL(8,2) NULL,
    calcium_mg DECIMAL(8,2) NULL,
    iron_mg DECIMAL(8,2) NULL,
    magnesium_mg DECIMAL(8,2) NULL,
    potassium_mg DECIMAL(8,2) NULL,
    sodium_mg DECIMAL(8,2) NULL,
    zinc_mg DECIMAL(8,2) NULL,
    vitamin_d_mcg DECIMAL(8,2) NULL,
    vitamin_c_mg DECIMAL(8,2) NULL,
    vitamin_b12_mcg DECIMAL(8,2) NULL,
    folate_mcg DECIMAL(8,2) NULL,
    cholesterol_mg DECIMAL(8,2) NULL,
    saturated_fat_g DECIMAL(8,2) NULL,
    INDEX idx_food_name (food_name),
    INDEX idx_food_category (category)
) ENGINE=InnoDB;

-- 5. Predefined Meal Templates
CREATE TABLE IF NOT EXISTS meal_templates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    meal_type VARCHAR(60) NOT NULL,
    description TEXT NULL,
    suitable_for VARCHAR(120) NULL,
    training_day_type VARCHAR(60) NULL
) ENGINE=InnoDB;

-- 6. Items in Predefined Meal Templates
CREATE TABLE IF NOT EXISTS meal_template_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    meal_template_id INT NOT NULL,
    food_id INT NOT NULL,
    quantity DECIMAL(8,2) NOT NULL DEFAULT 1.00,
    serving_multiplier DECIMAL(8,2) NOT NULL DEFAULT 1.00,
    FOREIGN KEY (meal_template_id) REFERENCES meal_templates(id) ON DELETE CASCADE,
    FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 7. Athlete Meal Logs
CREATE TABLE IF NOT EXISTS meal_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    athlete_id INT NOT NULL,
    date DATE NOT NULL,
    meal_type VARCHAR(60) NOT NULL,
    notes TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (athlete_id) REFERENCES athletes(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 8. Meal Log Items
CREATE TABLE IF NOT EXISTS meal_log_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    meal_log_id INT NOT NULL,
    food_id INT NOT NULL,
    quantity DECIMAL(8,2) NOT NULL DEFAULT 1.00,
    serving_multiplier DECIMAL(8,2) NOT NULL DEFAULT 1.00,
    FOREIGN KEY (meal_log_id) REFERENCES meal_logs(id) ON DELETE CASCADE,
    FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 9. Hydration Tracking
CREATE TABLE IF NOT EXISTS hydration (
    id INT AUTO_INCREMENT PRIMARY KEY,
    athlete_id INT NOT NULL,
    date DATE NOT NULL,
    amount_ml DECIMAL(8,2) NOT NULL,
    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (athlete_id) REFERENCES athletes(id) ON DELETE CASCADE,
    INDEX idx_hydration_date (athlete_id, date)
) ENGINE=InnoDB;

-- 10. Running Activities
CREATE TABLE IF NOT EXISTS running_activities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    athlete_id INT NOT NULL,
    date DATE NOT NULL,
    start_time VARCHAR(10) NULL,
    duration_minutes DECIMAL(8,2) NOT NULL,
    distance_km DECIMAL(8,2) NULL,
    average_pace DECIMAL(8,2) NULL,
    average_speed DECIMAL(8,2) NULL,
    rpe INT NOT NULL,
    calories_burned DECIMAL(8,2) NULL,
    elevation_gain DECIMAL(8,2) NULL,
    workout_type VARCHAR(50) NOT NULL,
    notes TEXT NULL,
    FOREIGN KEY (athlete_id) REFERENCES athletes(id) ON DELETE CASCADE,
    INDEX idx_running_date (athlete_id, date)
) ENGINE=InnoDB;

-- 11. Predefined Running Workout Plans
CREATE TABLE IF NOT EXISTS running_workout_plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    workout_type VARCHAR(50) NOT NULL UNIQUE,
    goal VARCHAR(60) NOT NULL,
    difficulty VARCHAR(30) NOT NULL,
    duration_minutes INT NOT NULL,
    distance_km DECIMAL(8,2) NULL,
    warmup TEXT NOT NULL,
    main_workout TEXT NOT NULL,
    cooldown TEXT NOT NULL,
    target_rpe VARCHAR(20) NOT NULL,
    description TEXT NOT NULL
) ENGINE=InnoDB;

-- 12. Performance Tracking
CREATE TABLE IF NOT EXISTS performance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    athlete_id INT NOT NULL,
    date DATE NOT NULL,
    metric VARCHAR(60) NOT NULL,
    value DECIMAL(10,2) NOT NULL,
    unit VARCHAR(30) NOT NULL,
    notes TEXT NULL,
    FOREIGN KEY (athlete_id) REFERENCES athletes(id) ON DELETE CASCADE,
    INDEX idx_perf_date (athlete_id, date)
) ENGINE=InnoDB;

-- 13. Daily Metrics Aggregation
CREATE TABLE IF NOT EXISTS daily_metrics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    athlete_id INT NOT NULL,
    date DATE NOT NULL,
    metric VARCHAR(60) NOT NULL,
    value DECIMAL(10,2) NOT NULL,
    UNIQUE KEY uq_metric_day (athlete_id, date, metric),
    FOREIGN KEY (athlete_id) REFERENCES athletes(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 14. Recommendations History
CREATE TABLE IF NOT EXISTS recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    athlete_id INT NOT NULL,
    date DATE NOT NULL,
    category VARCHAR(60) NOT NULL,
    recommendation TEXT NOT NULL,
    reason TEXT NOT NULL,
    priority VARCHAR(20) NOT NULL,
    source_metrics JSON NULL,
    FOREIGN KEY (athlete_id) REFERENCES athletes(id) ON DELETE CASCADE,
    INDEX idx_rec_date (athlete_id, date)
) ENGINE=InnoDB;

-- 15. Athlete Health Information (Confidential Athlete Health Records)
CREATE TABLE IF NOT EXISTS athlete_health (
    id INT AUTO_INCREMENT PRIMARY KEY,
    athlete_id INT NOT NULL UNIQUE,
    date_of_birth DATE NULL,
    training_level VARCHAR(40) NULL,
    playing_position VARCHAR(60) NULL,
    body_fat_percentage DECIMAL(5,2) NULL,
    lean_body_mass_kg DECIMAL(6,2) NULL,
    waist_circumference_cm DECIMAL(6,2) NULL,
    other_measurements TEXT NULL,
    existing_injuries TEXT NULL,
    injury_affected_area VARCHAR(100) NULL,
    injury_status VARCHAR(50) NULL,
    injury_date DATE NULL,
    exercise_restrictions TEXT NULL,
    has_activity_restrictions BOOLEAN NOT NULL DEFAULT FALSE,
    current_pain_limitations TEXT NULL,
    medical_conditions TEXT NULL,
    medications TEXT NULL,
    emergency_contact VARCHAR(150) NULL,
    baseline_sleep_hours DECIMAL(4,2) NULL,
    baseline_sleep_quality INT NULL,
    baseline_recovery_level INT NULL,
    baseline_fatigue_level INT NULL,
    baseline_muscle_soreness INT NULL,
    baseline_stress_level INT NULL,
    fitness_goals JSON NULL,
    fitness_goal_details TEXT NULL,
    food_allergies TEXT NULL,
    food_intolerances TEXT NULL,
    dietary_restrictions TEXT NULL,
    avoid_foods TEXT NULL,
    is_profile_completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (athlete_id) REFERENCES athletes(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 16. Athlete Consents & Privacy Tracking
CREATE TABLE IF NOT EXISTS athlete_consents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    athlete_id INT NOT NULL,
    consent_purpose VARCHAR(120) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'granted',
    consented_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    withdrawn_at DATETIME NULL,
    FOREIGN KEY (athlete_id) REFERENCES athletes(id) ON DELETE CASCADE,
    INDEX idx_consent_athlete (athlete_id)
) ENGINE=InnoDB;
