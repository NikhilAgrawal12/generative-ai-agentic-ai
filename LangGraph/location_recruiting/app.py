import os
from pathlib import Path

import streamlit as st
from langchain_openai import ChatOpenAI
from openai import APIError

from recruiting import (
    MAX_JOB_CHARS,
    build_workflow,
    extract_resume_text,
    location_matches,
    parse_candidates,
    parse_resumes,
    validate_request,
)

logo_path = Path(__file__).with_name("Location_Recruiting_Logo.png")
st.set_page_config(page_title="Location Recruiting", page_icon=str(logo_path), layout="wide")
st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] { background: #f2f7fa; }
    [data-testid="stHeader"] { background: #f2f7fa; }
    [data-testid="stHeader"] button { color: #18394a; }
    [data-testid="stSidebar"] { background: #e8f4f2; }
    [data-testid="stMainBlockContainer"] { padding-top: 2rem; max-width: 1200px; }
    [data-testid="stMain"] :is(h1, h2, h3, p, label, li),
    [data-testid="stSidebar"] :is(p, label) { color: #18394a !important; }
    [data-testid="stSidebar"] h2 { color: #155e63; }
    [data-testid="stTextInputRootElement"],
    [data-testid="stTextAreaRootElement"],
    [data-testid="stNumberInputContainer"],
    [data-testid="stSelectbox"] [role="group"],
    [data-testid="stTextInput"] [data-baseweb="base-input"],
    [data-testid="stTextArea"] [data-baseweb="base-input"],
    [data-testid="stNumberInput"] [data-baseweb="base-input"],
    [data-testid="stSelectbox"] [data-baseweb="select"] > div {
        background: #ffffff; border: 1px solid #d5e1e8; border-radius: 8px;
    }
    [data-testid="stMain"] :is(
        [data-testid="stTextInput"], [data-testid="stTextArea"],
        [data-testid="stNumberInput"], [data-testid="stSelectbox"]
    ) :is(input, textarea) { background: #ffffff; color: #18394a; }
    [data-testid="stMain"] :is(input, textarea)::placeholder { color: #6b8190; opacity: 1; }
    [data-testid="stNumberInput"] button,
    [data-testid="stSelectbox"] button { color: #18394a; }
    [data-testid="stNumberInput"] button:disabled svg { color: #9cabb4; }
    [data-testid="stCheckbox"] label > div:first-of-type {
        background: white; border-color: #146c72;
    }
    [data-testid="stCheckbox"] label:has(input:checked) > div:first-of-type {
        background: #146c72; border-color: #146c72;
    }
    [data-testid="stAlert"] { background: #fff3d4; color: #57431c; }
    [data-testid="stExpander"] { background: white; border-color: #dcebe9; }
    [data-testid="stExpander"] summary,
    [data-testid="stExpanderDetails"] { background: white; color: #18394a; }
    [data-testid="stExpander"] summary:hover { background: #f2f7fa; }
    [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-secondary"] {
        background: #146c72; color: white; border-color: #146c72;
    }
    [data-testid="stMain"] button p { color: inherit !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.image(str(logo_path), width=160)
    st.header("Recruiter workspace")
    st.markdown(
        "**01** &nbsp; Define the job\n\n"
        "**02** &nbsp; Add candidate profiles\n\n"
        "**03** &nbsp; Review candidate insights"
    )

st.title("Find your next great hire")
st.caption("Bring your job and candidate profiles together in one review workspace.")

st.subheader("1. Define the role")
left, right = st.columns(2)
with left:
    job_title = st.text_input("Job title", placeholder="e.g. Python Developer")
    job_location = st.text_input("Job location", placeholder="e.g. Austin, TX")
    minimum_years = st.number_input("Minimum years of relevant experience", min_value=0, step=1)
with right:
    employment_type = st.selectbox("Employment type", ["Full-time", "Part-time", "Contract", "Internship"])
    work_arrangement = st.selectbox("Work arrangement", ["On-site", "Hybrid", "Remote"])
    st.caption(
        "Location is compared as exact text, ignoring case and extra spaces. "
        "Distance and relocation are not inferred."
    )

job_description = st.text_area(
    "Job description",
    height=180,
    max_chars=MAX_JOB_CHARS,
    placeholder="Describe the responsibilities, required skills, and experience.",
)

st.subheader("2. Add candidates")
source = st.radio(
    "Candidate source",
    ["Upload CSV", "Upload resumes"],
    horizontal=True,
)
upload = None
resume_uploads = []
if source == "Upload CSV":
    upload = st.file_uploader("Upload a UTF-8 CSV", type="csv")
    st.caption("Required columns: name, location, skills, experience.")
elif source == "Upload resumes":
    resume_uploads = st.file_uploader(
        "Upload PDF or DOCX resumes", type=["pdf", "docx"], accept_multiple_files=True
    )
    st.caption("Text-based PDFs and DOCX files are supported; scanned PDFs require OCR.")

consent = st.checkbox(
    "I authorize sending job details and candidate skills and experience to OpenAI, "
    "including full resume text when parsing."
)


def create_model() -> ChatOpenAI:
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Set OPENAI_API_KEY in this project's .env file or your environment.")
    model = os.getenv("OPENAI_MODEL", "gpt-6-luna").strip()
    if not model:
        raise ValueError("OPENAI_MODEL must not be empty.")
    if model == "gpt-6-luna":
        return ChatOpenAI(model=model, temperature=0, reasoning_effort="none")
    return ChatOpenAI(model=model, temperature=0)


def require_consent() -> None:
    if not consent:
        raise ValueError("Confirm that you authorize sending the data to OpenAI.")


resume_files = [(file.name, file.getvalue()) for file in resume_uploads]
if source == "Upload resumes" and st.button("Parse resumes"):
    try:
        if not resume_files:
            raise ValueError("Upload at least one resume.")
        require_consent()
        texts = [(name, extract_resume_text(name, data)) for name, data in resume_files]
        llm = create_model()
        with st.spinner("Extracting candidate profiles..."):
            parsed = parse_resumes(llm, [text for _, text in texts])
        generation = st.session_state.get("resume_generation", 0) + 1
        st.session_state["resume_generation"] = generation
        st.session_state["parsed_resumes"] = {"files": resume_files, "candidates": parsed}
        st.success(f"Parsed {len(parsed)} resume(s). Review and correct the extracted profiles below.")
    except (ValueError, APIError) as exc:
        st.error(f"Could not parse resumes: {exc}")

parsed_state = st.session_state.get("parsed_resumes")
edited_candidates = None
if source == "Upload resumes" and parsed_state and parsed_state["files"] == resume_files:
    st.markdown("**Review and edit extracted profiles**")
    st.caption("Check these fields against the original resumes. Unknown details are marked Not provided.")
    edited_candidates = st.data_editor(
        parsed_state["candidates"],
        num_rows="fixed",
        hide_index=True,
        key=f"resume_editor_{st.session_state['resume_generation']}",
    )

st.subheader("3. Review candidates")
if st.button("Analyze candidates", type="primary"):
    try:
        validate_request(job_description, job_location)
        require_consent()
        if source == "Upload CSV":
            if upload is None:
                raise ValueError("Upload a candidate CSV.")
            candidates = parse_candidates(upload.getvalue())
        else:
            if edited_candidates is None:
                raise ValueError("Upload and parse the current resumes before analysis.")
            candidates = []
            for candidate in edited_candidates:
                if any(not isinstance(candidate.get(key), str) or not candidate[key].strip()
                       for key in ("name", "location", "skills", "experience")):
                    raise ValueError("Every parsed profile field must be filled; use Not provided if unknown.")
                candidates.append(candidate)

        with st.spinner("Extracting requirements and reviewing profiles..."):
            result = build_workflow(create_model()).invoke(
                {
                    "job_title": job_title,
                    "job_description": job_description,
                    "minimum_years": int(minimum_years),
                    "employment_type": employment_type,
                    "candidates": candidates,
                }
            )

        requirements = result["job"].requirements
        st.markdown("### Job criteria")
        st.write(f"**Role:** {job_title.strip() or result['job'].role} · **Type:** {employment_type} · **Work:** {work_arrangement}")
        if requirements:
            st.markdown("\n".join(f"- {requirement}" for requirement in requirements))
        else:
            st.write("No explicit requirements were identified. Check the job description.")

        include_location = work_arrangement != "Remote"
        total = len(requirements) + int(include_location)
        assessments = {item.candidate_id: item for item in result["assessments"]}
        issues = {
            (issue["candidate_id"], issue["requirement_id"]): issue["reason"]
            for issue in result["evidence_issues"]
        }
        review_ids = {candidate_id for candidate_id, _ in issues}
        ranked = []
        needs_review = []
        for index, candidate in enumerate(candidates, start=1):
            assessment = assessments[index]
            matched = location_matches(candidate["location"], job_location)
            demonstrated = sum(item.status == "demonstrated" for item in assessment.requirement_evidence)
            points = demonstrated + int(include_location and matched)
            entry = (points, index, candidate, assessment, matched)
            if index in review_ids:
                needs_review.append(entry)
            else:
                ranked.append(entry)
        ranked.sort(key=lambda item: (-item[0], item[1]))

        st.markdown("### Candidate ranking")
        if needs_review:
            st.warning(
                f"{len(needs_review)} candidate(s) have AI evidence that needs verification "
                "and are not ranked. Review their profiles and the flagged text below."
            )
        entries = [
            (f"#{position}", entry)
            for position, entry in enumerate(ranked, start=1)
        ] + [("Unranked", entry) for entry in needs_review]
        for label, (points, index, candidate, assessment, matched) in entries:
            if label == "Unranked":
                score = "Evidence needs review"
            else:
                score = f"{points}/{total} criteria evidenced" if total else "No criteria to score"
            with st.expander(f"{label}  {candidate['name']} — {score}", expanded=True):
                st.write(f"**Location:** {candidate['location']} — " + ("exact text match" if matched else "no exact text match"))
                st.write("**Profile skills:**", candidate["skills"])
                st.write("**Profile experience:**", candidate["experience"])
                st.markdown("**Requirement evidence**")
                for evidence in sorted(assessment.requirement_evidence, key=lambda item: item.requirement_id):
                    requirement = requirements[evidence.requirement_id - 1]
                    issue = issues.get((index, evidence.requirement_id))
                    if issue:
                        st.write(f"⚠ {requirement} — {issue}")
                        if evidence.quote:
                            st.write("**Unverified AI text:**", evidence.quote)
                    elif evidence.status == "demonstrated":
                        st.write(f"✓ {requirement} — “{evidence.quote}”")
                    else:
                        st.write(f"○ {requirement} — not demonstrated in profile")
                st.markdown("**Follow-up questions**")
                if assessment.follow_up_questions:
                    st.markdown("\n".join(f"- {item}" for item in assessment.follow_up_questions))
                else:
                    st.write("None identified.")
    except (ValueError, APIError) as exc:
        st.error(f"Could not complete the analysis: {exc}")
