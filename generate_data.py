"""Create fictional food and intake data. Nutrient values are illustrative only."""
import csv
import random
from pathlib import Path
ROOT = Path(__file__).resolve().parent
FOODS = [
    ('F01','Cooked rice','Grains',130,2.7,0.4,0.2,10),
    ('F02','Cooked beans','Legumes',125,8.5,6.1,2.1,40),
    ('F03','Cooked yam','Roots',115,1.5,3.5,0.5,15),
    ('F04','Cooked leafy greens','Vegetables',35,2.8,3.2,1.6,100),
    ('F05','Orange','Fruit',47,0.9,2.4,0.1,40),
    ('F06','Cooked egg','Animal foods',150,12,0,1.5,50),
    ('F07','Cooked fish','Animal foods',140,23,0,0.8,30),
    ('F08','Plain yoghurt','Dairy',65,3.5,0,0.1,120),
    ('F09','Groundnuts','Legumes',570,25,8,4,90),
    ('F10','Cooking oil','Fats',884,0,0,0,0),
]
FOOD_FIELDS = ['food_id','food_name','food_group','energy_kcal','protein_g','fiber_g','iron_mg','calcium_mg']
INTAKE_FIELDS = ['record_id','person_id','date','meal','food_id','amount','unit']
def write_csv(path, fields, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)
def generate(folder=ROOT/'data'):
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    rng=random.Random(20261205); rows=[]
    for p in range(1,101):
        for day in range(1,4):
            for meal in ('Breakfast','Lunch','Dinner'):
                for food in rng.sample(FOODS,2):
                    grams=rng.randint(30,250); unit=rng.choice(['g','kg','mg'])
                    amount={'g':grams,'kg':grams/1000,'mg':grams*1000}[unit]
                    rows.append((f'R{len(rows)+1:04}',f'P{p:03}',f'2025-06-{day:02}',meal,food[0],amount,unit))
    # Four intentionally invalid rows, one duplicate of a valid identifier.
    rows += [('X01','P001','2025-06-01','Lunch','UNKNOWN',100,'g'),
             ('X02','P001','2025-06-01','Lunch','F01',-10,'g'),
             ('X03','P002','2025-06-01','Lunch','F02',1,'cup'),
             ('X04','P002','not-a-date','Lunch','F02',100,'g'),rows[0]]
    write_csv(folder/'foods.csv',FOOD_FIELDS,FOODS)
    write_csv(folder/'intakes.csv',INTAKE_FIELDS,rows)
if __name__=='__main__':generate()
