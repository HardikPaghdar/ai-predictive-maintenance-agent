import unittest, os, tempfile, json
from pathlib import Path
from fastapi.testclient import TestClient
from app import app, CONFIG
from engine import run

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=os.environ.get("DEMO_DB")
        os.environ["DEMO_DB"]=str(Path(self.tmp.name)/"test.sqlite3")
        self.client=TestClient(app)
        self.sample=CONFIG["sample"].copy()
        self.clean=json.loads((Path(__file__).parents[1]/"examples/clean.json").read_text())
    def tearDown(self):
        self.client.close()
        if self.old is None:os.environ.pop("DEMO_DB",None)
        else:os.environ["DEMO_DB"]=self.old
        self.tmp.cleanup()
    def create(self,data=None):
        response=self.client.post("/api/runs",json=data if data is not None else self.sample)
        self.assertEqual(response.status_code,201,response.text[:300])
        return response.json()
    def act(self,r,action):
        return self.client.post("/api/runs/"+r["id"]+"/action",json={"action":action})
    def test_health_config_home(self):
        self.assertEqual(self.client.get("/health").json()["status"],"ok")
        self.assertEqual(self.client.get("/api/config").json()["sample"],self.sample)
        self.assertEqual(self.client.get("/").status_code,200)
    def test_sample_review_export_history(self):
        r=self.create()
        self.assertTrue(r["actions"])
        self.assertTrue(r["table"]["rows"])
        self.assertEqual(self.act(r,"Unsafe action").status_code,409)
        action=r["actions"][0]
        accepted=self.act(r,action)
        self.assertEqual(accepted.status_code,200)
        result=accepted.json()
        self.assertNotEqual(result["status"],r["status"])
        self.assertEqual(result["actions"],[])
        self.assertEqual(self.act(r,action).status_code,409)
        self.assertEqual(self.client.get("/api/runs").json()[0]["status"],result["status"])
        response=self.client.get("/api/runs/"+r["id"]+"/download")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["id"],r["id"])
        self.assertIn("attachment",response.headers["content-disposition"])
    def test_invalid_input_and_missing_run(self):
        self.assertEqual(self.client.post("/api/runs",json={}).status_code,422)
        self.assertEqual(self.client.get("/api/runs/missing/download").status_code,404)
        self.assertEqual(self.client.post("/api/runs/missing/action",json={"action":"x"}).status_code,404)
    def test_degrading_telemetry(self):
        r=run(self.sample)
        self.assertEqual(r["risk_tier"],"High")
        self.assertGreater(r["risk_score"],.7)
        self.assertEqual(len(r["flagged_channels"]),3)
        self.assertEqual(len(r["trends"]["series"]),3)
        self.assertEqual(len(r["trends"]["series"][0]["values"]),12)
        self.assertEqual(len(r["drivers"]),6)
        self.assertEqual(r["table"]["rows"][0][1],"79.00 °C")
    def test_clean_telemetry(self):
        clean=run(self.clean);sample=run(self.sample)
        self.assertEqual(clean["risk_tier"],"Low")
        self.assertEqual(clean["flagged_channels"],[])
        self.assertLess(clean["risk_score"],sample["risk_score"])
        self.assertGreater(clean["health_indicator"],sample["health_indicator"])
        self.assertTrue(clean["proposed_demo_review_date"])
    def test_model_train_and_holdout(self):
        from engine import model
        m=model()
        self.assertEqual(m.validation["training_rows"],2080)
        self.assertEqual(m.validation["synthetic_holdout_rows"],520)
        self.assertTrue(0<=m.validation["synthetic_holdout_brier"]<=1)
        self.assertEqual(run(self.sample)["risk_score"],run(self.sample)["risk_score"])
        self.assertEqual(m.weights.shape,(6,))
    def test_input_validation(self):
        for invalid in ["55,1.5,8","55,NaN,8\n"*6,"55,-1,8\n"*6,"55,1.0,8,9\n"*6,"55,1.5,8\n"*49]:
            self.assertEqual(self.client.post("/api/runs",json=dict(self.sample,telemetry=invalid)).status_code,422)
        for patch in [{"asset":"REAL-PUMP-42"},{"service_hours":True},{"service_hours":-1}]:
            self.assertEqual(self.client.post("/api/runs",json=dict(self.sample,**patch)).status_code,422)
    def test_review_persists_proposed_schedule(self):
        r=self.create()
        reviewed=self.act(r,"Record maintenance review plan").json()
        self.assertEqual(reviewed["proposed_demo_review_date"],r["proposed_demo_review_date"])
        self.assertTrue(all(x["state"]=="Recorded (demo)" for x in reviewed["tasks"]))
        self.assertEqual(reviewed["risk_score"],r["risk_score"])
