USE athletefit;

-- Predefined Meal Templates & Items for Running Athletes
-- Clean existing template items before reseeding
DELETE FROM meal_template_items;
DELETE FROM meal_templates;

-- 1. Runner's High Energy Oats Bowl
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (1, 'Runner High Energy Oats Bowl', 'Breakfast', 'Dry oats cooked with plain curd and sliced banana. Sustained low-GI complex carbs and protein.', 'All runners', 'Moderate / High training day');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(1, (SELECT id FROM foods WHERE food_name='Oats' LIMIT 1), 1.5, 1.0),
(1, (SELECT id FROM foods WHERE food_name='Banana' LIMIT 1), 1.0, 1.0),
(1, (SELECT id FROM foods WHERE food_name='Plain curd' LIMIT 1), 1.0, 1.0);

-- 2. Classic High Protein Runner Breakfast
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (2, 'Classic High Protein Runner Breakfast', 'Breakfast', 'Boiled eggs with toasted whole wheat bread and an orange for vitamin C and iron absorption.', 'Endurance & strength', 'Heavy training day');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(2, (SELECT id FROM foods WHERE food_name='Egg' LIMIT 1), 2.0, 1.0),
(2, (SELECT id FROM foods WHERE food_name='Whole wheat bread' LIMIT 1), 2.0, 1.0),
(2, (SELECT id FROM foods WHERE food_name='Orange' LIMIT 1), 1.0, 1.0);

-- 3. Light Endurance Poha Breakfast
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (3, 'Light Endurance Poha & Curd', 'Breakfast', 'Lightly spiced poha paired with protein-rich curd. Easy on stomach before long sessions.', 'All runners', 'Moderate training day');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(3, (SELECT id FROM foods WHERE food_name='Poha' LIMIT 1), 1.5, 1.0),
(3, (SELECT id FROM foods WHERE food_name='Plain curd' LIMIT 1), 1.0, 1.0);

-- 4. Idli & Sambar Breakfast
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (4, 'Idli with Vegetable Sambar', 'Breakfast', 'Steamed fermented idlis with lentil-vegetable sambar. Fermented gut-friendly carbs.', 'All runners', 'Moderate / Easy training day');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(4, (SELECT id FROM foods WHERE food_name='Idli' LIMIT 1), 2.0, 1.0),
(4, (SELECT id FROM foods WHERE food_name='Sambar' LIMIT 1), 1.5, 1.0);

-- 5. Pre-Run Quick Energy Snack
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (5, 'Pre-Run Fast Fuel Banana & Honey Toast', 'Pre-workout', 'Fast-digesting simple and complex carbohydrates 45-60 minutes before running.', 'Running athletes', 'High intensity / Tempo / Long run');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(5, (SELECT id FROM foods WHERE food_name='Whole wheat bread' LIMIT 1), 1.0, 1.0),
(5, (SELECT id FROM foods WHERE food_name='Honey' LIMIT 1), 1.0, 1.0),
(5, (SELECT id FROM foods WHERE food_name='Banana' LIMIT 1), 1.0, 1.0);

-- 6. Post-Run Fast Glycogen & Whey/Milk Shake
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (6, 'Post-Run Quick Milk & Banana Recovery', 'Post-workout', '3:1 Carb-to-protein ratio for rapid muscle glycogen restoration and protein synthesis within 30 min.', 'All runners', 'Any completed run');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(6, (SELECT id FROM foods WHERE food_name='Milk' LIMIT 1), 1.5, 1.0),
(6, (SELECT id FROM foods WHERE food_name='Banana' LIMIT 1), 1.0, 1.0);

-- 7. Chicken & White Rice Recovery Bowl
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (7, 'Lean Chicken & White Rice Bowl', 'Lunch', 'Tender chicken breast with easily digestible white rice and spinach for iron and nitrates.', 'Non-vegetarians', 'High volume / Hard workouts');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(7, (SELECT id FROM foods WHERE food_name='Chicken breast' LIMIT 1), 1.5, 1.0),
(7, (SELECT id FROM foods WHERE food_name='Cooked white rice' LIMIT 1), 1.5, 1.0),
(7, (SELECT id FROM foods WHERE food_name='Spinach cooked' LIMIT 1), 1.0, 1.0);

-- 8. Vegetarian Rice, Dal & Curd Lunch
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (8, 'Dal, Rice & Curd Complete Protein Lunch', 'Lunch', 'Classic Indian complete amino acid profile combining rice, yellow dal, and fresh probiotic curd.', 'Vegetarians', 'Moderate / High training day');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(8, (SELECT id FROM foods WHERE food_name='Cooked white rice' LIMIT 1), 1.5, 1.0),
(8, (SELECT id FROM foods WHERE food_name='Cooked dal' LIMIT 1), 1.5, 1.0),
(8, (SELECT id FROM foods WHERE food_name='Plain curd' LIMIT 1), 1.0, 1.0);

-- 9. Whole Wheat Roti, Dal & Paneer
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (9, 'Roti, Dal & Sauteed Paneer', 'Dinner', 'High-fiber rotis with slow-digesting casein from paneer for overnight muscular protein repair.', 'Vegetarians', 'Rest / Recovery / Moderate day');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(9, (SELECT id FROM foods WHERE food_name='Whole wheat roti' LIMIT 1), 3.0, 1.0),
(9, (SELECT id FROM foods WHERE food_name='Paneer' LIMIT 1), 1.0, 1.0),
(9, (SELECT id FROM foods WHERE food_name='Cooked dal' LIMIT 1), 1.0, 1.0);

-- 10. Omega-3 Fish Curry & Rice Dinner
INSERT INTO meal_templates (id, name, meal_type, description, suitable_for, training_day_type)
VALUES (10, 'Anti-Inflammatory Fish & Rice Dinner', 'Dinner', 'Fish curry providing anti-inflammatory omega-3 fatty acids, potassium, and lean protein.', 'Non-vegetarians', 'High intensity / Tempo / Race prep');

INSERT INTO meal_template_items (meal_template_id, food_id, quantity, serving_multiplier) VALUES
(10, (SELECT id FROM foods WHERE food_name='Fish curry' LIMIT 1), 1.0, 1.0),
(10, (SELECT id FROM foods WHERE food_name='Cooked brown rice' LIMIT 1), 1.5, 1.0),
(10, (SELECT id FROM foods WHERE food_name='Mixed vegetables' LIMIT 1), 1.0, 1.0);
