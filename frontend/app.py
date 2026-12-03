import json
import os
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="AI Job Intelligence Platform",
    page_icon="💼",
    layout="wide",
)

# ---------------- SESSION STATE ----------------
defaults = {
    "token": None,
    "user_name": "",
    "latest_match": None,
    "latest_match_resume": "",
    "latest_match_job": "",
    "latest_match_key": None,
}

for key, default in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ---------------- API HELPERS ----------------
def api_request(method, path, **kwargs):
    headers = kwargs.pop("headers", {}).copy()
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"

    return requests.request(
        method,
        f"{API_URL}{path}",
        headers=headers,
        timeout=60,
        **kwargs,
    )


def show_error(response):
    try:
        detail = response.json().get("detail", response.text)
    except ValueError:
        detail = response.text
    st.error(str(detail))


def load_list(path, key):
    response = api_request("GET", path)
    if response.status_code != 200:
        show_error(response)
        return None
    return response.json().get(key, [])


def parse_analysis_result(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return {}
    return value if isinstance(value, dict) else {}


def get_application_status(application):
    return str(application.get("status") or "").strip().lower()


def render_extended_match_analysis(result):
    """Display additional fields returned by the AI matching service."""
    st.subheader("Why This Match Score?")
    explanation = result.get("score_explanation", "")
    if explanation:
        st.write(explanation)
    else:
        st.info("No score explanation is available for this analysis.")

    st.subheader("Mandatory Skills")
    mandatory_skills = result.get("mandatory_skills", [])
    if mandatory_skills:
        for item in mandatory_skills:
            if isinstance(item, dict):
                skill = item.get("skill", "Requirement")
                status = item.get("status", "unclear")
                evidence = item.get("evidence", "")
                st.markdown(f"**{skill}** — {status.replace('_', ' ').title()}")
                if evidence:
                    st.caption(evidence)
            else:
                st.write(f"• {item}")
    else:
        st.info("No mandatory skills were returned.")

    st.subheader("Preferred Skills")
    preferred_skills = result.get("preferred_skills", [])
    if preferred_skills:
        for item in preferred_skills:
            if isinstance(item, dict):
                st.write(f"• {item.get('skill', str(item))}")
                if item.get("evidence"):
                    st.caption(item["evidence"])
            else:
                st.write(f"• {item}")
    else:
        st.info("No preferred skills were returned.")

    st.subheader("Eligibility Checks")
    eligibility_checks = result.get("eligibility_checks", [])
    if eligibility_checks:
        for item in eligibility_checks:
            if isinstance(item, dict):
                requirement = item.get("requirement", "Requirement")
                status = item.get("status", "needs_verification")
                evidence = item.get("evidence", "")
                st.markdown(
                    f"**{requirement}** — {status.replace('_', ' ').title()}"
                )
                if evidence:
                    st.caption(evidence)
            else:
                st.write(f"• {item}")
    else:
        st.info("No eligibility checks were returned.")

    st.subheader("Resume Improvements")
    resume_improvements = result.get("resume_improvements", [])
    if resume_improvements:
        for index, item in enumerate(resume_improvements, start=1):
            st.write(f"{index}. {item}")
    else:
        st.info("No resume improvements were returned.")

    st.subheader("Interview Preparation")
    interview_preparation = result.get("interview_preparation", [])
    if interview_preparation:
        for item in interview_preparation:
            st.write(f"• {item}")
    else:
        st.info("No interview preparation topics were returned.")


# ---------------- AUTHENTICATION ----------------
st.title("💼 AI Job Intelligence Platform")
st.caption("Your AI-powered career companion")

if not st.session_state.token:
    login_tab, register_tab = st.tabs(["Login", "Register"])

    with login_tab:
        st.subheader("Welcome back")
        email = st.text_input("Email", key="login_email")
        password = st.text_input(
            "Password",
            type="password",
            key="login_password",
        )

        if st.button("Login", use_container_width=True):
            if not email.strip() or not password:
                st.warning("Enter your email and password.")
            else:
                try:
                    response = requests.post(
                        f"{API_URL}/auth/login",
                        data={
                            "username": email.strip(),
                            "password": password,
                        },
                        timeout=15,
                    )

                    if response.status_code == 200:
                        st.session_state.token = response.json()["access_token"]
                        st.session_state.user_name = email.strip()
                        st.rerun()
                    else:
                        show_error(response)
                except requests.RequestException:
                    st.error(
                        "Cannot connect to FastAPI. "
                        "Make sure the backend is running."
                    )

    with register_tab:
        st.subheader("Create your account")
        name = st.text_input("Full name", key="register_name")
        email = st.text_input("Email", key="register_email")
        password = st.text_input(
            "Password (minimum 8 characters)",
            type="password",
            key="register_password",
        )
        confirm_password = st.text_input(
            "Confirm password",
            type="password",
            key="register_confirm_password",
        )

        if st.button("Register", use_container_width=True):
            if not name.strip() or not email.strip() or not password:
                st.warning("Please fill in all required fields.")
            elif password != confirm_password:
                st.error("Passwords do not match.")
            elif len(password) < 8:
                st.error("Password must contain at least 8 characters.")
            else:
                try:
                    response = requests.post(
                        f"{API_URL}/auth/register",
                        json={
                            "name": name.strip(),
                            "email": email.strip(),
                            "password": password,
                        },
                        timeout=30,
                    )

                    if response.status_code == 200:
                        st.success("Registration successful! Please log in.")
                    else:
                        try:
                            error_message = response.json().get(
                                "detail",
                                "Registration failed.",
                            )
                        except ValueError:
                            error_message = response.text
                        st.error(str(error_message))
                except requests.RequestException as e:
                    st.error(f"Could not connect to the backend: {e}")

    st.stop()


# ---------------- SIDEBAR ----------------
with st.sidebar:
    st.subheader("Navigation")
    st.write(f"Signed in as **{st.session_state.user_name}**")

    page = st.radio(
        "Go to",
        [
            "Overview",
            "Resumes",
            "Job Descriptions",
            "AI Matching",
            "Job Applications",
            "Match History",
        ],
    )

    if st.button("Logout", use_container_width=True):
        for key, default in defaults.items():
            st.session_state[key] = default
        st.rerun()


# ---------------- OVERVIEW & ANALYTICS ----------------
if page == "Overview":
    st.header("Dashboard")
    st.write(
        "Manage resumes, analyze job descriptions, "
        "and monitor your job applications."
    )

    try:
        resumes_response = api_request("GET", "/resume/list")
        jobs_response = api_request("GET", "/job/list")
        apps_response = api_request("GET", "/applications/list")

        responses = [resumes_response, jobs_response, apps_response]

        if all(response.status_code == 200 for response in responses):
            resume_count = resumes_response.json().get("count", 0)
            job_count = jobs_response.json().get("count", 0)
            apps_data = apps_response.json()
            applications = apps_data.get("applications", [])
            app_count = apps_data.get("count", len(applications))

            st.subheader("Platform Summary")
            col1, col2, col3 = st.columns(3)
            col1.metric("Resumes", resume_count)
            col2.metric("Job Descriptions", job_count)
            col3.metric("Applications", app_count)

            st.divider()

            st.subheader("Application Insights")
            selected_count = sum(
                1
                for app in applications
                if get_application_status(app) == "selected"
            )
            interview_count = sum(
                1
                for app in applications
                if get_application_status(app) == "interview"
            )
            applied_count = sum(
                1
                for app in applications
                if get_application_status(app) == "applied"
            )
            response_count = sum(
                1
                for app in applications
                if get_application_status(app)
                in ["interview", "selected", "rejected"]
            )
            response_rate = (
                response_count / len(applications) * 100 if applications else 0
            )

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Selected", selected_count)
            col2.metric("Interviews", interview_count)
            col3.metric("Applied", applied_count)
            col4.metric("Response Rate", f"{response_rate:.1f}%")

            st.caption(
                "Response rate counts applications marked Interview, "
                "Selected, or Rejected. It is based on your recorded "
                "statuses, not independently verified employer responses."
            )

            st.divider()
            st.subheader("Application Status Analytics")

            status_labels = [
                "Applied",
                "Interview",
                "Selected",
                "Rejected",
                "On Hold",
            ]
            status_counts = {
                label: sum(
                    1
                    for app in applications
                    if get_application_status(app) == label.lower()
                )
                for label in status_labels
            }

            if applications:
                st.bar_chart(
                    status_counts,
                    x_label="Application Status",
                    y_label="Number of Applications",
                )

                chart_col1, chart_col2 = st.columns(2)
                with chart_col1:
                    st.markdown("**Status Breakdown**")
                    st.dataframe(
                        [
                            {"Status": status, "Count": count}
                            for status, count in status_counts.items()
                        ],
                        use_container_width=True,
                        hide_index=True,
                    )

                with chart_col2:
                    st.markdown("**Recent Applications**")
                    recent = [
                        {
                            "Company": app.get("company", ""),
                            "Job Title": app.get("job_title", ""),
                            "Status": app.get("status", ""),
                        }
                        for app in applications[:5]
                    ]
                    st.dataframe(
                        recent,
                        use_container_width=True,
                        hide_index=True,
                    )
            else:
                st.info(
                    "Add applications in Job Applications "
                    "to see your analytics chart."
                )

            st.divider()
            st.subheader("Get Started")
            col1, col2, col3 = st.columns(3)
            col1.info(
                "📄 **Resume Management**\n\nUpload and manage PDF resumes."
            )
            col2.info(
                "🎯 **AI Matching**\n\n"
                "Compare your resume against a job description."
            )
            col3.info(
                "📊 **Application Tracker**\n\n"
                "Record application status and progress."
            )
        else:
            st.error("Could not load all dashboard statistics.")
            for response in responses:
                if response.status_code != 200:
                    show_error(response)
    except requests.RequestException:
        st.error("Backend connection failed.")


# ---------------- RESUME MANAGEMENT ----------------
elif page == "Resumes":
    st.header("Resume Management")

    uploaded_file = st.file_uploader(
        "Upload your resume (PDF only)",
        type=["pdf"],
    )

    if st.button("Upload Resume", type="primary"):
        if uploaded_file is None:
            st.warning("Choose a PDF first.")
        else:
            try:
                response = api_request(
                    "POST",
                    "/resume/upload",
                    files={
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            "application/pdf",
                        )
                    },
                )

                if response.status_code in (200, 201):
                    data = response.json()
                    st.success(data.get("message", "Resume uploaded."))
                    if data.get("ai_status") == "unavailable":
                        st.warning(
                            "Resume saved, but AI analysis "
                            "is currently unavailable."
                        )
                    if data.get("ai_analysis"):
                        st.subheader("Resume AI Analysis")
                        st.json(data["ai_analysis"])
                else:
                    show_error(response)
            except requests.RequestException:
                st.error("Could not connect to the backend.")

    st.divider()
    st.subheader("Your Resumes")

    try:
        resumes = load_list("/resume/list", "resumes")
        if resumes is None:
            pass
        elif resumes:
            st.dataframe(resumes, use_container_width=True)
        else:
            st.info("No resumes uploaded yet.")
    except requests.RequestException:
        st.error("Could not load resumes.")


# ---------------- JOB DESCRIPTIONS ----------------
elif page == "Job Descriptions":
    st.header("Job Description Management")

    with st.form("job_form"):
        title = st.text_input("Job title")
        company = st.text_input("Company")
        description = st.text_area(
            "Paste the complete job description",
            height=220,
        )
        submitted = st.form_submit_button("Save Job Description")

    if submitted:
        if not title.strip() or not description.strip():
            st.warning("Job title and description are required.")
        else:
            try:
                response = api_request(
                    "POST",
                    "/job/create",
                    json={
                        "title": title.strip(),
                        "company": company.strip() or None,
                        "description": description.strip(),
                    },
                )

                if response.status_code in (200, 201):
                    data = response.json()
                    st.success(
                        data.get("message", "Job description saved.")
                    )
                    if data.get("ai_status") == "unavailable":
                        st.warning(
                            "Job saved, but AI analysis "
                            "is currently unavailable."
                        )
                    if data.get("ai_analysis"):
                        st.subheader("Job AI Analysis")
                        st.json(data["ai_analysis"])
                else:
                    show_error(response)
            except requests.RequestException:
                st.error("Could not connect to the backend.")

    st.divider()
    st.subheader("Saved Job Descriptions")

    try:
        jobs = load_list("/job/list", "jobs")
        if jobs is None:
            pass
        elif jobs:
            st.dataframe(
                [
                    {
                        "Job ID": job["job_id"],
                        "Title": job["title"],
                        "Company": job.get("company") or "Not specified",
                    }
                    for job in jobs
                ],
                use_container_width=True,
            )
        else:
            st.info("No job descriptions saved yet.")
    except requests.RequestException:
        st.error("Could not load job descriptions.")


# ---------------- AI MATCHING ----------------
elif page == "AI Matching":
    st.header("🎯 AI Resume–Job Matching")
    st.write(
        "Compare a saved resume with a job description "
        "to identify matching skills, missing requirements, "
        "skill gaps, and recommendations."
    )

    try:
        resumes_response = api_request("GET", "/resume/list")
        jobs_response = api_request("GET", "/job/list")

        if (
            resumes_response.status_code != 200
            or jobs_response.status_code != 200
        ):
            st.error("Could not load resumes or job descriptions.")
        else:
            resumes = resumes_response.json().get("resumes", [])
            jobs = jobs_response.json().get("jobs", [])

            if not resumes:
                st.info("Upload a resume first in Resume Management.")
            elif not jobs:
                st.info(
                    "Save a job description first in "
                    "Job Description Management."
                )
            else:
                resume_options = {
                    f'{item["filename"]} (ID: {item["resume_id"]})': item[
                        "resume_id"
                    ]
                    for item in resumes
                }
                job_options = {
                    (
                        f'{item["title"]} - '
                        f'{item.get("company") or "Unknown company"} '
                        f'(ID: {item["job_id"]})'
                    ): item["job_id"]
                    for item in jobs
                }

                selected_resume = st.selectbox(
                    "Select resume",
                    options=list(resume_options.keys()),
                )
                selected_job = st.selectbox(
                    "Select job description",
                    options=list(job_options.keys()),
                )

                match_key = (
                    resume_options[selected_resume],
                    job_options[selected_job],
                )

                if st.session_state.latest_match_key != match_key:
                    st.session_state.latest_match = None

                if st.button(
                    "Analyze Match",
                    type="primary",
                    use_container_width=True,
                ):
                    with st.spinner("Comparing your resume with the job..."):
                        try:
                            response = api_request(
                                "POST",
                                f"/job/{match_key[1]}/match/{match_key[0]}",
                            )

                            if response.status_code == 200:
                                data = response.json()
                                result = data.get("match_analysis")
                                if result is None:
                                    result = data.get("result", {})

                                result = parse_analysis_result(result)
                                if result:
                                    st.session_state.latest_match = result
                                    st.session_state.latest_match_key = (
                                        match_key
                                    )
                                    st.session_state.latest_match_resume = (
                                        selected_resume
                                    )
                                    st.session_state.latest_match_job = (
                                        selected_job
                                    )
                                else:
                                    st.error(
                                        "The backend returned no "
                                        "readable match analysis."
                                    )
                            else:
                                show_error(response)
                        except requests.RequestException:
                            st.error("Could not connect to the backend.")

                result = st.session_state.latest_match
                if (
                    result
                    and st.session_state.latest_match_key == match_key
                ):
                    st.divider()
                    st.subheader("Match Results")
                    st.caption(
                        f"{st.session_state.latest_match_resume} "
                        f"↔ {st.session_state.latest_match_job}"
                    )

                    try:
                        score = max(
                            0, min(100, int(result.get("match_score", 0)))
                        )
                    except (ValueError, TypeError):
                        score = 0

                    try:
                        semantic_score = max(
                            0,
                            min(100, int(result.get("semantic_similarity", 0))),
                        )
                    except (ValueError, TypeError):
                        semantic_score = 0

                    col1, col2 = st.columns([1, 2])
                    with col1:
                        st.metric("LLM Match Score", f"{score}%")
                        st.progress(score / 100)
                        if semantic_score > 0:
                            st.metric(
                                "Vector Similarity (Embeddings)",
                                f"{semantic_score}%",
                                help="Cosine similarity computed using gemini-embedding-001",
                            )
                    with col2:
                        st.markdown("**Key Strengths**")
                        strengths = result.get("strengths", [])
                        if strengths:
                            for item in strengths:
                                st.write(f"✅ {item}")
                        else:
                            st.info("No strengths returned.")

                    tab1, tab2, tab3 = st.tabs(
                        [
                            "📊 Skills & Gaps",
                            "📋 Requirements & Eligibility",
                            "🚀 Resume & Interview Prep",
                        ]
                    )

                    with tab1:
                        c1, c2 = st.columns(2)
                        with c1:
                            st.subheader("Matching Skills")
                            for skill in result.get("matching_skills", []):
                                st.success(skill)
                        with c2:
                            st.subheader("Missing Skills")
                            for skill in result.get("missing_skills", []):
                                st.warning(skill)

                        st.subheader("Skill Gaps")
                        for item in result.get("skill_gaps", []):
                            st.write(f"• {item}")

                    with tab2:
                        render_extended_match_analysis(result)

                    with tab3:
                        st.subheader("Actionable Recommendations")
                        for index, item in enumerate(
                            result.get("recommendations", []), start=1
                        ):
                            st.write(f"{index}. {item}")

                        with st.expander("View complete AI JSON response"):
                            st.json(result)

                    report_md = (
                        f"# AI Match Report ({score}%)\n\n"
                        f"**Resume:** {st.session_state.latest_match_resume}\n"
                        f"**Job:** {st.session_state.latest_match_job}\n\n"
                        f"## Matching Skills\n"
                        + "\n".join(
                            f"- {s}"
                            for s in result.get("matching_skills", [])
                        )
                        + "\n\n## Missing Skills\n"
                        + "\n".join(
                            f"- {s}" for s in result.get("missing_skills", [])
                        )
                        + "\n\n## Recommendations\n"
                        + "\n".join(
                            f"- {r}"
                            for r in result.get("recommendations", [])
                        )
                    )

                    st.download_button(
                        label="⬇️ Download Match Report (.md)",
                        data=report_md,
                        file_name="ai_match_report.md",
                        mime="text/markdown",
                    )

    except requests.RequestException:
        st.error("Could not connect to the backend.")


# ---------------- JOB APPLICATION TRACKER ----------------
elif page == "Job Applications":
    st.header("📊 Job Application Tracker")

    with st.form("application_form"):
        company = st.text_input("Company name")
        job_title = st.text_input("Job title")
        status = st.selectbox(
            "Application status",
            [
                "Applied",
                "Interview",
                "Selected",
                "Rejected",
                "On Hold",
            ],
        )
        submitted = st.form_submit_button("Add Application")

    if submitted:
        if not company.strip() or not job_title.strip():
            st.warning("Company and job title are required.")
        else:
            try:
                response = api_request(
                    "POST",
                    "/applications/create",
                    json={
                        "company": company.strip(),
                        "job_title": job_title.strip(),
                        "status": status,
                    },
                )

                if response.status_code in (200, 201):
                    st.success("Application added.")
                    st.rerun()
                else:
                    show_error(response)
            except requests.RequestException:
                st.error("Could not connect to the backend.")

    st.divider()
    st.subheader("Your Applications")

    try:
        applications = load_list("/applications/list", "applications")
        if applications is None:
            pass
        elif applications:
            st.dataframe(applications, use_container_width=True)
        else:
            st.info("No applications tracked yet.")
    except requests.RequestException:
        st.error("Could not load applications.")


# ---------------- MATCH HISTORY ----------------
elif page == "Match History":
    st.header("📚 AI Match History")
    st.write("Review previous resume-to-job matching analyses.")

    try:
        response = api_request("GET", "/job/match-history")
        if response.status_code != 200:
            show_error(response)
        else:
            matches = response.json().get("matches", [])
            if not matches:
                st.info(
                    "No saved match analyses yet. "
                    "Run an analysis in AI Matching first."
                )
            else:
                rows = []
                for match in matches:
                    result = parse_analysis_result(match.get("result", {}))
                    rows.append(
                        {
                            "Analysis ID": match.get("analysis_id"),
                            "Resume ID": match.get("resume_id"),
                            "Job ID": match.get("job_id"),
                            "Match Score": (
                                f'{result.get("match_score", 0)}%'
                            ),
                        }
                    )

                st.dataframe(rows, use_container_width=True)

                selected_id = st.selectbox(
                    "Select an analysis to view",
                    options=[match["analysis_id"] for match in matches],
                )

                selected_match = next(
                    (
                        match
                        for match in matches
                        if match["analysis_id"] == selected_id
                    ),
                    None,
                )

                if selected_match:
                    result = parse_analysis_result(
                        selected_match.get("result", {})
                    )
                    st.divider()
                    st.subheader("Saved Match Details")
                    st.metric(
                        "Match Score",
                        f'{result.get("match_score", 0)}%',
                    )

                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Matching Skills**")
                        for skill in result.get("matching_skills", []):
                            st.write(f"✅ {skill}")
                    with col2:
                        st.markdown("**Missing Skills**")
                        for skill in result.get("missing_skills", []):
                            st.write(f"⚠️ {skill}")

                    st.subheader("Recommendations")
                    for item in result.get("recommendations", []):
                        st.write(f"• {item}")

                    render_extended_match_analysis(result)

                    with st.expander("View complete analysis"):
                        st.json(result)

    except requests.RequestException:
        st.error("Could not connect to the backend.")