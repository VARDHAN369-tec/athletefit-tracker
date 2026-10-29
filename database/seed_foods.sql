USE athletefit;

-- Predefined Verified Food Database (30 items with complete macro & micronutrients)
INSERT INTO foods (food_name,category,serving_description,serving_quantity,serving_unit,calories,protein_g,carbohydrates_g,fat_g,fiber_g,sugar_g,calcium_mg,iron_mg,magnesium_mg,potassium_mg,sodium_mg,zinc_mg,vitamin_d_mcg,vitamin_c_mg,vitamin_b12_mcg,folate_mcg,cholesterol_mg,saturated_fat_g) VALUES
('Oats','cereal','half cup dry',40,'g',150,5.0,27.0,3.0,4.0,0.4,21,1.8,55,144,2,1.3,0,0,0,22,0,0.5),
('Banana','fruit','one medium',118,'g',105,1.3,27.0,0.4,3.1,14.4,6,0.3,32,422,1,0.2,0,10.3,0,24,0,0.1),
('Plain curd','dairy','one cup',245,'g',149,8.5,11.4,8.0,0,11.4,296,0.1,29,380,113,1.4,0.2,0,0.9,29,32,5.2),
('Egg','protein','one large',50,'g',72,6.3,0.4,4.8,0,0.2,28,0.9,6,69,71,0.6,1.1,0,0.5,22,186,1.6),
('Milk','dairy','one cup',244,'g',149,7.7,11.7,8.0,0,12.3,276,0.1,24,322,105,0.9,2.9,0,1.1,12,24,5.0),
('Cooked white rice','grain','one cup',158,'g',205,4.3,44.5,0.4,0.6,0.1,19,1.9,19,55,1,0.8,0,0,0,153,0,0.1),
('Cooked brown rice','grain','one cup',195,'g',216,5.0,44.8,1.8,3.5,0.7,20,0.8,84,84,10,1.2,0,0,0,8,0,0.4),
('Cooked dal','legume','one cup',198,'g',230,17.9,39.9,0.8,15.6,3.6,37,6.6,71,731,4,2.5,0,1.5,0,358,0,0.1),
('Paneer','dairy','100 grams',100,'g',265,18.3,1.2,20.8,0,1.2,714,0.2,8,104,18,2.0,0.5,0,1.1,18,89,13.0),
('Chicken breast','protein','100 grams cooked',100,'g',165,31.0,0,3.6,0,0,15,1.0,29,256,74,1.0,0.1,0,0.3,4,85,1.0),
('Whole wheat roti','grain','one medium',40,'g',120,3.6,22.0,2.0,3.0,0.4,10,1.1,31,94,108,0.8,0,0,0,18,0,0.3),
('Poha','grain','one cup cooked',158,'g',250,5.2,52.0,2.2,2.0,1.4,20,2.0,26,120,380,0.7,0,4.0,0,12,0,0.4),
('Orange','fruit','one medium',131,'g',62,1.2,15.4,0.2,3.1,12.2,52,0.1,13,237,0,0.1,0,70.0,0,39,0,0),
('Apple','fruit','one medium',182,'g',95,0.5,25.0,0.3,4.4,19.0,11,0.2,9,195,2,0.1,0,8.4,0,5,0,0.1),
('Sweet potato','vegetable','one medium baked',114,'g',103,2.3,23.6,0.2,3.8,7.4,43,0.8,31,542,41,0.4,0,22.3,0,13,0,0.1),
('Cooked chickpeas','legume','one cup',164,'g',269,14.5,45.0,4.2,12.5,7.9,80,4.7,79,477,11,2.5,0,2.1,0,282,0,0.4),
('Sambar','legume','one cup',200,'g',130,5.5,18.0,4.0,4.5,2.5,45,1.8,35,320,410,1.1,0,8.0,0,42,0,0.8),
('Idli','grain','two pieces',100,'g',130,4.0,26.0,0.8,1.8,0.2,18,0.9,18,65,190,0.6,0,0,0,14,0,0.2),
('Upma','grain','one cup cooked',160,'g',210,4.5,36.0,5.5,2.8,1.2,24,1.4,22,110,320,0.7,0,3.5,0,16,0,1.1),
('Tofu','protein','100 grams',100,'g',83,10.0,1.9,5.3,1.2,0.6,282,1.6,37,121,12,0.8,0,0.1,0,19,0,0.8),
('Peanut butter','spread','two tablespoons',32,'g',190,8.0,7.0,16.0,2.0,3.0,17,0.6,54,208,140,0.9,0,0,0,24,0,3.3),
('Almonds','nuts','one handful (28g)',28,'g',164,6.0,6.1,14.2,3.5,1.2,76,1.1,77,208,1,0.9,0,0,0,12,0,1.1),
('Chia seeds','seeds','one tablespoon',12,'g',58,2.0,5.0,3.7,4.1,0,75,0.9,40,49,2,0.6,0,0.2,0,6,0,0.4),
('Spinach cooked','vegetable','one cup',180,'g',41,5.3,6.7,0.5,4.3,0.8,245,6.4,157,839,126,1.4,0,17.6,0,263,0,0.1),
('Mixed vegetables','vegetable','one cup',150,'g',75,2.6,15.2,0.4,4.2,4.8,42,1.0,26,290,55,0.5,0,18.5,0,38,0,0.1),
('Honey','sweetener','one tablespoon',21,'g',64,0.1,17.3,0,0.1,17.2,1,0.1,1,11,1,0.1,0,0.1,0,0,0,0),
('Whole wheat bread','grain','one slice',35,'g',80,3.9,13.8,1.1,1.9,1.4,30,0.9,23,69,130,0.5,0,0,0,14,0,0.2),
('Greek yogurt','dairy','one cup',200,'g',146,19.9,7.8,3.8,0,7.0,230,0.1,22,282,72,1.2,0,0,1.5,14,15,2.4),
('Salmon cooked','protein','100 grams',100,'g',206,22.1,0,12.3,0,0,12,0.5,29,384,61,0.5,11.0,0,3.2,25,63,2.5),
('Fish curry','protein','one cup',200,'g',210,18.5,4.5,13.0,1.2,0.8,45,1.2,38,420,380,1.0,2.5,4.0,2.1,22,55,3.0)
ON DUPLICATE KEY UPDATE
category=VALUES(category), serving_description=VALUES(serving_description), serving_quantity=VALUES(serving_quantity),
calories=VALUES(calories), protein_g=VALUES(protein_g), carbohydrates_g=VALUES(carbohydrates_g), fat_g=VALUES(fat_g);
