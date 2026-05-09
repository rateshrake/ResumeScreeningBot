from Agents import get_Analysis
import streamlit as st
import io
from langchain.messages import HumanMessage, AIMessage
import time
import re







# ── page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Document Extractor",
    page_icon="📄",
    layout="wide",
)

# ── custom css ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2rem; padding-bottom: 2rem; }

/* variable badge */
.var-badge {
    display: inline-block;
    font-family: monospace;
    font-size: 12px;
    padding: 2px 10px;
    border-radius: 6px;
    background: rgba(56,132,255,0.12);
    color: #3884ff;
    border: 1px solid rgba(56,132,255,0.25);
    margin-left: 8px;
    vertical-align: middle;
}

/* status bar */
.status-bar {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    color: rgba(128,128,128,0.75);
    margin-top: 6px;
}

/* output preview */
.output-box {
    font-family: monospace;
    font-size: 12px;
    background: rgba(128,128,128,0.06);
    border: 1px solid rgba(128,128,128,0.15);
    border-radius: 8px;
    padding: 10px 14px;
    min-height: 60px;
    white-space: pre-wrap;
    word-break: break-word;
    color: rgba(128,128,128,0.9);
    line-height: 1.6;
}
.output-label {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: rgba(128,128,128,0.6);
    margin-bottom: 6px;
}
.len-badge {
    font-family: monospace;
    font-size: 11px;
    color: rgba(128,128,128,0.5);
    margin-top: 4px;
}

hr.thin { border: none; border-top: 1px solid rgba(128,128,128,0.15); margin: 1.2rem 0; }
</style>
""", unsafe_allow_html=True)


# ── text extraction helpers ───────────────────────────────────────────────────
def extract_from_pdf(file_bytes: bytes) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception as e:
        return f"[PDF extraction error: {e}]"


def extract_from_docx(file_bytes: bytes) -> str:
    try:
        import mammoth
        result = mammoth.extract_raw_text(io.BytesIO(file_bytes))
        return result.value.strip()
    except ImportError:
        pass
    try:
        from docx import Document
        doc = Document(io.BytesIO(file_bytes))
        return "\n".join(p.text for p in doc.paragraphs).strip()
    except Exception as e:
        return f"[DOCX extraction error: {e}]"


def extract_text(uploaded_file) -> str:
    name = uploaded_file.name.lower()
    raw = uploaded_file.read()
    if name.endswith(".pdf"):
        return extract_from_pdf(raw)
    elif name.endswith((".docx", ".doc")):
        return extract_from_docx(raw)
    else:
        return raw.decode("utf-8", errors="replace").strip()


# ── session state init ────────────────────────────────────────────────────────
for key in ("resume", "requirements"):
    if key not in st.session_state:
        st.session_state[key] = ""

# input mode per panel: "document" | "paste"
for key in ("resume_mode", "requirements_mode"):
    if key not in st.session_state:
        st.session_state[key] = "document"


# ── header ────────────────────────────────────────────────────────────────────
st.markdown("## 📄 Resume Screeing Tool")
st.markdown(
    "Choose an input method for each panel — upload a file or paste text. "
    "Both are stored in `resume` and `requirements`."
)
st.markdown('<hr class="thin">', unsafe_allow_html=True)


# ── panel renderer ────────────────────────────────────────────────────────────
def render_panel(col, label: str, var_name: str, placeholder: str):
    mode_key = f"{var_name}_mode"

    with col:
        # ── title ─────────────────────────────────────────────────────────────
        st.markdown(
            f'<div style="display:flex;align-items:center;margin-bottom:14px;">'
            f'<span style="font-weight:600;font-size:15px;">{label}</span>'
            f'<span class="var-badge">{var_name}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # ── toggle buttons ────────────────────────────────────────────────────
        btn_doc, btn_paste, _ = st.columns([1.3, 1.3, 2])

        with btn_doc:
            is_doc = st.session_state[mode_key] == "document"
            if st.button(
                "📄  Document",
                key=f"btn_doc_{var_name}",
                type="primary" if is_doc else "secondary",
                use_container_width=True,
            ):
                if not is_doc:
                    st.session_state[mode_key] = "document"
                    st.rerun()

        with btn_paste:
            is_paste = st.session_state[mode_key] == "paste"
            if st.button(
                "📋  Paste text",
                key=f"btn_paste_{var_name}",
                type="primary" if is_paste else "secondary",
                use_container_width=True,
            ):
                if not is_paste:
                    st.session_state[mode_key] = "paste"
                    st.rerun()

        st.write("")  # small spacer

        # ── active input ──────────────────────────────────────────────────────
        if st.session_state[mode_key] == "document":
            uploaded = st.file_uploader(
                f"Upload {label} file",
                type=["pdf", "docx", "doc", "txt", "md"],
                key=f"upload_{var_name}",
                label_visibility="collapsed",
                help="Supports PDF, DOCX, TXT, MD",
            )
            if uploaded:
                extracted = extract_text(uploaded)
                st.session_state[var_name] = extracted
                st.caption(f"✓ Extracted **{len(extracted):,} chars** from {uploaded.name}")

        else:  # paste mode
            pasted = st.text_area(
                "Paste text",
                value=st.session_state[var_name],
                placeholder=placeholder,
                height=220,
                key=f"ta_{var_name}",
                label_visibility="collapsed",
            )
            if pasted != st.session_state[var_name]:
                st.session_state[var_name] = pasted

        # ── status + clear ────────────────────────────────────────────────────
        val = st.session_state[var_name]
        dot  = "🟢" if val.strip() else "⚪"
        info = f"{len(val):,} chars · ready" if val.strip() else "empty"

        stat_col, clear_col = st.columns([5, 1])
        with stat_col:
            st.markdown(
                f'<div class="status-bar">{dot} &nbsp;{info}</div>',
                unsafe_allow_html=True,
            )
        with clear_col:
            if st.button("✕ Clear", key=f"clear_{var_name}", use_container_width=True):
                st.session_state[var_name] = ""
                st.rerun()


# ── render both panels ────────────────────────────────────────────────────────
col_left, col_right = st.columns(2, gap="large")

render_panel(
    col_left,
    label="Resume",
    var_name="resume",
    placeholder="Paste résumé text here…",
)
render_panel(
    col_right,
    label="requirements",
    var_name="requirements",
    placeholder="Paste job description / requirements here…",
)



resume: str = st.session_state["resume"]
requirements: str = st.session_state["requirements"]


import streamlit as st

def show_snackbar(msg):
    st.markdown(f"""
    <style>
    .snackbar {{
        position: fixed;
        bottom: 30px;
        left: 50%;
        transform: translateX(-50%);
        background-color: #d32f2f;
        color: white;
        padding: 14px 24px;
        border-radius: 8px;
        font-size: 16px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.3);
        z-index: 9999;
        animation: slideFade 3s ease forwards;
    }}

    @keyframes slideFade {{
        0% {{
            opacity: 0;
            transform: translate(-50%, 50px);
        }}
        10% {{
            opacity: 1;
            transform: translate(-50%, 0);
        }}
        80% {{
            opacity: 1;
            transform: translate(-50%, 0);
        }}
        100% {{
            opacity: 0;
            transform: translate(-50%, 50px);
        }}
    }}
    </style>

    <div class="snackbar">
        ⚠️ {msg}
    </div>
    """, unsafe_allow_html=True)

# ── action section ────────────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True) # Add a little vertical space

# Create 3 columns to center the button and control its size
# The ratios [1.5, 1, 1.5] make the middle column "medium" sized
col1, col2, col3 = st.columns([1.5, 1, 1.5])

with col2:
    # use_container_width=True makes it fill the middle column perfectly
    analyze_clicked = st.button("🔍 Analyse", type="primary", use_container_width=True)

response = ""




def parse_tool_messages(messages: list) -> dict:
    """Extract structured data from agent tool messages."""
    result = {
        "candidate_name": "",
        "candidate_title": "",
        "candidate_location": "",
        "skill_match_pct": None,
        "skill_missing": [],
        "skill_rating": None,
        "skill_notes": "",
        "exp_fit_pct": None,
        "exp_companies": [],
        "exp_roles": [],
        "exp_rating": None,
        "exp_notes": "",
        "decision": "",
        "score": None,
    }

    for m in messages:
        role = getattr(m, "type", "") or getattr(m, "role", "")
        content = m.content if hasattr(m, "content") else str(m)
        if not isinstance(content, str):
            content = str(content)

        # Parse human message for candidate name / title / location
        if role == "human":
            lines = content.strip().splitlines()
            for line in lines:
                line = line.strip()
                if "|" in line and not result["candidate_name"]:
                    parts = [p.strip() for p in line.split("|")]
                    result["candidate_name"] = parts[0]
                    result["candidate_location"] = parts[1] if len(parts) > 1 else ""
                if "Data Scientist" in line or "Engineer" in line and not result["candidate_title"]:
                    result["candidate_title"] = line.split("|")[0].strip()

        # Parse skill_agent tool result
        if "MATCH:" in content:
            m_match = re.search(r"MATCH:\s*(\d+)%", content)
            m_missing = re.search(r"MISSING:\s*\[([^\]]*)\]", content)
            m_rating = re.search(r"RATING:\s*([\d.]+)/10", content)
            m_notes = re.search(r"NOTES:\s*(.+)", content, re.DOTALL)
            if m_match:
                result["skill_match_pct"] = int(m_match.group(1))
            if m_missing:
                result["skill_missing"] = [s.strip() for s in m_missing.group(1).split(",") if s.strip()]
            if m_rating:
                result["skill_rating"] = float(m_rating.group(1))
            if m_notes:
                result["skill_notes"] = m_notes.group(1).strip()

        # Parse exp_matcher tool result
        if "FIT:" in content:
            m_fit = re.search(r"FIT:\s*(\d+)%", content)
            m_companies = re.search(r"COMPANIES:\s*\[([^\]]*)\]", content)
            m_roles = re.search(r"ROLES:\s*\[([^\]]*)\]", content)
            m_rating = re.search(r"RATING:\s*([\d.]+)/10", content)
            m_notes = re.search(r"NOTES:\s*(.+)", content, re.DOTALL)
            if m_fit:
                result["exp_fit_pct"] = int(m_fit.group(1))
            if m_companies:
                result["exp_companies"] = [s.strip() for s in m_companies.group(1).split(",") if s.strip()]
            if m_roles:
                result["exp_roles"] = [s.strip() for s in m_roles.group(1).split(",") if s.strip()]
            if m_rating:
                result["exp_rating"] = float(m_rating.group(1))
            if m_notes:
                result["exp_notes"] = m_notes.group(1).strip()

        # Parse final AI decision
        if "APPROVE" in content or "REJECT" in content:
            if "APPROVE" in content:
                result["decision"] = "APPROVE"
            elif "REJECT" in content:
                result["decision"] = "REJECT"
            m_score = re.search(r"Score[:\s]*(\d+)/100", content)
            if m_score:
                result["score"] = int(m_score.group(1))

    return result


def render_analysis_result(messages: list):
    """Render a clean resume screening result card in Streamlit."""
    data = parse_tool_messages(messages)

    approved = data["decision"] == "APPROVE"
    decision_color = "green" if approved else "red"
    decision_label = "✅ Approved" if approved else "❌ Rejected"

    # ── Header ───────────────────────────────────────────────────────────────
    col_name, col_badge = st.columns([3, 1])
    with col_name:
        st.markdown(f"### {data['candidate_name'] or 'Candidate'}")
        if data["candidate_title"] or data["candidate_location"]:
            st.caption(f"{data['candidate_title']}  ·  {data['candidate_location']}")
    with col_badge:
        st.markdown(
            f"<div style='text-align:right; padding-top:8px;'>"
            f"<span style='background:{'#d4edda' if approved else '#f8d7da'};"
            f"color:{'#155724' if approved else '#721c24'};"
            f"padding:6px 14px; border-radius:8px; font-size:14px; font-weight:600;'>"
            f"{decision_label}</span></div>",
            unsafe_allow_html=True,
        )

    st.divider()

    # ── Metric row ───────────────────────────────────────────────────────────
    c1, c2, c3 = st.columns(3)
    c1.metric("Skill match", f"{data['skill_match_pct']}%" if data["skill_match_pct"] else "—",
              f"Rating {data['skill_rating']}/10" if data["skill_rating"] else None)
    c2.metric("Experience fit", f"{data['exp_fit_pct']}%" if data["exp_fit_pct"] else "—",
              f"Rating {data['exp_rating']}/10" if data["exp_rating"] else None)
    c3.metric("Overall score", f"{data['score']} / 100" if data["score"] else "—")

    st.divider()

    # ── Detail cards ─────────────────────────────────────────────────────────
    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("**Skill analysis**")
        if data["skill_notes"]:
            st.caption(data["skill_notes"])
        if data["skill_missing"]:
            st.markdown("Missing skills:")
            for skill in data["skill_missing"]:
                st.markdown(f"- `{skill}`")

    with col_b:
        st.markdown("**Experience**")
        if data["exp_notes"]:
            st.caption(data["exp_notes"])
        if data["exp_companies"]:
            st.markdown("Companies: " + ", ".join(f"`{c}`" for c in data["exp_companies"]))
        if data["exp_roles"]:
            st.markdown("Roles: " + ", ".join(f"`{r}`" for r in data["exp_roles"]))


# ── Usage ─────────────────────────────────────────────────────────────────────
# In your Streamlit app:
#
resume = """
Sreeram Kalluri | Hyderabad, India
Data Scientist | 5+ years experience
Skills: Python, LangChain, TensorFlow, AWS EC2, MLflow, Docker, Kubernetes
Experience: ZignaAI (Cohere Health) - Senior ML Engineer
Projects: LangGraph multi-agent systems, production ML pipelines
"""

job_desc = """
Senior ML Engineer - Remote (India)
Requirements: 4+ years Python/ML experience, LangChain preferred
Must have: AWS, Docker, MLflow
Location: Hyderabad market rates
"""




if analyze_clicked:
    if resume.strip() and requirements.strip():
        # Display a loading spinner while the API call runs
        with st.spinner("⏳ Analyzing resume against requirements... Please wait."):
            res = get_Analysis(resume, job_desc)
            render_analysis_result(res["messages"])
    else:
        with st.spinner("⏳ Analyzing resume against requirements... Please wait."):
            res = get_Analysis(resume, job_desc)
            render_analysis_result(res["messages"])
        st.toast("Upload both REQUIREMENTS and RESUME to analyze!", icon="⚠️")

