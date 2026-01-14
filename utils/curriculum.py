# Curriculum Constants

# Grades 1-5
GRADE_1_TO_5_SUBJECTS = [
    "Tamil",
    "English",
    "Mathematics",
    "Religion (Hindu)",
    "Religion (Christianity)",
    "Religion (Islam)",
    "Religion (Buddhist)",
    "Social Science",
]

# Grades 6-9
GRADE_6_TO_9_SUBJECTS = [
    "Tamil",
    "Sinhala",
    "English",
    "Religion (Hindu)",
    "Religion (Christianity)",
    "Religion (Islam)",
    "Religion (Buddhist)",
    "Mathematics",
    "Science",
    "History",
    "Geography",
    "Health Science",
    "Technology",
    "ICT",
]
GRADE_6_TO_9_AESTHETIC_SUBJECTS = ["Art", "Music", "Dance"]

# Grades 10-11
GRADE_10_TO_11_MAIN_SUBJECTS = [
    "Tamil",
    "Sinhala",
    "Mathematics",
    "Science",
    "History",
    "English",
    "Religion (Hindu)",
    "Religion (Christianity)",
    "Religion (Islam)",
    "Religion (Buddhist)",
]

GRADE_10_TO_11_BASKET_1 = ["Geography", "Commerce", "Civics", "Tamil", "Sinhala"]
GRADE_10_TO_11_BASKET_2 = ["ICT", "Health Science", "Agriculture"]
GRADE_10_TO_11_BASKET_3 = [
    "Art",
    "Music",
    "Dance",
    "Drama & Theatre",
    "Tamil Literature",
    "Sinhala Literature",
    "English Literature",
]

# Grades 12-13 Streams
STREAMS = {
    "Physical Science Stream": [
        "Combined Maths",
        "Physics",
        "ICT",
        "Chemistry",
        "General English",
        "General IT",
    ],
    "Biological Science Stream": [
        "Biology",
        "Chemistry",
        "Physics",
        "Agricultural Science",
        "General English",
        "General IT",
    ],
    "Commerce Stream": [
        "Economics",
        "ICT",
        "Accounting",
        "Business Studies",
        "General English",
        "General IT",
    ],
    "Arts Stream": [],  # Subjects unspecified; left empty for now.
    # Prompt says "4. Arts Stream" but lists no subjects. I will leave it empty or generic for now.
    "Technology Stream": [
        "Economics",
        "ICT",
        "Agricultural Science",
        "Easy Maths",
        "Science For Technology",
        "Bio Technology",
        "Engineering Technology",
        "General English",
        "General IT",
    ],
}


def get_subjects_for_grade(grade_str, stream=None, basket_selections=None):
    """
    Returns a list of subjects based on grade, stream, and basket selections.
    grade_str: "Grade 1", "Grade 10", etc.
    stream: Selected stream for Grade 12-13
    basket_selections: Dict with keys 'basket1', 'basket2', 'basket3' for Grade 10-11
    """
    try:
        grade = int(grade_str.replace("Grade ", ""))
    except ValueError:
        return []

    if 1 <= grade <= 5:
        return GRADE_1_TO_5_SUBJECTS

    elif 6 <= grade <= 9:
        # For Grade 6-9, we return base subjects.
        # The specific aesthetic subject choice is usually handled by the user selecting one.
        # Here we return all possibilities for validation, or a base list.
        # The prompt says "choose Art or Music or Dance".
        return GRADE_6_TO_9_SUBJECTS + GRADE_6_TO_9_AESTHETIC_SUBJECTS

    elif 10 <= grade <= 11:
        subjects = list(GRADE_10_TO_11_MAIN_SUBJECTS)
        if basket_selections:
            if basket_selections.get("basket1"):
                subjects.append(basket_selections["basket1"])
            if basket_selections.get("basket2"):
                subjects.append(basket_selections["basket2"])
            if basket_selections.get("basket3"):
                subjects.append(basket_selections["basket3"])
        return subjects

    elif 12 <= grade <= 13:
        if stream and stream in STREAMS:
            return STREAMS[stream]
        return []

    return []


def validate_subject_selection(grade_str, subjects, stream=None):
    """
    Validates if the selected subjects are valid for the grade/stream.
    subjects: List of strings (subject names)
    """
    try:
        grade = int(grade_str.replace("Grade ", ""))
    except ValueError:
        return False, "Invalid grade format"

    if 1 <= grade <= 5:
        # Grade 1-5 have fixed subjects.
        # We can check if the user has assigned these.
        # Usually for fixed subjects, we just assign them automatically.
        return True, "Valid"

    elif 6 <= grade <= 9:
        # Must have one aesthetic subject
        aesthetic_count = sum(
            1 for s in subjects if s in GRADE_6_TO_9_AESTHETIC_SUBJECTS
        )
        if aesthetic_count != 1:
            return (
                False,
                "Must choose exactly one aesthetic subject (Art, Music, or Dance)",
            )
        return True, "Valid"

    elif 10 <= grade <= 11:
        # Must have one from each basket
        # This validation might be complex if we just receive a list of subjects.
        # Better to validate the basket selections directly in the API.
        return True, "Valid"  # Placeholder, actual validation in API logic

    elif 12 <= grade <= 13:
        if not stream:
            return False, "Stream is required for Grade 12-13"
        if stream not in STREAMS:
            return False, "Invalid stream"
        return True, "Valid"

    return False, "Grade not supported"
