# StudyBuddy — Student Study Operating System

Your personal study productivity app with timer, tracking, and smart insights.
---
## Features
---

- Pomodoro Study Timer — 25/50 min focus + 5 min break, auto-switch
- **Fullscreen Focus Mode** — Distraction-free, minimal UI
- **Subject Tracking** — Add subjects, log test scores
- **Weekly Timetable** — Plan your study week
- **Progress Charts** — Marks trends, study hours, before/after comparison
- **Streak System** — Daily streak counter + badges
- **Daily Goals** — Set target hours, track completion ring
- **Smart Insights** — "Maths improved +12%", "Focus on Science"
- **Badges & Achievements** — Gamification milestones
- **Smart Prediction** — Expected marks range (no jargon)
- **Dark + Light Theme** — Toggle anytime

## Quick Start

```bash
pip install -r requirements.txt
python generate_dataset.py
python train_model.py
python app.py
```

Open **http://127.0.0.1:5000**

## Project Structure

```
StudyBuddy/
  app.py              # Flask backend (16 API endpoints)
  database.py         # SQLite persistence layer
  generate_dataset.py # ML training data (preserved)
  train_model.py      # ML pipeline (preserved)
  data/
    studybuddy.db     # Your personal data (auto-created)
    students.csv      # ML training data
  model/              # Trained ML models
  templates/
    base.html         # Shared layout
    index.html        # Personal dashboard
    study.html        # Pomodoro timer
    timetable.html    # Weekly planner
    progress.html     # Progress & insights
    predict.html      # Performance prediction
  static/
    css/style.css     # Design system (dark + light)
    js/main.js        # Shared utilities
    js/study.js       # Timer + fullscreen
    js/timetable.js   # Planner CRUD
    js/progress.js    # Charts
```

## User Flow

Plan → Study → Track → Analyse → Improve
