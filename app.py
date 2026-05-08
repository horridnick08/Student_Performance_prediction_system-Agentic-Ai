"""
app.py — StudyBuddy: Student Study Operating System
"""

import os, json, pickle, traceback
from datetime import date, timedelta, datetime
import numpy as np, pandas as pd
from flask import Flask, render_template, request, jsonify
import database as db

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Init database on startup ────────────────────────────
db.init_db()

# ── Load ML models (hidden from UI) ─────────────────────
MODEL_DIR = os.path.join(BASE_DIR, "model")
try:
    with open(os.path.join(MODEL_DIR, "rf_model.pkl"), "rb") as f:
        rf_model = pickle.load(f)
    with open(os.path.join(MODEL_DIR, "scaler.pkl"), "rb") as f:
        scaler = pickle.load(f)
    with open(os.path.join(MODEL_DIR, "label_encoders.pkl"), "rb") as f:
        label_encoders = pickle.load(f)
    target_le = label_encoders["__target__"]
    print("[OK] ML models loaded.")
except Exception:
    rf_model = scaler = label_encoders = target_le = None
    print("[WARN] ML models not found — prediction disabled.")


# ==========================================================
#  PAGE ROUTES
# ==========================================================
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/study")
def study_page():
    return render_template("study.html")

@app.route("/timetable")
def timetable_page():
    return render_template("timetable.html")

@app.route("/progress")
def progress_page():
    return render_template("progress.html")

@app.route("/predict")
def predict_page():
    return render_template("predict.html")


# ==========================================================
#  API: Subjects
# ==========================================================
@app.route("/api/subjects", methods=["GET"])
def api_get_subjects():
    return jsonify({"success": True, "subjects": db.get_subjects()})

@app.route("/api/subjects", methods=["POST"])
def api_add_subject():
    d = request.get_json() or {}
    name = d.get("name", "").strip()
    if not name:
        return jsonify({"success": False, "error": "Name required"}), 400
    color = d.get("color", "#7c3aed")
    sid = db.add_subject(name, color)
    if sid is None:
        return jsonify({"success": False, "error": "Subject already exists"}), 409
    return jsonify({"success": True, "id": sid})

@app.route("/api/subjects/<int:sid>", methods=["DELETE"])
def api_delete_subject(sid):
    db.delete_subject(sid)
    return jsonify({"success": True})


# ==========================================================
#  API: Marks
# ==========================================================
@app.route("/api/marks", methods=["GET"])
def api_get_marks():
    sid = request.args.get("subject_id", type=int)
    return jsonify({"success": True, "marks": db.get_marks(sid)})

@app.route("/api/marks", methods=["POST"])
def api_add_mark():
    d = request.get_json() or {}
    try:
        db.add_mark(
            int(d["subject_id"]), float(d["score"]),
            float(d.get("max_score", 100)),
            d.get("test_name", "Test"),
            d.get("date", date.today().isoformat()),
        )
        return jsonify({"success": True})
    except (KeyError, ValueError) as e:
        return jsonify({"success": False, "error": str(e)}), 400


# ==========================================================
#  API: Study Sessions
# ==========================================================
@app.route("/api/total-study-hours", methods=["GET"])
def api_total_study_hours():
    total_sec = db.get_total_study_sec()
    return jsonify({"success": True, "total_hours": round(total_sec / 3600, 1)})

@app.route("/api/sessions", methods=["GET"])
def api_get_sessions():
    dt = request.args.get("date")
    days = request.args.get("days", type=int)
    return jsonify({"success": True, "sessions": db.get_sessions(dt, days)})

@app.route("/api/sessions", methods=["POST"])
@app.route("/api/save-session", methods=["POST"])
def api_add_session():
    d = request.get_json() or {}
    try:
        db.add_session(
            int(d["subject_id"]), int(d["duration_sec"]),
            d.get("date", date.today().isoformat()),
        )
        return jsonify({"success": True})
    except (KeyError, ValueError) as e:
        return jsonify({"success": False, "error": str(e)}), 400


# ==========================================================
#  API: Timetable
# ==========================================================
@app.route("/api/timetable", methods=["GET"])
def api_get_timetable():
    return jsonify({"success": True, "entries": db.get_timetable()})

@app.route("/api/timetable", methods=["POST"])
def api_add_timetable():
    d = request.get_json() or {}
    try:
        db.add_timetable_entry(
            int(d["day"]), d["start_time"], d["end_time"], d["subject_name"]
        )
        return jsonify({"success": True})
    except (KeyError, ValueError) as e:
        return jsonify({"success": False, "error": str(e)}), 400

@app.route("/api/timetable/<int:eid>", methods=["DELETE"])
def api_delete_timetable(eid):
    db.delete_timetable_entry(eid)
    return jsonify({"success": True})


# ==========================================================
#  API: Daily Goals
# ==========================================================
@app.route("/api/goals", methods=["GET"])
def api_get_goal():
    dt = request.args.get("date", date.today().isoformat())
    return jsonify({"success": True, "goal": db.get_daily_goal(dt)})

@app.route("/api/goals", methods=["POST"])
def api_set_goal():
    d = request.get_json() or {}
    try:
        db.set_daily_goal(
            d.get("date", date.today().isoformat()),
            int(d.get("target_minutes", 180)),
        )
        return jsonify({"success": True})
    except (KeyError, ValueError) as e:
        return jsonify({"success": False, "error": str(e)}), 400


# ==========================================================
#  API: Dashboard (aggregated)
# ==========================================================
@app.route("/api/dashboard")
def api_dashboard():
    today = date.today().isoformat()
    today_sessions = db.get_sessions(dt=today)
    today_total_sec = sum(s["duration_sec"] for s in today_sessions)

    # Per-subject today
    subj_today = {}
    for s in today_sessions:
        n = s["subject_name"]
        subj_today[n] = subj_today.get(n, 0) + s["duration_sec"]

    # Streak
    streak = db.get_streak()

    # Weekly study
    this_week = db.get_weekly_study(0)
    last_week = db.get_weekly_study(1)
    this_week_total = sum(this_week.values())
    last_week_total = sum(last_week.values())

    # Consistency: days studied this week out of days elapsed
    days_elapsed = date.today().weekday() + 1
    days_studied = len(this_week)
    consistency = round(days_studied / max(days_elapsed, 1) * 100)

    # Goal
    goal = db.get_daily_goal(today)
    goal_target_sec = goal["target_minutes"] * 60
    goal_pct = min(100, round(today_total_sec / max(goal_target_sec, 1) * 100))

    # Subject stats
    subject_stats = db.get_subject_stats()

    # Insights
    insights = _generate_insights(subject_stats, this_week_total, last_week_total, streak)

    # Today's timetable
    dow = date.today().weekday()
    all_tt = db.get_timetable()
    today_tt = [e for e in all_tt if e["day"] == dow]

    # Badges
    badges = db.get_badges()

    return jsonify({
        "success": True,
        "today": {
            "date": today,
            "total_sec": today_total_sec,
            "per_subject": subj_today,
            "sessions": today_sessions,
        },
        "streak": streak,
        "consistency": consistency,
        "goal": {"target_min": goal["target_minutes"], "done_sec": today_total_sec, "pct": goal_pct},
        "weekly": {
            "this_week_sec": this_week_total,
            "last_week_sec": last_week_total,
            "daily": this_week,
        },
        "subjects": subject_stats,
        "insights": insights,
        "upcoming": today_tt,
        "badges": badges,
    })


def _generate_insights(stats, this_wk, last_wk, streak):
    tips = []
    # Study time comparison
    if last_wk > 0:
        diff_pct = round((this_wk - last_wk) / last_wk * 100)
        diff_hrs = round((this_wk - last_wk) / 3600, 1)
        if diff_pct > 0:
            tips.append({"type": "positive", "text": f"Study time up by {abs(diff_hrs)}h vs last week (+{diff_pct}%)"})
        elif diff_pct < -10:
            tips.append({"type": "warning", "text": f"Study time down by {abs(diff_hrs)}h vs last week ({diff_pct}%)"})

    # Subject-level insights
    weakest, weakest_avg = None, 999
    for s in stats:
        marks = s["marks"]
        if len(marks) >= 2:
            recent = marks[-1]["score"] / marks[-1]["max_score"] * 100
            prev = marks[-2]["score"] / marks[-2]["max_score"] * 100
            change = round(recent - prev, 1)
            if change > 0:
                tips.append({"type": "positive", "text": f"{s['name']} improved by +{change}% in latest test"})
            elif change < -5:
                tips.append({"type": "warning", "text": f"{s['name']} declined by {change}% — needs revision"})
        if marks:
            avg = sum(m["score"] / m["max_score"] for m in marks) / len(marks) * 100
            if avg < weakest_avg:
                weakest_avg, weakest = avg, s["name"]
        if s["total_study_sec"] == 0 and marks:
            tips.append({"type": "warning", "text": f"No study time logged for {s['name']} yet"})

    if weakest and weakest_avg < 60:
        tips.append({"type": "tip", "text": f"Focus more on {weakest} — current average is {weakest_avg:.0f}%"})

    if streak >= 3:
        tips.append({"type": "positive", "text": f"Amazing {streak}-day streak! Keep going!"})
    elif streak == 0:
        tips.append({"type": "tip", "text": "Start a study session to build your streak!"})

    return tips[:6]


# ==========================================================
#  API: Weekly Report
# ==========================================================
@app.route("/api/weekly-report")
def api_weekly_report():
    stats = db.get_subject_stats()
    this_week = db.get_weekly_study(0)
    last_week = db.get_weekly_study(1)
    this_total = sum(this_week.values())
    last_total = sum(last_week.values())

    # Strongest / weakest
    strongest = weakest = None
    high_avg = -1
    low_avg = 999
    for s in stats:
        if s["marks"]:
            avg = sum(m["score"] / m["max_score"] for m in s["marks"]) / len(s["marks"]) * 100
            if avg > high_avg:
                high_avg, strongest = avg, s["name"]
            if avg < low_avg:
                low_avg, weakest = avg, s["name"]

    return jsonify({
        "success": True,
        "this_week_sec": this_total,
        "last_week_sec": last_total,
        "change_pct": round((this_total - last_total) / max(last_total, 1) * 100),
        "daily": this_week,
        "strongest": {"name": strongest, "avg": round(high_avg, 1)} if strongest else None,
        "weakest": {"name": weakest, "avg": round(low_avg, 1)} if weakest else None,
        "subjects": stats,
    })


# ==========================================================
#  API: Simplified Prediction
# ==========================================================
@app.route("/api/predict-subject", methods=["POST"])
def api_predict_subject():
    if rf_model is None:
        return jsonify({"success": False, "error": "Prediction unavailable"}), 503
    d = request.get_json() or {}
    try:
        att = float(d.get("attendance", 75))
        study = float(d.get("study_hours", 15))
        tests = d.get("tests", [])

        if not tests:
            return jsonify({"success": False, "error": "At least one test score is required"}), 400

        total_pct = 0
        for t in tests:
            obt = float(t.get("obtained", 0))
            mx = float(t.get("max", 100))
            if mx <= 0:
                return jsonify({"success": False, "error": "Test max marks must be greater than 0"}), 400
            if obt > mx:
                return jsonify({"success": False, "error": "Test marks obtained cannot exceed max marks"}), 400
            total_pct += (obt / mx) * 100

        avg_pct = total_pct / len(tests)

        assign_obt = float(d.get("assignment_score", 50))
        assign_max = float(d.get("assignment_score_max", 100))
        internal_obt = float(d.get("internal_test", 50))
        internal_max = float(d.get("internal_test_max", 100))

        if assign_max <= 0 or internal_max <= 0:
            return jsonify({"success": False, "error": "Assignment/Internal max marks must be greater than 0"}), 400
        
        if assign_obt > assign_max or internal_obt > internal_max:
            return jsonify({"success": False, "error": "Assignment/Internal marks obtained cannot exceed max marks"}), 400

        assign = (assign_obt / assign_max) * 100
        internal = (internal_obt / internal_max) * 100

        prev = avg_pct
        absence = max(0, int(100 - att))

        row = pd.DataFrame([{
            "age": 20, "gender": 0, "attendance": att, "study_hours": study,
            "previous_marks": prev, "assignment_score": assign,
            "internal_test_score": internal, "participation_level": 1,
            "parent_education": 0, "absence_count": absence,
        }])
        num_cols = ["age","attendance","study_hours","previous_marks","assignment_score","internal_test_score","absence_count"]
        row[num_cols] = scaler.transform(row[num_cols])
        all_cols = ["age","gender","attendance","study_hours","previous_marks","assignment_score","internal_test_score","participation_level","parent_education","absence_count"]
        proba = rf_model.predict_proba(row[all_cols])[0]
        classes = list(target_le.classes_)

        high_p = proba[classes.index("High")] if "High" in classes else 0
        med_p = proba[classes.index("Medium")] if "Medium" in classes else 0

        expected_low = int(prev * 0.85)
        expected_high = int(min(100, prev * 1.15))
        if high_p > 0.5:
            expected_low = int(max(prev, 70))
            expected_high = int(min(100, expected_low + 15))
            outlook = "Excellent"
        elif med_p + high_p > 0.6:
            expected_low = int(max(prev * 0.9, 45))
            expected_high = int(min(100, expected_low + 20))
            outlook = "Good"
        else:
            expected_low = int(max(20, prev * 0.7))
            expected_high = int(min(prev, expected_low + 20))
            outlook = "Needs Improvement"

        tips = []
        if att < 60:
            tips.append("Improve attendance to boost marks")
        if study < 10:
            tips.append("Increase study hours to at least 10h/week")
        if absence > 10:
            tips.append("Reduce absences for better results")
        if not tips:
            tips.append("Keep up the great work!")

        return jsonify({
            "success": True,
            "expected_range": [expected_low, expected_high],
            "outlook": outlook,
            "tips": tips,
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


# ==========================================================
#  API: Chatbot Assistant
# ==========================================================
@app.route("/api/chat", methods=["POST"])
def chat():
    try:
        import urllib.request
        import urllib.parse
        import re
        
        data = request.get_json() or {}
        user_msg = data.get("message", "").strip()
        print("CHAT HIT:", user_msg)
        
        if not user_msg:
            return jsonify({"success": False, "error": "Empty message"})

        today = date.today().isoformat()
        sessions = db.get_sessions(dt=today)
        total_sec_today = sum(s["duration_sec"] for s in sessions)
        
        streak = db.get_streak()
        dow = date.today().weekday()
        all_tt = db.get_timetable()
        today_tt = [e for e in all_tt if e["day"] == dow]
        subjects = db.get_subjects()
        subject_names = [s["name"] for s in subjects]

        sys_prompt = f"""You are a friendly, motivational student study buddy named 'StudyBot'. 
You use a casual, relatable tone (like a friend, using 'Bro', 'Bhai', '🔥', '💪').
IMPORTANT: Respond in the exact language the user uses (Hindi, English, or Hinglish).
Be concise. Do not use robotic terms. 
Current User Context:
- Studied today: {round(total_sec_today/60)} mins
- Current streak: {streak} days
- Tracked subjects: {', '.join(subject_names) if subject_names else 'None yet'}
- Tasks for today: {', '.join([t['subject_name'] for t in today_tt]) if today_tt else 'None scheduled'}

If the user asks what to study, suggest an incomplete task or a tracked subject.
Keep responses under 3 sentences."""

        msg_lower = user_msg.lower()
        action = None
        action_data = None
        
        # Keyword detection for actions
        if "timer" in msg_lower:
            match = re.search(r'(\d+)', msg_lower)
            if match:
                dur = int(match.group(1))
                action = "start_timer"
                action_data = {"duration": dur}
                return jsonify({"success": True, "response": f"Done bhai! Starting your timer for {dur} minutes. Let's focus! 🔥", "action": action, "action_data": action_data})
        
        if "youtube" in msg_lower or "search" in msg_lower or "find" in msg_lower or "lecture" in msg_lower or "tutorial" in msg_lower:
            query = user_msg.lower().replace("search", "").replace("find", "").replace("youtube", "").replace("lecture", "").replace("tutorial", "").replace("for", "").replace("on", "").strip()
            if query:
                action = "open_url"
                return jsonify({
                    "success": True, 
                    "response": f"Here you go bro! 🚀", 
                    "action": action, 
                    "url": f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
                })

        if "progress" in msg_lower or "studied" in msg_lower:
            hours = round(total_sec_today / 3600, 1)
            if hours > 0:
                return jsonify({"success": True, "response": f"You've studied {hours} hours today! Awesome progress bro, keep the streak going! 🔥"})
            else:
                return jsonify({"success": True, "response": f"You haven't logged any study time today yet. Time to start grinding bhai! 💪"})

        if "schedule" in msg_lower or "plan" in msg_lower:
            if subject_names:
                plan = "\n".join([f"• {s} – 1h" for s in subject_names[:3]])
                return jsonify({"success": True, "response": f"Here is a quick schedule for today:\n{plan}\nLet's crush it! 🔥"})
            else:
                return jsonify({"success": True, "response": "Add some subjects first bro, then I'll make a killer schedule for you! 🚀"})

        if "add subject" in msg_lower:
            match = re.search(r'add subject\s+([a-zA-Z0-9_ -]+)', msg_lower)
            if match:
                subj_name = match.group(1).strip().title()
                sid = db.add_subject(subj_name, "#3b82f6")
                if sid is None:
                    return jsonify({"success": True, "response": f"Bhai, '{subj_name}' toh already added hai! Check kar le. 😅"})
                else:
                    return jsonify({"success": True, "response": f"'{subj_name}' add ho gaya bro! 🔥 Ab tu isme apni progress track kar sakta hai 💪", "action": "refresh_dashboard"})

        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            if "what" in msg_lower and "study" in msg_lower:
                if today_tt:
                    resp = f"Bro, you've got {today_tt[0]['subject_name']} scheduled today. Let's tackle that first! 🔥"
                elif subject_names:
                    resp = f"How about some {subject_names[0]}? You haven't done much of it yet today 😅"
                else:
                    resp = "You haven't added any subjects yet! Go to the home page and add one so we can start tracking."
            elif "hi" in msg_lower or "hello" in msg_lower:
                resp = f"Hey! Ready to crush some goals today? You're on a {streak}-day streak! 🚀"
            else:
                resp = "I hear ya! Keep pushing, you're doing great! (P.S. Set OPENROUTER_API_KEY to unlock my full AI brain 🧠)"
            return jsonify({"success": True, "response": resp})

        import urllib.error
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "HTTP-Referer": "http://localhost:5000",
                "X-Title": "StudyBuddy",
                "Content-Type": "application/json"
            },
            data=json.dumps({
                "model": "meta-llama/llama-3-8b-instruct",
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_msg}
                ]
            }).encode("utf-8")
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode())
            bot_msg = res_data["choices"][0]["message"]["content"]
            return jsonify({"success": True, "response": bot_msg})

    except Exception as e:
        print("[Chat API Exception]", traceback.format_exc())
        return jsonify({
            "response": "Something went wrong bro 😅",
            "error": True
        })

@app.route("/api/chat-proactive", methods=["GET"])
def api_chat_proactive():
    today = date.today().isoformat()
    sessions = db.get_sessions(dt=today)
    total_sec_today = sum(s["duration_sec"] for s in sessions)
    streak = db.get_streak()
    
    if total_sec_today == 0:
        if streak > 0:
            msg = f"Hey bro! You're on a {streak}-day streak! Ready to study today? 🔥"
        else:
            msg = "Hey! You haven't studied today yet 😅 Let's get started!"
    else:
        hours = round(total_sec_today / 3600, 1)
        if hours > 2:
            msg = f"You've already studied {hours} hours today! Amazing work bhai! 💪"
        else:
            msg = f"Great start today ({hours}h done). Ready for another session? 🚀"
            
    return jsonify({"success": True, "response": msg})


# ==========================================================
#  Error handlers
# ==========================================================
@app.errorhandler(404)
def not_found(e):
    if request.path.startswith("/api/"):
        return jsonify({"response": "API not working bro 😅"}), 404
    return render_template("index.html"), 404

@app.errorhandler(500)
def server_error(e):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "error": "Server error"}), 500
    return render_template("index.html"), 500


if __name__ == "__main__":
    print("=" * 50)
    print("  StudyBuddy — http://127.0.0.1:5000")
    print("=" * 50)
    app.run(debug=True, host="127.0.0.1", port=5000)
