# SkillBridge AI v3 – Intelligent Career Guidance System

## Run in 3 commands
```bash
pip install -r requirements.txt
uvicorn main:app --reload
# Open → http://localhost:8000
```

## Folder Structure
```
skillbridge_v3/
├── main.py
├── requirements.txt
└── static/
    ├── index.html
    ├── style.css
    └── script.js
```

## All Upgrades in v3

| Feature | Detail |
|---|---|
| 7 Job Roles | Data Analyst, Software Developer, ML Engineer, Web Developer, Backend Developer, Data Scientist, DevOps Engineer |
| Roles loaded dynamically | Frontend calls `/roles` — add new roles to ROLES dict, no frontend changes needed |
| Weighted scoring | Core=20pts, Secondary=10pts, Soft=5pts. Score capped at 100 |
| Synonym normalization | 40+ synonyms mapped (e.g. "mysql"→sql, "dsa"→data structures) |
| Smart alternatives | Only shows roles ≥50% match. Shows "No strong alternatives" message if none qualify |
| Explore This Role | Modal with full breakdown — only available for qualifying alternatives |
| Clickable course links | All resources open in new tab with real URLs |
| Roadmap from gaps | Steps generated from YOUR missing skills, not generic list |
| Separate skill categories | Core / Additional / Soft — each styled differently |
| AI Insight paragraph | Rule-based, references actual found/missing skills |
| 3-step wizard UI | Step indicator updates as you progress |
| Consistent skill counts | Summary bar numbers always match rendered chip lists |

## Adding a New Role
In `main.py`, add to the `ROLES` dict:
```python
"Your New Role": {
    "icon": "🎯",
    "description": "One line description.",
    "core":      ["skill1", "skill2"],
    "secondary": ["skill3", "skill4"],
    "soft":      ["communication", "teamwork"],
}
```
Also add a roadmap entry to `ROADMAPS` and courses to `COURSES` as needed.
The frontend picks it up automatically.

## Sample Weighted Score Calculation
Role: Software Developer
- Core skills (java, python, data structures, algorithms) = 4 × 20 = 80 max
- Secondary (git, javascript, apis, testing) = 4 × 10 = 40 max
- Soft (problem solving, teamwork, communication) = 3 × 5 = 15 max
- Total max = 135

If resume has: python, git, teamwork
- Earned = 20 + 10 + 5 = 35
- Score  = 35/135 × 100 = 26% → "Low Fit"
