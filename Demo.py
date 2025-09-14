# Demo.py - canned answers + doc search (STREAMLIT)
import streamlit as st
import textwrap, re

st.set_page_config(layout="wide")
st.title("TELUS Crowd-AI Co-Pilot (Demo) — canned answers + doc search")

# ---------------- Sidebar: upload files ----------------
st.sidebar.header("Upload project docs (optional)")
uploaded_files = st.sidebar.file_uploader(
    "Drag & drop or browse files (txt or pdf). Name files like ProjectX_E12345.txt",
    type=["txt", "pdf"],
    accept_multiple_files=True,
)

# helper to read uploaded text (txt only here for simplicity)
def read_uploaded_text(f):
    try:
        raw = f.read()
        if isinstance(raw, bytes):
            return raw.decode("utf-8", errors="ignore")
        return str(raw)
    except Exception:
        return ""

index = {}
for f in uploaded_files or []:
    txt = read_uploaded_text(f)
    # project code from filename or file content
    m = re.search(r"(Project[A-Za-z0-9_-]+)", f.name, flags=re.IGNORECASE)
    if not m:
        m = re.search(r"(Project[A-Za-z0-9_-]+)", txt, flags=re.IGNORECASE)
    project_code = m.group(1) if m else "UNKNOWN"
    emp_ids = re.findall(r"\bE[0-9]{3,6}\b", txt, flags=re.IGNORECASE)
    entry = {"fname": f.name, "text": txt, "employee_ids": emp_ids}
    index.setdefault(project_code, []).append(entry)

# ---------------- canned intents ----------------
# Feel free to edit reply texts to match your organization's wording
CANNED_REPLIES = {
    "password_reset": {
        "patterns": [r"forgot.*password", r"reset.*password", r"password.*forgot", r"password.*reset"],
        "reply": "To reset your password, go to the company password reset page: https://example.company/reset-password or contact IT support at it-support@company.com."
    },
    "account_locked": {
        "patterns": [r"account.*locked", r"locked.*account", r"unlock.*account"],
        "reply": "If your account is locked, request an unlock via the Self-Service Portal or contact IT (it-support@company.com). Expect up to 30 minutes for manual unlock."
    },
    "billing": {
        "patterns": [r"billing", r"invoice", r"charges", r"charge", r"bill"],
        "reply": "For billing or invoice questions, contact billing@vendor.com and include your Project code and Employee ID."
    },
    "payout": {
        "patterns": [r"payout", r"payment.*delayed", r"payment.*issue", r"payment.*status"],
        "reply": "If a payout is delayed, first check the payroll schedule. If you still have an issue, email payroll@vendor.com with Project code and Employee ID."
    },
    "mfa": {
        "patterns": [r"mfa", r"two[- ]factor", r"authenticator", r"2fa"],
        "reply": "For MFA issues, open the Authenticator app troubleshooting page or contact security@company.com for reset assistance."
    },
    "contact_support": {
        "patterns": [r"contact.*support", r"helpdesk", r"support.*contact"],
        "reply": "General support: it-support@company.com | Billing: billing@vendor.com | Payroll: payroll@vendor.com"
    },
    "working_hours": {
        "patterns": [r"working hours", r"support hours", r"office hours"],
        "reply": "Support hours: Mon–Fri 08:00–18:00 local time. For urgent issues outside hours, use the emergency contact."
    }
}

def match_canned(user_text):
    text = user_text.lower()
    for key, item in CANNED_REPLIES.items():
        for patt in item["patterns"]:
            if re.search(patt, text):
                return item["reply"]
    return None

# ---------------- UI layout ----------------
col1, col2 = st.columns([2,1])
with col1:
    st.subheader("Customer / Crowd Partner Chat")
    user_text = st.text_input("Type a message here...")
    emp_input = st.text_input("Employee ID (optional, e.g. E12345)")
    proj_input = st.text_input("Project code (optional, e.g. ProjectX)")
    if st.button("Send"):
        if not user_text.strip():
            st.warning("Type a message first.")
        else:
            # 1) try canned replies
            canned = match_canned(user_text)
            if canned:
                st.success("Bot: " + canned)
            else:
                # 2) payout/doc search fallback (only if payout-related or project data desired)
                if re.search(r"payout|payment|delayed|payroll", user_text, flags=re.IGNORECASE):
                    proj = proj_input or None
                    emp = emp_input or None
                    # try to extract from text too
                    if not proj:
                        m = re.search(r"(Project[A-Za-z0-9_-]+)", user_text, flags=re.IGNORECASE)
                        if m: proj = m.group(1)
                    if not emp:
                        m2 = re.search(r"\bE[0-9]{3,6}\b", user_text, flags=re.IGNORECASE)
                        if m2: emp = m2.group(0)
                    found = []
                    if proj and proj in index:
                        for doc in index[proj]:
                            txt = doc["text"]
                            if emp and re.search(re.escape(emp), txt, flags=re.IGNORECASE):
                                idx = txt.lower().find(emp.lower())
                                start = max(0, idx-120)
                                end = min(len(txt), idx+120)
                                found.append((doc["fname"], txt[start:end].strip()))
                            elif re.search(r"payout|payroll|pay", txt, flags=re.IGNORECASE):
                                found.append((doc["fname"], txt[:200].strip()))
                    else:
                        if emp:
                            for pc, docs in index.items():
                                for doc in docs:
                                    if any(emp.lower()==eid.lower() for eid in doc["employee_ids"]):
                                        txt = doc["text"]
                                        idx = txt.lower().find(emp.lower())
                                        start = max(0, idx-120)
                                        end = min(len(txt), idx+120)
                                        found.append((doc["fname"], pc + " : " + txt[start:end].strip()))
                    if found:
                        msg = "Found in uploaded docs:\n\n" + "\n\n".join([f"{n}: ...{s}..." for n,s in found[:3]])
                        st.success("Bot: " + msg)
                    else:
                        st.error("No confident answer from docs. Escalating to Agent Dashboard.")
                else:
                    # general fallback: escalate
                    st.info("Bot: I don't have a direct answer — escalating to Agent Dashboard.")

with col1:
    st.subheader("Chat Output")
    st.write("Conversation and results appear here (demo).")

# ---------------- Agent dashboard ----------------
with col2:
    st.subheader("Agent Dashboard")
    st.write("Indexed uploaded docs:")
    if not index:
        st.write("No docs uploaded.")
    else:
        for pc, docs in index.items():
            st.write(f"**{pc}**: {', '.join(d['fname'] for d in docs)}")
    agent_msg = st.text_area("Agent reply")
    if st.button("Send agent reply"):
        if agent_msg.strip():
            st.success("Agent reply sent (demo) — would appear in chat history in production.")
        else:
            st.warning("Type a reply first.")

st.markdown(textwrap.dedent("""
### Demo tips
- Try these inputs:
  - `Password forgot` → immediate password-reset reply.
  - `My payout is delayed` + set Employee ID = `E12345` and Project code = `ProjectX` (or upload `ProjectX_E12345.txt`) → doc snippet returned.
  - `Invoice not received` → billing contact reply.
- To make production-grade answers: replace the simple keyword matcher with an intent model or an embedding-based semantic search.
"""))