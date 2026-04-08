import os

template_dir = r"c:\Users\dell\Desktop\daa_project1\templates"

old_nav = """        <li><a href="/">Home</a></li>
        <li><a href="/planner">Diet Planner</a></li>
        <li><a href="/database">Food DB</a></li>
        <li><a href="/bmi">BMI Calculator</a></li>
        <li><a href="/my_plans">My Plans</a></li>
        <li><a href="/tracker">Tracker</a></li>
        <li><a href="/custom">Custom Calories</a></li>"""

new_nav = """        <li><a href="/">Home</a></li>
        <li><a href="/bmi">BMI Calculator</a></li>
        <li><a href="/planner">Diet Planner</a></li>
        <li><a href="/custom">Custom Calories</a></li>
        <li><a href="/database">Food DB</a></li>
        <li><a href="/my_plans">My Plans</a></li>
        <li><a href="/tracker">Tracker</a></li>"""

for filename in os.listdir(template_dir):
    if filename.endswith(".html"):
        filepath = os.path.join(template_dir, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        
        updated_content = content.replace(old_nav, new_nav)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(updated_content)

print("Updated all navbars!")
