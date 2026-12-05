import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path
from pipeline import load_foods, transform, load_db, run, NUTRIENTS, ROOT, INTAKE_FIELDS
from generate_data import generate, write_csv

class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.foods=load_foods(ROOT/'data/foods.csv')
        cls.rows,cls.rejects=transform(ROOT/'data/intakes.csv',cls.foods)
    def transform_rows(self,rows):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'intakes.csv';write_csv(p,INTAKE_FIELDS,rows);return transform(p,self.foods)
    def test_demo_counts(self):
        self.assertEqual((len(self.rows),len(self.rejects)),(1800,5))
        self.assertEqual(len({r['record_id'] for r in self.rows}),1800)
    def test_reasons(self):
        self.assertEqual({r['reason'] for r in self.rejects},{'unknown_food','invalid_amount','unsupported_unit','invalid_date','duplicate_record'})
    def test_units(self):
        rows,errors=self.transform_rows([(str(i),'P1','2025-06-01','Lunch','F01',a,u) for i,(a,u) in enumerate([(100,'g'),(.1,'kg'),(100000,'mg')])]);self.assertFalse(errors)
        for r in rows:
            self.assertAlmostEqual(r['grams'],100);self.assertAlmostEqual(r['energy_kcal'],130);self.assertAlmostEqual(r['protein_g'],2.7)
    def test_nutrient_scaling(self):
        rows,_=self.transform_rows([('1','P1','2025-06-01','Lunch','F02',250,'g')])
        for k in NUTRIENTS:self.assertAlmostEqual(rows[0][k],2.5*self.foods['F02'][k])
    def test_invalid_amounts(self):
        rows,errors=self.transform_rows([(str(i),'P1','2025-06-01','Lunch','F01',a,'g') for i,a in enumerate(['nan','inf',0,-1,10001,'abc'])]);self.assertEqual(rows,[]);self.assertTrue(all(r['reason']=='invalid_amount' for r in errors));self.assertEqual(len(errors),6)
    def test_duplicate_policy(self):
        a=('1','P1','2025-06-01','Lunch','F01',100,'g'); bad=a[:-1]+('cup',)
        rows,errors=self.transform_rows([bad,a,a]);self.assertEqual(len(rows),1);self.assertEqual([r['reason'] for r in errors],['unsupported_unit','duplicate_record'])
    def test_blank_and_meal(self):
        rows,errors=self.transform_rows([('1','','2025-06-01','Lunch','F01',100,'g'),('2','P1','2025-06-01','Other','F01',100,'g')]);self.assertFalse(rows);self.assertEqual([r['reason'] for r in errors],['blank_field','invalid_meal'])
    def test_food_validation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'foods.csv';p.write_text((ROOT/'data/foods.csv').read_text().replace('130,2.7','-130,2.7'))
            with self.assertRaises(ValueError):load_foods(p)
    def test_headers(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.csv';p.write_text('record_id,record_id\n1,1\n')
            with self.assertRaises(ValueError):transform(p,self.foods)
    def test_database(self):
        with sqlite3.connect(':memory:') as c:
            load_db(c,self.foods,self.rows);self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
            self.assertEqual(c.execute('SELECT count(*) FROM daily_totals').fetchone()[0],300)
            for k in NUTRIENTS:
                total=c.execute(f'SELECT sum({k}) FROM intake').fetchone()[0]
                for view in ['daily_totals','food_group_totals']:self.assertAlmostEqual(total,c.execute(f'SELECT sum({k}) FROM {view}').fetchone()[0],delta=0.001)
    def test_reproduce(self):
        with tempfile.TemporaryDirectory() as d:
            generate(d)
            for n in ['foods.csv','intakes.csv']:self.assertEqual((Path(d)/n).read_bytes(),(ROOT/'data'/n).read_bytes())
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            summary=run(ROOT/'data/foods.csv',ROOT/'data/intakes.csv',d);self.assertEqual(summary['input_rows'],1805)
            for n in ['index.html','summary.json','food_groups.csv','daily_totals.csv','rejects.csv']:self.assertEqual((Path(d)/n).read_bytes(),(ROOT/'docs'/n).read_bytes())
            with sqlite3.connect(Path(d)/'nutrition.sqlite') as c:self.assertEqual(c.execute('SELECT count(*) FROM intake').fetchone()[0],1800)
            with self.assertRaises(FileExistsError):run(ROOT/'data/foods.csv',ROOT/'data/intakes.csv',d)
