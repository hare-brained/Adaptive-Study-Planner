from algorithms.engagement_analyzer import analyze_engagement

student_id = 4

print("\nSTUDENT ENGAGEMENT ANALYSIS")
print("=" * 45)

result = analyze_engagement(student_id)

for key, value in result.items():
    print(f"{key.replace('_', ' ').title()}: {value}")