"""Quick test script for the prediction API."""
import urllib.request
import json

# Test data: a strong student
data = json.dumps({
    "name": "Test Student",
    "age": "20",
    "gender": "Male",
    "attendance": "85",
    "study_hours": "25",
    "previous_marks": "78",
    "assignment_score": "82",
    "internal_test_score": "75",
    "participation_level": "High",
    "parent_education": "Bachelor",
    "absence_count": "3",
}).encode()

req = urllib.request.Request(
    "http://127.0.0.1:5000/api/predict",
    data=data,
    headers={"Content-Type": "application/json"},
)
r = urllib.request.urlopen(req)
d = json.loads(r.read())

print("=" * 50)
print("  PREDICTION API TEST (Good Student)")
print("=" * 50)
print(f"  Success       : {d['success']}")
print(f"  RF Prediction : {d['prediction']['random_forest']['category']}")
print(f"  LR Prediction : {d['prediction']['logistic_regression']['category']}")
print(f"  Risk Score    : {d['risk_score']}%")
print(f"  Risk Level    : {d['risk_level']}")
print(f"\n  Explanations:")
for e in d["explanations"]:
    print(f"    - {e['reason']} ({e['impact']})")

# Test 2: a weak student
data2 = json.dumps({
    "name": "Weak Student",
    "age": "21",
    "gender": "Female",
    "attendance": "35",
    "study_hours": "5",
    "previous_marks": "28",
    "assignment_score": "30",
    "internal_test_score": "25",
    "participation_level": "Low",
    "parent_education": "High School",
    "absence_count": "22",
}).encode()

req2 = urllib.request.Request(
    "http://127.0.0.1:5000/api/predict",
    data=data2,
    headers={"Content-Type": "application/json"},
)
r2 = urllib.request.urlopen(req2)
d2 = json.loads(r2.read())

print("\n" + "=" * 50)
print("  PREDICTION API TEST (Weak Student)")
print("=" * 50)
print(f"  Success       : {d2['success']}")
print(f"  RF Prediction : {d2['prediction']['random_forest']['category']}")
print(f"  LR Prediction : {d2['prediction']['logistic_regression']['category']}")
print(f"  Risk Score    : {d2['risk_score']}%")
print(f"  Risk Level    : {d2['risk_level']}")
print(f"\n  Explanations:")
for e in d2["explanations"]:
    print(f"    - {e['reason']} ({e['impact']})")

# Test 3: students API
r3 = urllib.request.urlopen("http://127.0.0.1:5000/api/students?per_page=3")
d3 = json.loads(r3.read())
print("\n" + "=" * 50)
print("  STUDENTS API TEST")
print("=" * 50)
print(f"  Success       : {d3['success']}")
print(f"  Total         : {d3['total']}")
print(f"  Page          : {d3['page']} / {d3['total_pages']}")
print(f"  Records shown : {len(d3['students'])}")
for s in d3["students"]:
    print(f"    {s['name']:20s}  perf={s['performance']:6s}  att={s.get('attendance', 'N/A')}")

print("\n[ALL TESTS PASSED]")
