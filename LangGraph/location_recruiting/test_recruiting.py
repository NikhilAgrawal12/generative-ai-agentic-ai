import io
import json
import os
import unittest
from pathlib import Path
from threading import Barrier
from unittest.mock import patch
from zipfile import ZipFile

import httpx
from docx import Document
from langchain_openai import ChatOpenAI
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from streamlit.testing.v1 import AppTest

from recruiting import (
    AssessmentBatch,
    CandidateAssessment,
    JobRequirements,
    RequirementEvidence,
    ResumeProfile,
    build_workflow,
    extract_resume_text,
    location_matches,
    parse_candidates,
    parse_resume,
    parse_resumes,
    quote_matches_profile,
    validate_request,
)


class FakeModel:
    def __init__(self, assessments):
        self.assessments = assessments
        self.calls = []

    def with_structured_output(self, schema):
        self.schema = schema
        return self

    def invoke(self, messages):
        self.calls.append((self.schema, messages))
        if self.schema is JobRequirements:
            return JobRequirements(role="Developer", requirements=["Python"])
        if self.schema is ResumeProfile:
            return ResumeProfile(name="Alex", location="", skills="Python", experience="Three years")
        return AssessmentBatch(assessments=self.assessments)


def assessment(candidate_id):
    return CandidateAssessment(
        candidate_id=candidate_id,
        requirement_evidence=[
            RequirementEvidence(requirement_id=1, status="demonstrated", quote="Python")
        ],
        follow_up_questions=[],
    )


class RecruitingTests(unittest.TestCase):
    def setUp(self):
        self.csv_data = Path(__file__).with_name("sample_candidates.csv").read_bytes()
        self.candidates = parse_candidates(self.csv_data)

    def test_sample_and_location_matching(self):
        self.assertEqual(len(self.candidates), 3)
        self.assertTrue(location_matches(self.candidates[0]["location"], "  austin,   tx "))
        self.assertFalse(location_matches(self.candidates[1]["location"], "Austin, TX"))
        self.assertFalse(location_matches("Austin", "Austin, TX"))

    def test_csv_errors(self):
        for data in (
            b"name,location,skills\nAlex,Austin,Python\n",
            b"name,location,skills,experience\nAlex,Austin,Python,\n",
            b"name,location,skills,experience\nAlex,Austin,Python,work,extra\n",
            b"\xff",
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_candidates(data)

    def test_more_than_twenty_candidates(self):
        data = b"name,location,skills,experience\n" + b"Alex,Austin,Python,work\n" * 21
        candidates = parse_candidates(data)
        model = FakeModel([assessment(i) for i in range(1, 22)])
        result = build_workflow(model).invoke(
            {"job_description": "Python", "candidates": candidates}
        )
        self.assertEqual(len(result["assessments"]), 21)

    def test_validate_request(self):
        with self.assertRaises(ValueError):
            validate_request(" ", "Austin")
        with self.assertRaises(ValueError):
            validate_request("Python", "")
        with self.assertRaises(ValueError):
            validate_request("x" * 12001, "Austin")

    def test_extract_docx_and_parse_resume(self):
        document = Document()
        document.add_paragraph("Alex")
        document.add_paragraph("Python developer for three years")
        data = io.BytesIO()
        document.save(data)
        text = extract_resume_text("resume.docx", data.getvalue())
        self.assertIn("Python developer", text)
        model = FakeModel([])
        candidate = parse_resume(model, text)
        self.assertEqual(candidate["name"], "Alex")
        self.assertEqual(candidate["location"], "Not provided")
        self.assertIn("Python developer", model.calls[0][1][1].content)

    def test_parse_resumes_runs_in_parallel_and_preserves_order(self):
        barrier = Barrier(2)

        def fake_parse(llm, text):
            barrier.wait(timeout=3)
            return {"name": text, "location": "Austin", "skills": "Python", "experience": "Work"}

        with patch("recruiting.parse_resume", side_effect=fake_parse):
            candidates = parse_resumes(FakeModel([]), ["First", "Second"])
        self.assertEqual([candidate["name"] for candidate in candidates], ["First", "Second"])

    def test_parse_resumes_surfaces_errors(self):
        with patch("recruiting.parse_resume", side_effect=ValueError("Invalid resume")):
            with self.assertRaisesRegex(ValueError, "Invalid resume"):
                parse_resumes(FakeModel([]), ["Bad"])

    def test_extract_text_pdf(self):
        writer = PdfWriter()
        page = writer.add_blank_page(width=300, height=300)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
        )
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 12 Tf 20 100 Td (Python developer) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(content)
        data = io.BytesIO()
        writer.write(data)
        self.assertIn("Python developer", extract_resume_text("resume.pdf", data.getvalue()))

    def test_empty_or_invalid_resumes_report_errors(self):
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        data = io.BytesIO()
        writer.write(data)
        with self.assertRaisesRegex(ValueError, "no text found"):
            extract_resume_text("scanned.pdf", data.getvalue())
        with self.assertRaisesRegex(ValueError, "could not read"):
            extract_resume_text("broken.docx", b"not a document")
        archive_data = io.BytesIO()
        with ZipFile(archive_data, "w") as archive:
            archive.writestr("not_a_docx.txt", "text")
        with self.assertRaisesRegex(ValueError, "could not read"):
            extract_resume_text("broken.docx", archive_data.getvalue())
        with self.assertRaisesRegex(ValueError, "PDF or DOCX"):
            extract_resume_text("resume.txt", b"Python")

    def test_graph_uses_two_stages_and_omits_names_and_locations(self):
        model = FakeModel([assessment(3), assessment(1), assessment(2)])
        result = build_workflow(model).invoke(
            {"job_description": "Python developer", "candidates": self.candidates}
        )
        self.assertEqual(result["job"].requirements, ["Python"])
        self.assertEqual([item.candidate_id for item in result["assessments"]], [3, 1, 2])
        self.assertEqual([call[0] for call in model.calls], [JobRequirements, AssessmentBatch])
        payload = model.calls[1][1][1].content
        self.assertNotIn("Alex Morgan", payload)
        self.assertNotIn("Austin", payload)
        self.assertIn("Python", payload)

    def test_graph_rejects_missing_or_duplicate_assessments(self):
        for ids in ([1, 2], [1, 1, 3], [1, 2, 4]):
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, "incomplete or duplicate"):
                build_workflow(FakeModel([assessment(i) for i in ids])).invoke(
                    {"job_description": "Python", "candidates": self.candidates}
                )

    def test_graph_flags_ungrounded_evidence_and_rejects_missing_requirements(self):
        bad = assessment(1)
        bad.requirement_evidence[0].quote = "Fabricated"
        result = build_workflow(FakeModel([bad])).invoke(
            {"job_description": "Python", "candidates": self.candidates[:1]}
        )
        self.assertEqual(result["evidence_issues"][0]["candidate_id"], 1)
        self.assertEqual(result["evidence_issues"][0]["requirement_id"], 1)
        bad.requirement_evidence = []
        with self.assertRaisesRegex(ValueError, "requirement evidence"):
            build_workflow(FakeModel([bad])).invoke(
                {"job_description": "Python", "candidates": self.candidates[:1]}
            )

    def test_quotes_handle_typography_without_joining_profile_fields(self):
        candidate = {
            "name": "Alex",
            "location": "Austin",
            "skills": "Data’s pipeline\nAWS—Lambda",
            "experience": "Five years",
        }
        self.assertTrue(quote_matches_profile("DATA'S pipeline AWS-Lambda", candidate))
        self.assertFalse(quote_matches_profile("AWS—Lambda Five years", candidate))
        self.assertFalse(quote_matches_profile("", candidate))

    def test_graph_flags_inconsistent_not_demonstrated_quote(self):
        bad = assessment(1)
        bad.requirement_evidence[0].status = "not_demonstrated"
        result = build_workflow(FakeModel([bad])).invoke(
            {"job_description": "Python", "candidates": self.candidates[:1]}
        )
        self.assertIn("not demonstrated", result["evidence_issues"][0]["reason"])

    def test_experience_requirement_and_employment_type_reach_workflow(self):
        candidate = assessment(1)
        candidate.requirement_evidence.append(
            RequirementEvidence(requirement_id=2, status="demonstrated", quote="Three years")
        )
        model = FakeModel([candidate])
        result = build_workflow(model).invoke(
            {
                "job_description": "Python",
                "minimum_years": 3,
                "employment_type": "Part-time",
                "candidates": self.candidates[:1],
            }
        )
        self.assertIn("3 years", result["job"].requirements[1])
        self.assertIn("Part-time", model.calls[0][1][1].content)

    def test_frontend_runs_csv_workflow_with_consent(self):
        model = FakeModel([assessment(1), assessment(2), assessment(3)])
        workflow = build_workflow(model)
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "gpt-4o-mini"}):
            with patch("recruiting.build_workflow", return_value=workflow), \
                 patch("streamlit.file_uploader", return_value=io.BytesIO(self.csv_data)):
                app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
                app.text_input[1].set_value("Austin, TX")
                app.text_area[0].set_value("Python developer")
                app.checkbox[0].check()
                app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertIn("Review candidate insights", app.sidebar.markdown[0].value)
        self.assertFalse(any("One point per AI-identified" in item.value for item in app.caption))
        self.assertEqual(len(app.get("image")), 1)
        self.assertEqual(len(app.expander), 3)
        self.assertIn("#1", app.expander[0].label)
        self.assertIn("Alex Morgan", app.expander[0].label)
        self.assertIn("2/2", app.expander[0].label)
        self.assertIn("Jamie Chen", app.expander[2].label)
        self.assertEqual(len(model.calls), 2)

    def test_frontend_displays_unverified_candidate_without_ranking(self):
        bad = assessment(1)
        bad.requirement_evidence[0].quote = "Fabricated"
        model = FakeModel([bad, assessment(2), assessment(3)])
        workflow = build_workflow(model)
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "gpt-4o-mini"}):
            with patch("recruiting.build_workflow", return_value=workflow), \
                 patch("streamlit.file_uploader", return_value=io.BytesIO(self.csv_data)):
                app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
                app.text_input[1].set_value("Austin, TX")
                app.text_area[0].set_value("Python developer")
                app.checkbox[0].check()
                app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertIn("not ranked", app.warning[0].value)
        self.assertIn("Unranked", app.expander[2].label)
        self.assertIn("Alex Morgan", app.expander[2].label)
        self.assertTrue(any("Fabricated" in item.value for item in app.markdown))

    def test_default_model_uses_nonreasoning_luna(self):
        workflow = build_workflow(FakeModel([assessment(1), assessment(2), assessment(3)]))
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            os.environ.pop("OPENAI_MODEL", None)
            with patch("recruiting.build_workflow", return_value=workflow), \
                 patch("streamlit.file_uploader", return_value=io.BytesIO(self.csv_data)), \
                 patch("langchain_openai.ChatOpenAI") as factory:
                app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
                app.text_input[1].set_value("Austin, TX")
                app.text_area[0].set_value("Python developer")
                app.checkbox[0].check()
                app.button[0].click().run()
        self.assertFalse(app.exception)
        factory.assert_called_once_with(model="gpt-6-luna", temperature=0, reasoning_effort="none")

    def test_luna_structured_requests_use_supported_settings(self):
        payloads = []
        responses = {
            "JobRequirements": {"role": "Developer", "requirements": ["Python"]},
            "ResumeProfile": {"name": "Alex", "location": "", "skills": "Python", "experience": "Work"},
            "AssessmentBatch": {
                "assessments": [{
                    "candidate_id": 1,
                    "requirement_evidence": [{
                        "requirement_id": 1, "status": "demonstrated", "quote": "Python"
                    }],
                    "follow_up_questions": [],
                }]
            },
        }

        def handle(request):
            payload = json.loads(request.content)
            payloads.append(payload)
            name = payload["response_format"]["json_schema"]["name"]
            return httpx.Response(200, json={
                "id": "mock", "object": "chat.completion", "created": 0, "model": "gpt-6-luna",
                "choices": [{
                    "index": 0, "finish_reason": "stop",
                    "message": {"role": "assistant", "content": json.dumps(responses[name])},
                }],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            })

        with httpx.Client(transport=httpx.MockTransport(handle)) as client:
            model = ChatOpenAI(
                model="gpt-6-luna", temperature=0, reasoning_effort="none",
                api_key="test-key", http_client=client,
            )
            for schema in (JobRequirements, ResumeProfile, AssessmentBatch):
                result = model.with_structured_output(schema).invoke("Synthetic test.")
                self.assertIsInstance(result, schema)
        self.assertEqual(len(payloads), 3)
        self.assertTrue(all(payload["reasoning_effort"] == "none" for payload in payloads))
        self.assertTrue(all(payload["response_format"]["type"] == "json_schema" for payload in payloads))

    def test_frontend_requires_consent_before_calling_model(self):
        with patch("recruiting.build_workflow") as build:
            app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
            app.text_input[1].set_value("Austin, TX")
            app.text_area[0].set_value("Python developer")
            app.button[0].click().run()
        self.assertIn("authorize", app.error[0].value)
        build.assert_not_called()

    def test_frontend_removes_requested_messages(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
        self.assertFalse(app.warning)
        self.assertFalse(app.sidebar.caption)
        self.assertIn("full resume text", app.checkbox[0].label)
        app.radio[0].set_value("Upload CSV").run()
        self.assertTrue(any("Required columns" in caption.value for caption in app.caption))
        self.assertFalse(any("Other columns are ignored" in caption.value for caption in app.caption))

    def test_frontend_requires_candidate_upload(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
        self.assertEqual(app.radio[0].options, ["Upload CSV", "Upload resumes"])
        app.text_input[1].set_value("Austin, TX")
        app.text_area[0].set_value("Python developer")
        app.checkbox[0].check()
        app.button[0].click().run()
        self.assertIn("Upload a candidate CSV", app.error[0].value)

    def test_remote_ranking_does_not_count_location(self):
        workflow = build_workflow(FakeModel([assessment(1), assessment(2), assessment(3)]))
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "gpt-4o-mini"}):
            with patch("recruiting.build_workflow", return_value=workflow), \
                 patch("streamlit.file_uploader", return_value=io.BytesIO(self.csv_data)):
                app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
                app.text_input[1].set_value("Austin, TX")
                app.text_area[0].set_value("Python developer")
                app.selectbox[1].set_value("Remote")
                app.checkbox[0].check()
                app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertIn("1/1", app.expander[0].label)
        self.assertIn("Jamie Chen", app.expander[1].label)

    def test_frontend_parses_and_analyzes_uploaded_resume(self):
        document = Document()
        document.add_paragraph("Alex is a Python developer.")
        data = io.BytesIO()
        document.save(data)
        file = io.BytesIO(data.getvalue())
        file.name = "alex.docx"
        candidate = {
            "name": "Alex",
            "location": "Austin, TX",
            "skills": "Python",
            "experience": "Three years",
        }
        model = FakeModel([assessment(1)])
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "gpt-4o-mini"}):
            with patch("streamlit.file_uploader", return_value=[file]):
                with patch("langchain_openai.ChatOpenAI", return_value=model):
                    with patch("recruiting.parse_resumes", return_value=[candidate]):
                        app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
                        app.radio[0].set_value("Upload resumes").run()
                        app.text_input[1].set_value("Austin, TX")
                        app.text_area[0].set_value("Python developer")
                        app.checkbox[0].check()
                        app.button[0].click().run()
                        self.assertFalse(app.exception)
                        self.assertIn("Parsed 1", app.success[0].value)
                        app.button[1].click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertIn("Alex", app.expander[0].label)


if __name__ == "__main__":
    unittest.main()
