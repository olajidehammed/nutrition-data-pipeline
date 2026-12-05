CREATE TABLE food (
 food_id TEXT PRIMARY KEY, food_name TEXT NOT NULL, food_group TEXT NOT NULL,
 energy_kcal REAL NOT NULL CHECK(energy_kcal>=0), protein_g REAL NOT NULL CHECK(protein_g>=0),
 fiber_g REAL NOT NULL CHECK(fiber_g>=0), iron_mg REAL NOT NULL CHECK(iron_mg>=0), calcium_mg REAL NOT NULL CHECK(calcium_mg>=0)
);
CREATE TABLE intake (
 record_id TEXT PRIMARY KEY, person_id TEXT NOT NULL, date TEXT NOT NULL,
 meal TEXT NOT NULL CHECK(meal IN ('Breakfast','Lunch','Dinner','Snack')),
 food_id TEXT NOT NULL REFERENCES food(food_id), grams REAL NOT NULL CHECK(grams>0 AND grams<=10000),
 energy_kcal REAL NOT NULL CHECK(energy_kcal>=0), protein_g REAL NOT NULL CHECK(protein_g>=0),
 fiber_g REAL NOT NULL CHECK(fiber_g>=0), iron_mg REAL NOT NULL CHECK(iron_mg>=0), calcium_mg REAL NOT NULL CHECK(calcium_mg>=0)
);
CREATE INDEX intake_person_date ON intake(person_id,date);
CREATE VIEW daily_totals AS SELECT person_id,date,COUNT(*) AS records, ROUND(SUM(grams),6) AS grams,
 ROUND(SUM(energy_kcal),6) AS energy_kcal,ROUND(SUM(protein_g),6) AS protein_g,ROUND(SUM(fiber_g),6) AS fiber_g,
 ROUND(SUM(iron_mg),6) AS iron_mg,ROUND(SUM(calcium_mg),6) AS calcium_mg FROM intake GROUP BY person_id,date;
CREATE VIEW food_group_totals AS SELECT food_group,COUNT(*) AS records,ROUND(SUM(grams),6) AS grams,
 ROUND(SUM(i.energy_kcal),6) AS energy_kcal,ROUND(SUM(i.protein_g),6) AS protein_g,ROUND(SUM(i.fiber_g),6) AS fiber_g,
 ROUND(SUM(i.iron_mg),6) AS iron_mg,ROUND(SUM(i.calcium_mg),6) AS calcium_mg FROM intake i JOIN food f USING(food_id) GROUP BY food_group;
