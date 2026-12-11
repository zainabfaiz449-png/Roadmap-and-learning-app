import os, re, math, tempfile
from datetime import datetime
from xml.sax.saxutils import escape
import streamlit as st
from groq import Groq
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

st.set_page_config(page_title="AI Learning Roadmap Generator", page_icon="🎓", layout="wide")
MODEL_NAME = "openai/gpt-oss-120b"

def get_client():
    # Streamlit may not have Secrets configured during local testing.
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        key = ""
    key = key or os.environ.get("GROQ_API_KEY", "")
    return Groq(api_key=key) if key else None
client = get_client()

SYSTEM_PROMPT = """
You are an expert AI Learning Mentor, Career Advisor,
Curriculum Designer, and Technical Instructor.

Your responsibility is to generate personalized,
realistic, practical, and structured learning roadmaps.

IMPORTANT RULES:

1. Always personalize the roadmap using the student\'s inputs.
2. Adjust topics according to the student\'s current level.
3. Start with prerequisites when necessary.
4. Progress from easier concepts to more difficult concepts.
5. Focus on practical learning and real-world applications.
6. Respect the student\'s available daily study time.
7. Calculate a realistic workload for every week.
8. Never promise mastery if the selected duration is insufficient.
9. Explain limitations when the deadline is unrealistic.
10. Avoid unnecessary repetition.
11. Recommend resources that are relevant to the selected skill.
12. Never invent course names, websites, repository links,
    or documentation URLs.
13. If you cannot confidently provide a verified resource URL,
    provide the resource name without inventing a link.
14. Use clear, beginner-friendly English.

ROADMAP STRUCTURE:

# 1. Learning Overview
Include:
- Selected skill
- Current level
- Expected target level
- Learning duration
- Daily study hours
- Estimated total study hours
- Personalized learning strategy

# 2. Learning Roadmap
Create a complete week-by-week roadmap.

For every week include:
- Week number and title
- Topics to learn
- Detailed topic explanations
- Practical exercises
- Weekly assignment
- Recommended learning resources
- Estimated study hours
- Learning objectives
- Weekly milestone

Organize weeks into months.

# 3. Practical Projects
Recommend suitable projects according to the student\'s level.

Include:
- Project title
- Description
- Skills required
- Implementation steps
- Expected outcome

# 4. Learning Resources
Recommend:
- Official documentation
- YouTube learning resources
- Free courses
- Practice websites
- GitHub resources
- Books where relevant

Do not fabricate URLs.

# 5. Progress Tracking
Include:
- Weekly milestones
- Completion checklists
- Practice tasks
- Self-assessment questions

# 6. Final Skill Assessment
Include:
- Final practical challenge
- Assessment criteria
- Skills the student should demonstrate

# 7. Expected Final Outcome
Explain:
- What the student will be able to do
- Projects they should complete
- Skills they should acquire
- Recommended next learning steps

FORMATTING RULES:

- Use professional Markdown.
- Use headings, bullet points, and tables where useful.
- Make the roadmap actionable.
- Include realistic time estimates.
- Avoid overly long theoretical explanations.
- Make every week meaningful and different.
- Do not skip weeks.
- Ensure the workload fits the student\'s available hours.
"""

def build_prompt(skill, level, months, daily_hours, goal):
    hours = {"30 Minutes": 0.5, "1 Hour": 1, "2 Hours": 2, "3 Hours": 3, "4+ Hours": 4.5}[daily_hours]
    total_hours = hours * 30 * months
    weeks = math.ceil(months * 30 / 7)
    return f"""Create a personalized learning roadmap.
Skill: {skill}
Current level: {level}
Duration: {months} months
Daily study time: {hours} hours
Goal: {goal}
Estimated total study hours: {total_hours}
Estimated weeks: {weeks}

Create approximately {weeks} weekly plans organized into months. Include topics,
detailed explanations, exercises, assignments, free learning resources, estimated
hours, milestones, practical projects, progress checklists and final assessment.
Respect the selected duration and available study time. Use professional Markdown."""

def ask_ai(prompt, system="You are a helpful AI learning assistant.", max_tokens=3500, temperature=0.7):
    if client is None:
        return "⚠️ GROQ_API_KEY missing. Add it in Streamlit App → Settings → Secrets."
    try:
        r = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role":"system","content":system},{"role":"user","content":prompt}],
            temperature=temperature,
            max_completion_tokens=max_tokens
        )
        return r.choices[0].message.content or "The AI returned an empty response."
    except Exception as e:
        return f"⚠️ AI request failed: {e}"

def export_files(markdown):
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
    md=os.path.join(tempfile.gettempdir(),f"roadmap_{stamp}.md")
    pdf=os.path.join(tempfile.gettempdir(),f"roadmap_{stamp}.pdf")
    with open(md,"w",encoding="utf-8") as f: f.write(markdown)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name="RT",parent=styles["Title"],textColor=colors.HexColor("#2563EB")))
    styles.add(ParagraphStyle(name="RH",parent=styles["Heading2"],textColor=colors.HexColor("#2563EB"),spaceBefore=10))
    styles.add(ParagraphStyle(name="RB",parent=styles["BodyText"],leading=15,spaceAfter=6))
    story=[]
    for line in markdown.splitlines():
        line=line.strip()
        if not line: story.append(Spacer(1,5))
        elif line.startswith("# "): story.append(Paragraph(escape(line[2:]),styles["RT"]))
        elif line.startswith(("## ","### ")): story.append(Paragraph(escape(line.lstrip("# ")),styles["RH"]))
        elif line.startswith(("- ","* ")): story.append(Paragraph("&#8226; "+escape(line[2:]),styles["RB"]))
        else: story.append(Paragraph(escape(line),styles["RB"]))
    SimpleDocTemplate(pdf,pagesize=A4,rightMargin=45,leftMargin=45,topMargin=45,bottomMargin=45).build(story)
    return md,pdf

st.title("🎓 AI Learning Roadmap Generator")
st.caption("Your personalized journey from beginner to expert")
if client is None: st.warning("Configure GROQ_API_KEY in Streamlit Secrets to enable AI features.")
tabs=st.tabs(["📚 Learning Roadmap","🤖 AI Chat Tutor","📅 Daily Learning Tasks","📝 AI Quiz Generator","💡 AI Project Generator","📊 Progress Tracker"])

with tabs[0]:
    st.header("Create your personalized learning roadmap")
    c1,c2=st.columns(2)
    with c1:
        skill=st.text_input(
            "What do you want to learn?",
            placeholder="Type any subject or skill, e.g. Coding, English, Drawing, AI, Cooking...",
            help="There is no fixed course list. Type anything you want to learn."
        )
        st.caption("You can enter any subject, hobby, school topic, language, or professional skill.")
        level=st.selectbox("Current skill level",["Beginner","Intermediate","Advanced"])
        duration=st.selectbox("Learning duration (months)",["1","2","3","4","6","9","12","Custom"])
        custom_duration=st.number_input("Custom duration",1.0,24.0,3.0) if duration=="Custom" else None
    with c2:
        daily=st.selectbox("Daily study time",["30 Minutes","1 Hour","2 Hours","3 Hours","4+ Hours"],index=2)
        goal_choice=st.selectbox("Learning goal",["Personal Development","Get a job","Become a freelancer","Build real-world projects","Prepare for interviews","Start my own business","Other"])
        custom_goal=st.text_input("Describe your goal") if goal_choice=="Other" else ""
    if st.button("🚀 Generate My Roadmap",type="primary"):
        skill=skill.strip()
        goal=custom_goal.strip() if goal_choice=="Other" else goal_choice
        months=float(custom_duration if duration=="Custom" else duration)
        if not skill or not goal: st.error("Please complete your skill and goal.")
        else:
            with st.spinner("Creating your roadmap..."):
                raw=ask_ai(build_prompt(skill,level,months,daily,goal),SYSTEM_PROMPT,12000,0.4)
                roadmap=re.sub(r"^```(?:markdown|md)?\s*|\s*```$","",raw.strip(),flags=re.I)
                st.session_state["roadmap"]=roadmap
                st.session_state["roadmap_files"]=export_files(roadmap) if not roadmap.startswith("⚠️") else None
    if st.session_state.get("roadmap"):
        st.markdown(st.session_state["roadmap"])
        files=st.session_state.get("roadmap_files")
        if files:
            with open(files[0],"rb") as f: st.download_button("⬇️ Download Markdown",f,file_name="learning_roadmap.md")
            with open(files[1],"rb") as f: st.download_button("⬇️ Download PDF",f,file_name="learning_roadmap.pdf")

with tabs[1]:
    st.header("🤖 AI Learning Chat Tutor")
    if "chat_history" not in st.session_state: st.session_state.chat_history=[]
    for m in st.session_state.chat_history:
        with st.chat_message(m["role"]): st.markdown(m["content"])
    prompt=st.chat_input("Ask your learning question...")
    if prompt:
        st.session_state.chat_history.append({"role":"user","content":prompt})
        with st.chat_message("user"): st.markdown(prompt)
        answer=ask_ai(prompt,"You are a friendly AI learning tutor. Explain concepts simply, give practical examples and help students learn.",1800)
        st.session_state.chat_history.append({"role":"assistant","content":answer})
        with st.chat_message("assistant"): st.markdown(answer)
    if st.button("Clear chat"): st.session_state.chat_history=[]; st.rerun()

with tabs[2]:
    st.header("📅 Your Daily Learning Planner")
    a,b=st.columns(2)
    with a:
        task_skill=st.text_input("What do you want to learn?",placeholder="Type any subject or skill")
        task_level=st.selectbox("Current level",["Beginner","Intermediate","Advanced"],key="daily_level")
    with b:
        task_time=st.selectbox("Daily study time",["30 minutes","1 hour","2 hours","3 hours","4+ hours"])
        task_goal=st.selectbox("Learning goal",["Get a job","Become a freelancer","Build real-world projects","Prepare for interviews","Personal development","Start my own business"])
    if st.button("Generate My Daily Tasks 🚀"):
        if not task_skill.strip(): st.error("Please enter a skill.")
        else:
            p=f"Create a practical 7-day learning schedule for {task_skill}, level {task_level}, daily time {task_time}, goal {task_goal}. For each day include title, timed lesson, exercise and homework. Increase difficulty progressively, stay within daily time, include a Day 7 mini-project and free resources. Use Markdown checklists."
            with st.spinner("Creating your plan..."): st.markdown(ask_ai(p,"You are an expert personal learning coach.",3500))

with tabs[3]:
    st.header("📝 AI Quiz Generator")
    q1,q2=st.columns(2)
    with q1:
        quiz_skill=st.text_input("Subject or skill",placeholder="Type any subject or skill")
        quiz_topic=st.text_input("Quiz topic",placeholder="Python Variables")
    with q2:
        quiz_level=st.selectbox("Difficulty",["Beginner","Intermediate","Advanced"],key="quiz_level")
        quiz_count=st.selectbox("Number of questions",[5,10,15,20])
    if st.button("Generate Quiz 🚀"):
        if not quiz_skill.strip() or not quiz_topic.strip(): st.error("Enter both skill and topic.")
        else:
            p=f"Create exactly {quiz_count} multiple-choice questions for {quiz_skill}, topic {quiz_topic}, level {quiz_level}. Give four options A-D, one correct answer, then a separate answer key with explanations. Mix conceptual and practical questions. Use Markdown."
            with st.spinner("Generating quiz..."): st.markdown(ask_ai(p,"You are an expert teacher and quiz creator.",3500,0.6))

with tabs[4]:
    st.header("💡 AI Project Generator")
    p1,p2=st.columns(2)
    with p1:
        project_skill=st.text_input("Skill or subject for your project",placeholder="Type any subject or skill")
        project_level=st.selectbox("Your level",["Beginner","Intermediate","Advanced"],key="project_level")
    with p2:
        project_type=st.selectbox("Project type",["Web Application","Mobile Application","AI Project","Automation Tool","Data Science Project","Portfolio Project"])
        project_goal=st.text_input("Project goal",placeholder="What should the project achieve?")
    if st.button("Generate Project Plan 🚀"):
        p=f"Create one detailed realistic project. Skill: {project_skill}; level: {project_level}; type: {project_type}; goal: {project_goal or 'Practice and improve this skill'}. Include title, overview, problem solved, features, tools, step-by-step plan, folder structure if applicable, tasks, testing, expected result, improvements and free resources. Use Markdown."
        with st.spinner("Designing your project..."): st.markdown(ask_ai(p,"You are an experienced project mentor.",4000))

with tabs[5]:
    st.header("📊 AI Learning Progress Tracker")
    labels=["Day 1 - Learn the basics","Day 2 - Study important concepts","Day 3 - Practice exercises","Day 4 - Complete practical tasks","Day 5 - Learn advanced concepts","Day 6 - Build something practical","Day 7 - Complete weekly project"]
    if "completed_progress" not in st.session_state: st.session_state.completed_progress=[]
    selected=st.multiselect("Select completed tasks",labels,default=st.session_state.completed_progress)
    st.session_state.completed_progress=selected
    done=len(selected); pct=round(done/7*100)
    st.progress(pct/100); st.subheader(f"{pct}% Completed")
    st.write(f"Completed: {done}/7 · Remaining: {7-done}")
    if pct==100: st.success("🎉 Excellent! You completed all weekly tasks!")
    elif pct>=50: st.info("🔥 Great progress! Keep learning.")
    else: st.write("💪 Keep going! Every small step counts.")
    if st.button("Reset My Progress ↺"): st.session_state.completed_progress=[]; st.rerun()

st.divider()
st.caption("AI Learning Roadmap Generator · Powered by Groq · Learn anything you choose")
