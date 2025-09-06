from flask import Flask, render_template, request, redirect, url_for, session
import os
import openpyxl
import pandas as pd  # Import pandas for data handling

app = Flask(__name__)
app.secret_key = "cs50finalproject"

# Majors data (including courses and career paths)
majors = [
    {
        "name": "Robotics",
        "description": "Robotics involves designing, building, and programming robots for automation.",
        "courses": ["Robotics Fundamentals", "Control Systems", "AI for Robotics"],
        "career_paths": ["Automation Engineer", "Robotics Specialist", "AI Engineer"]
    },
    {
        "name": "Aerospace Engineering",
        "description": "Focuses on designing and manufacturing aircraft and spacecraft.",
        "courses": ["Aerodynamics", "Flight Mechanics", "Propulsion"],
        "career_paths": ["Aircraft Designer", "Space Systems Engineer", "Flight Test Engineer"]
    },
    {
        "name": "Manufacturing and Materials",
        "description": "Deals with material science and advanced manufacturing techniques.",
        "courses": ["Material Science", "Manufacturing Processes", "Quality Control"],
        "career_paths": ["Manufacturing Engineer", "Materials Scientist", "Quality Assurance"]
    },
    {
        "name": "Power Engineering",
        "description": "Focuses on power systems, renewable energy, and electricity generation.",
        "courses": ["Power Systems", "Electrical Machines", "Renewable Energy"],
        "career_paths": ["Power Plant Engineer", "Energy Consultant", "Electrical Systems Designer"]
    },
    {
        "name": "Environmental and Marine Engineering",
        "description": "Engineering for sustainable development and marine systems.",
        "courses": ["Environmental Engineering", "Marine Structures", "Water Resources"],
        "career_paths": ["Environmental Consultant", "Marine Engineer", "Sustainability Analyst"]
    },
    {
        "name": "Industrial and Supply Chain Engineering",
        "description": "Optimizing industrial systems and managing supply chains.",
        "courses": ["Industrial Systems", "Logistics Management", "Operations Research"],
        "career_paths": ["Industrial Engineer", "Supply Chain Manager", "Operations Analyst"]
    },
    {
        "name": "Mechatronics",
        "description": "Combines mechanics, electronics, and computing to create smart systems.",
        "courses": ["Mechatronics Design", "Embedded Systems", "Automation"],
        "career_paths": ["Mechatronics Engineer", "Automation Specialist", "Control Engineer"]
    }
]


# helper to build sidebar_links depending on active page and session state
def get_sidebar_links(active_page):
    """
    Returns a list of dicts: {'id', 'name', 'endpoint'}
    Behavior:
      - Home and About Me always present
      - When on majors page and user is logged-in (session has 'name') => add 'Take the Quiz'
      - When on quiz page => add 'Majors'
      - When on major details => add 'Majors' and 'Take the Quiz'
      - Otherwise just Home + About Me
    """
    links = [
        {"id": "home", "name": "Home", "endpoint": "index"},
        {"id": "about", "name": "About Me", "endpoint": "about_me"}
    ]

    # Add contextual links depending on the page
    if active_page == "majors":
        # Only show Take the Quiz if user previously entered name (session logged-in)
        if "name" in session:
            links.append({"id": "quiz", "name": "What's my major?", "endpoint": "quiz"})
    elif active_page == "quiz":
        links.append({"id": "majors", "name": "Majors", "endpoint": "majors_page"})
    elif active_page == "major_details":
        # on a major details page, show both Majors and Quiz (user can navigate to either)
        links.append({"id": "majors", "name": "Majors", "endpoint": "majors_page"})
        links.append({"id": "quiz", "name": "What's my major?", "endpoint": "quiz"})

    return links


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()

        # ✅ Enforce required name on backend too
        if not name:
            return render_template(
                "index.html",
                error="Name is required!",
                sidebar_links=get_sidebar_links("home"),
                active_page="home"
            )

        willing = request.form.get("willing")

        if willing and willing.strip().lower() == "yes":
            session["name"] = name
            return redirect(url_for("majors_page"))
        else:
            return render_template(
                "not_interested.html",
                name=name,
                message="Maybe your passion lies in other majors.",
                sidebar_links=get_sidebar_links("home"),
                active_page="home"
            )

    return render_template(
        "index.html",
        sidebar_links=get_sidebar_links("home"),
        active_page="home"
    )


@app.route("/about")
def about_me():
    return render_template(
        "about_me.html",
        sidebar_links=get_sidebar_links("about"),
        active_page="about"
    )


@app.route("/majors")
def majors_page():
    # pass name from session (if set) so majors.html can show it
    name = session.get("name", "Explorer")
    return render_template(
        "majors.html",
        majors=majors,
        name=name,
        sidebar_links=get_sidebar_links("majors"),
        active_page="majors"
    )


@app.route("/major/<major_name>")
def major_details(major_name):
    major = next((m for m in majors if m["name"] == major_name), None)
    if major:
        # keep active_page as 'majors' so the Majors link is highlighted while viewing details
        return render_template(
            "major_details.html",
            major=major,
            sidebar_links=get_sidebar_links("major_details"),
            active_page="majors"
        )
    return "Major not found", 404


@app.route("/quiz", methods=["GET", "POST"])
def quiz():
    result = None
    breakdown = None

    if request.method == "POST":
        interests = request.form.getlist("interest")  # list of selected topic values

        if interests:
            selected = [i.lower() for i in interests]

            # mapping majors -> keywords
            major_keywords = {
                "Robotics": ["programming", "automation", "moving parts", "electronics"],
                "Aerospace Engineering": ["flight", "space"],
                "Manufacturing and Materials": ["manufacturing", "materials"],
                "Power Engineering": ["power", "energy"],
                "Environmental and Marine Engineering": ["environment", "marine", "water"],
                "Industrial and Supply Chain Engineering": ["supply chain", "industrial", "logistics"],
                "Mechatronics": ["electronics", "automation", "moving parts"]
            }

            # score majors
            scores = {major: 0 for major in major_keywords}
            for major, keywords in major_keywords.items():
                for interest in selected:
                    if interest in keywords:
                        scores[major] += 1

            total_score = sum(scores.values())

            if total_score == 0:
                result = "Mechatronics (default suggestion)"
                breakdown = []
            else:
                # percentages as numeric values
                raw_breakdown = {m: (s / total_score) * 100 for m, s in scores.items() if s > 0}

                # round to 1 decimal
                raw_breakdown = {m: round(p, 1) for m, p in raw_breakdown.items()}

                # sort descending and convert to list of tuples for stable ordering in template
                breakdown = sorted(raw_breakdown.items(), key=lambda x: x[1], reverse=True)

                # best major is first in sorted list
                result = breakdown[0][0]

        else:
            result = "Please select at least one interest."
            breakdown = []

    return render_template(
        "quiz.html",
        result=result,
        breakdown=breakdown,
        sidebar_links=get_sidebar_links("quiz"),
        active_page="quiz"
    )

@app.route("/feedback", methods=["POST"])
def feedback():
    comment = request.form.get("comment")
    rating = request.form.get("rating")
    major = request.form.get('major')
    if not major:
        major = request.form.get('result', 'Unknown')
    # Excel file path (ensure this path exists)
    file_path = "feedback.xlsx"

    # If file does not exist, create it with headers
    if not os.path.exists(file_path):
        wb = openpyxl.Workbook()
        sheet = wb.active
        sheet.title = "Feedback"
        sheet.append(["Major", "Comment", "Rating"])
        wb.save(file_path)

    # Append feedback to Excel
    wb = openpyxl.load_workbook(file_path)
    sheet = wb.active
    sheet.append([major, comment, rating])
    wb.save(file_path)

    return redirect(url_for("quiz"))


@app.route("/comments")
def view_comments():
    file_path = "feedback.xlsx"
    comments = []
    if os.path.exists(file_path):
        df = pd.read_excel(file_path)
        if not df.empty:
            # Ensure column names are correct and show newest first
            df.columns = [col.strip().capitalize() for col in df.columns]
            comments = df.to_dict(orient="records")[::-1]
    return render_template("comments.html", comments=comments)


if __name__ == "__main__":
    app.run(debug=True)
