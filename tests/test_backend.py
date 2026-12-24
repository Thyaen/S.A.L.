import base64
import unittest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from backend.main import app
from backend.retrieval import retrieve

DOCUMENTS = [{"id":"sample","name":"Test notes","chunks":[
    {"id":"1","label":"Classification","text":"Classification predicts categories such as spam and ham."},
    {"id":"2","label":"Regression","text":"Regression predicts continuous numeric quantities."},
]}]

class TutorTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
    def test_retrieval(self):
        self.assertEqual(retrieve("What is classification?",DOCUMENTS)[0]["id"],"1")
        self.assertEqual(retrieve("astronomy",DOCUMENTS),[])
    def test_demo_citation(self):
        with patch("backend.llm.configured",return_value=False):
            response=self.client.post("/api/chat",json={"question":"What is classification?","documents":DOCUMENTS})
        self.assertEqual(response.status_code,200)
        result=response.json()
        self.assertIn("[1]",result["answer"])
        self.assertEqual(result["sources"][0]["id"],"1")
    def test_abstention(self):
        with patch("backend.llm.configured",return_value=True):
            result=self.client.post("/api/chat",json={"question":"astronomy","documents":DOCUMENTS}).json()
        self.assertEqual(result["sources"],[])
        self.assertEqual(result["mode"],"demo")
    def test_llm_adapter_route(self):
        with patch("backend.llm.configured",return_value=True), patch("backend.llm.generate",new_callable=AsyncMock,return_value="Classification predicts categories [1]."):
            result=self.client.post("/api/chat",json={"question":"classification","documents":DOCUMENTS}).json()
        self.assertEqual(result["mode"],"llm")
        self.assertEqual(result["sources"][0]["id"],"1")
    def test_provider_error(self):
        with patch("backend.llm.configured",return_value=True), patch("backend.llm.generate",new_callable=AsyncMock,side_effect=RuntimeError("secret details")):
            r=self.client.post("/api/chat",json={"question":"classification","documents":DOCUMENTS})
        self.assertEqual(r.status_code,502)
        self.assertNotIn("secret details",r.text)
    def test_input_validation(self):
        self.assertEqual(self.client.post("/api/chat",json={"question":"","documents":[]}).status_code,422)
    def test_invalid_pdf(self):
        self.assertEqual(self.client.post("/api/extract",json={"name":"bad.pdf","data":base64.b64encode(b"not pdf").decode()}).status_code,400)
    def test_frontend_served(self):
        self.assertEqual(self.client.get("/").status_code,200)

if __name__=="__main__":
    unittest.main()
