"""Student Performance Analysis: private workspace for each coaching institute."""
import pandas as pd
import streamlit as st

import auth_ui
import coaching
from ai_assistant import ask

st.set_page_config(page_title="Student Performance Analysis", page_icon=":material/school:", layout="wide")
coaching.init_db()

# Google se aaye verified user ko uske institute account mein le jaayein
if "institute" not in st.session_state and st.user.get("is_logged_in") and st.user.get("email_verified"):
    user = coaching.google_login(st.user.get("email"), st.user.get("name"))
    if user:
        st.session_state.institute = user

if "institute" not in st.session_state:
    auth_ui.show()
    st.stop()

iid, institute_name = st.session_state.institute
st.sidebar.subheader(institute_name)
if st.sidebar.button("Logout"):
    st.session_state.clear()
    if st.user.get("is_logged_in"):
        st.logout()
    st.rerun()
view = st.sidebar.radio("Page", ["Analysis", "Students", "AI assistant"])
df = coaching.get_students(iid)
st.title(view)

if view == "Students":
    with st.form("add", clear_on_submit=True):
        st.caption("Same roll number dobara save karne par record update hoga.")
        row = {c: st.text_input(c.replace("_", " ").capitalize()) for c in coaching.COLS}
        if st.form_submit_button("Student save karein"):
            try:
                coaching.save_students(iid, pd.DataFrame([row]))
                st.rerun()
            except ValueError as e:
                st.error(str(e))
    file = st.file_uploader("CSV se import karein. Columns: " + ", ".join(coaching.COLS), type="csv")
    if file and st.button("CSV import karein"):
        try:
            coaching.save_students(iid, pd.read_csv(file, dtype={"roll_no": str}))
            st.rerun()
        except ValueError as e:
            st.error(str(e))
    st.dataframe(df.drop(columns="id"), hide_index=True)
    if len(df):
        labels = {i: f"{r} - {n}" for i, r, n in zip(df.id, df.roll_no, df["name"])}
        target = st.selectbox("Student delete karein", list(labels), format_func=labels.get, index=None)
        if target and st.button("Delete karein"):
            coaching.delete_student(iid, target)
            st.rerun()
elif df.empty:
    st.info("Abhi koi student nahi hai. Students page se add karein.")
elif view == "Analysis":
    batch = st.selectbox("Batch", ["Sabhi", *sorted(df.batch.unique())])
    if batch != "Sabhi":
        df = df[df.batch == batch]
    a, b, c, d = st.columns(4)
    a.metric("Students", len(df))
    b.metric("Average score", f"{df.current_score.mean():.1f}")
    c.metric("Average attendance", f"{df.attendance.mean():.1f}%")
    d.metric("High risk", int((df.risk == "High").sum()))
    st.subheader("Risk level")
    st.bar_chart(df.risk.value_counts())
    st.subheader("Attendance aur score")
    st.scatter_chart(df, x="attendance", y="current_score", color="risk")
    st.subheader("Jin students par dhyan dena hai")
    st.dataframe(df[df.risk != "Low"].sort_values("current_score").drop(columns="id"), hide_index=True)
    st.caption("High: score 50 se kam ya attendance 60% se kam. Medium: score 65 se kam ya attendance 75% se kam.")
else:
    st.caption("Scores, attendance aur study hours AI service (Google Gemini) ko jaate hain; naam aur roll number column nahi bheje jaate.")
    chat = st.session_state.setdefault("chat", [])
    for m in chat:
        st.chat_message(m["role"]).write(m["content"])
    question = st.chat_input("Jaise: kin students par pehle dhyan doon?")
    if question:
        chat.append({"role": "user", "content": question})
        st.chat_message("user").write(question)
    # Answer whenever the last message is unanswered, so an interrupted run is retried.
    if chat and chat[-1]["role"] == "user":
        with st.chat_message("assistant"):
            with st.spinner("Jawab aa raha hai, thoda rukein...", show_time=True):
                answer = ask(df, chat[-9:])
            st.write(answer)
        chat.append({"role": "assistant", "content": answer})
