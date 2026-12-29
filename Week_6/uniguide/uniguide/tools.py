from rag.retrieval import retrieve


def calculate_gpa(courses):
    if not courses:
        raise ValueError("Provide at least one course.")
    points = credits = 0.0
    for course in courses:
        grade, hours = float(course["grade_points"]), float(course["credits"])
        if not 0 <= grade <= 4 or not 0 < hours <= 30:
            raise ValueError("Grade points must be 0-4 and credits above 0 (max 30).")
        points += grade * hours
        credits += hours
    return {"gpa": round(points / credits, 2), "total_credits": credits}


def search_university_docs(query, index):
    if not index:
        return {"error": "No document has been uploaded yet."}
    return {"results": retrieve(query, index)}


def _tool(name, description, properties):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": list(properties)}}}


TOOLS = [
    _tool("search_university_docs",
          "Search the university documents for policies, courses, credits, prerequisites, "
          "registration rules, contacts.",
          {"query": {"type": "string", "description": "A standalone search query."}}),
    _tool("calculate_gpa", "Calculate GPA on a 4.0 scale from grade points and credit hours.",
          {"courses": {"type": "array", "items": {
              "type": "object",
              "properties": {"grade_points": {"type": "number"}, "credits": {"type": "number"}},
              "required": ["grade_points", "credits"]}}}),
]
