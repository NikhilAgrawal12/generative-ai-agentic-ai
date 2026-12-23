# Location Recruiting

A Streamlit app with a LangGraph workflow for reviewing candidate profiles against job details. It supports CSV profiles and text-based PDF or DOCX resumes, and displays an evidence-based ranking for recruiter review. It does not make hiring decisions.

## Setup

From this directory, install the dependencies and start the app:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Start Streamlit from this directory so it loads the project's light theme. Restart the app after changing theme configuration.

Set `OPENAI_API_KEY` in this folder's `.env` file or in your environment. Use `.env.example` as a template if needed. `OPENAI_MODEL` is optional and defaults to `gpt-6-luna` with reasoning disabled for these focused extraction tasks. The model must support structured output and be available to your OpenAI project. API usage may incur charges. OpenAI lists `gpt-4o-mini` as deprecated with a January 14, 2027 shutdown; see its [deprecation schedule](https://developers.openai.com/api/docs/deprecations).

## Use

Enter the job details, including employment type, work arrangement, and minimum years of experience. Upload a UTF-8 CSV or PDF/DOCX resumes. Authorize the OpenAI request, then analyze the candidates. For resumes, click **Parse resumes** first and review and edit the extracted profiles before analysis.

The CSV must have `name`, `location`, `skills`, and `experience` columns; extra columns are ignored. The CSV can be up to 500 KB, with 2,000 characters per required field and a 12,000-character job description. Resumes can be up to 5 MB each and 30,000 extracted characters. Scanned PDFs without selectable text are not supported. Resume profiles are parsed with up to four concurrent requests. Analysis makes one request to extract job requirements and a second to assess all candidate profiles; these requests are subject to model context and output limits.

Ranking gives one point for each AI-identified job requirement supported by a quote from the candidate's skills or experience. For on-site and hybrid jobs, an exact location match adds one point; remote jobs do not include location in the score. Ties retain the original input order. If an AI quotation cannot be verified or contradicts its status, that candidate is shown unranked for human review rather than aborting the whole analysis. Missing evidence is not proof that a candidate lacks a skill. Employment type is job context, not a judgment of candidate availability.

Location is an exact text comparison ignoring capitalization and repeated whitespace. Use the same format (for example, `Austin, TX`) for the job and candidate locations. This is not a distance calculation and does not infer remote work or willingness to relocate. All candidates remain visible, including nonmatching locations.

The job description and the contents of the `skills` and `experience` fields are sent to OpenAI when you run an analysis; the separate name and location fields are not included in that request. Resume parsing sends the full extracted resume text to OpenAI, which may contain names, contact details, and other sensitive or protected information. Only submit data you are authorized to share. Review parsed profiles and generated evidence against original resumes: model output and rankings can be inaccurate or incomplete. This demo has no authentication or persistent storage and is not intended for deployment with real candidate data without appropriate security and privacy controls.

## Tests

```powershell
python -m unittest -v test_recruiting
```

Tests use a fake model and do not call OpenAI.
