"""
Constants for insights app
"""

# Insight types
INSIGHT_TYPES = {
    'info': 'Information',
    'success': 'Success', 
    'warning': 'Warning',
    'danger': 'Critical',
}

# Priority levels
PRIORITY_LEVELS = {
    'low': 'Low',
    'medium': 'Medium', 
    'high': 'High',
    'critical': 'Critical',
}

# Student insight categories
STUDENT_CATEGORIES = [
    ('engagement', 'Engagement'),
    ('performance', 'Performance'),
    ('progress', 'Progress'),
    ('behavior', 'Learning Behavior'),
    ('risk', 'Risk Assessment'),
    ('achievement', 'Achievement'),
]

# Course insight categories  
COURSE_CATEGORIES = [
    ('engagement', 'Student Engagement'),
    ('completion', 'Completion Rates'),
    ('content', 'Content Quality'),
    ('difficulty', 'Difficulty Level'),
    ('retention', 'Student Retention'),
    ('popularity', 'Course Popularity'),
    ('structure', 'Course Structure'),
]

# Instructor insight categories
INSTRUCTOR_CATEGORIES = [
    ('teaching', 'Teaching Effectiveness'),
    ('engagement', 'Student Engagement'),
    ('content', 'Content Quality'),
    ('growth', 'Student Growth'),
    ('satisfaction', 'Student Satisfaction'),
    ('communication', 'Communication'),
    ('course_management', 'Course Management'),
]

# Platform insight categories
PLATFORM_CATEGORIES = [
    ('growth', 'Platform Growth'),
    ('engagement', 'User Engagement'),
    ('retention', 'User Retention'),
    ('content', 'Content Ecosystem'),
    ('technical', 'Technical Performance'),
    ('community', 'Community Health'),
    ('learning_outcomes', 'Learning Outcomes'),
]

# Alert types
ALERT_TYPES = [
    ('student_risk', 'Student at Risk'),
    ('course_issue', 'Course Issue Detected'),
    ('platform_issue', 'Platform Issue'),
    ('performance', 'Performance Alert'),
    ('engagement_drop', 'Engagement Drop'),
    ('content_quality', 'Content Quality Issue'),
    ('technical', 'Technical Issue'),
]

# Default values
DEFAULT_RETENTION_DAYS = 90
DEFAULT_STUDENT_RISK_DAYS = 7
DEFAULT_LOW_RATING_THRESHOLD = 2
DEFAULT_HIGH_DROPOUT_THRESHOLD = 40.0

# Insight generation intervals (in days)
INSIGHT_GENERATION_INTERVALS = {
    'student': 7,      # Weekly for students
    'course': 7,       # Weekly for courses  
    'instructor': 30,  # Monthly for instructors
    'platform': 30,    # Monthly for platform
}

# Risk score thresholds
RISK_THRESHOLDS = {
    'low': 30,
    'medium': 50, 
    'high': 70,
    'critical': 90,
}

# Engagement levels
ENGAGEMENT_LEVELS = {
    'inactive': 0,
    'low': 30,
    'medium': 60,
    'high': 80,
    'very_high': 90,
}