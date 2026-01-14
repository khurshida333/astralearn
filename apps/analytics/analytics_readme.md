# Analytics App Documentation

## Overview

The analytics app provides comprehensive data analysis and insights for the AstraLearn platform. It aggregates activity data and generates actionable insights for students, instructors, and administrators.

## Features

### 1. **Course Analytics**
- Daily enrollment tracking
- Student engagement metrics
- Completion rates
- Revenue tracking
- Review and rating analytics
- Lesson performance analysis

### 2. **Student Analytics**
- Learning progress tracking
- Performance metrics (quiz scores, assignments)
- Engagement scores
- Daily streaks and habits
- At-risk detection
- Learning path visualization

### 3. **Instructor Analytics**
- Monthly dashboard metrics
- Student insights
- Course performance comparison
- Teaching quality indicators
- Revenue tracking

### 4. **Platform Analytics**
- User growth metrics
- Platform-wide engagement
- Category popularity
- Cohort retention analysis
- Month-over-month growth

## Models

### CourseAnalytics
Stores daily aggregated metrics for each course:
- Enrollments (total, new, active, completed, dropped)
- Engagement (views, time spent, completion rates)
- Content interaction (lessons, quizzes, assignments, videos)
- Performance (average scores)
- Reviews and ratings
- Revenue

### LessonAnalytics
Tracks individual lesson performance:
- Views and completions
- Video engagement metrics
- Average watch time
- Drop-off analysis

### UserLearningAnalytics
Weekly snapshots of student progress:
- Active and completed courses
- Learning activity counts
- Time investment
- Performance scores
- Engagement score (0-100)
- Risk indicators

### InstructorAnalytics
Monthly instructor dashboard data:
- Course and student counts
- Engagement and reviews
- Revenue and quality metrics

### PlatformAnalytics
Daily platform-wide metrics for admin dashboard

## API Endpoints

### Course Analytics (Instructors)

```
GET /api/analytics/courses/summary/?course_id={uuid}&days=30
```
Get performance summary for a specific course

**Response:**
```json
{
  "period_days": 30,
  "total_enrollments": 150,
  "new_enrollments": 25,
  "total_views": 500,
  "avg_completion_rate": 65.5,
  "avg_rating": 4.5,
  "enrollment_trend_percentage": 15.5
}
```

---

```
GET /api/analytics/courses/enrollment_trend/?course_id={uuid}&days=90
```
Get daily enrollment trend for charting

---

```
GET /api/analytics/courses/engagement/?course_id={uuid}&days=30
```
Get engagement breakdown

---

```
GET /api/analytics/courses/top_lessons/?course_id={uuid}
```
Get top performing lessons

---

```
GET /api/analytics/courses/struggling_lessons/?course_id={uuid}
```
Identify lessons where students struggle

---

```
GET /api/analytics/courses/at_risk_students/?course_id={uuid}
```
Get list of students at risk of dropping out

**Response:**
```json
[
  {
    "user_id": "uuid",
    "user_name": "John Doe",
    "user_email": "john@example.com",
    "enrolled_date": "2025-01-01",
    "progress": 15.5,
    "risk_score": 85,
    "risk_factors": [
      "No activity in 14 days",
      "Behind expected pace",
      "Low engagement score"
    ]
  }
]
```

### Student Analytics

```
GET /api/analytics/students/progress/
```
Get learning progress overview for authenticated student

---

```
GET /api/analytics/students/performance/?days=30
```
Get performance metrics

---

```
GET /api/analytics/students/learning_path/
```
Get learning journey with milestones

### Instructor Analytics

```
GET /api/analytics/instructors/dashboard/?month=2025-01
```
Get complete instructor dashboard

---

```
GET /api/analytics/instructors/student_insights/?days=30
```
Get insights about instructor's students

### Platform Analytics (Admin)

```
GET /api/analytics/platform/overview/?days=30
```
Get platform-wide overview

---

```
GET /api/analytics/platform/growth/?months=6
```
Get month-over-month growth trends

---

```
GET /api/analytics/platform/popular_categories/
```
Get most popular categories

## Celery Tasks

### Daily Tasks

#### `compute_daily_course_analytics`
Runs at 1 AM daily. Computes analytics for all published courses.

```python
from apps.analytics.tasks import compute_daily_course_analytics

# Manual trigger
compute_daily_course_analytics.delay()

# For specific date
compute_daily_course_analytics.delay(date='2025-01-14')
```

#### `compute_daily_lesson_analytics`
Runs at 2 AM daily. Computes analytics for all lessons.

#### `compute_daily_platform_analytics`
Runs at 3 AM daily. Computes platform-wide metrics.

### Weekly Tasks

#### `compute_weekly_user_analytics`
Runs every Monday at 4 AM. Computes learning analytics for all students.

### Monthly Tasks

#### `compute_monthly_instructor_analytics`
Runs on 1st of each month at 5 AM. Computes instructor dashboard metrics.

## Usage Examples

### 1. Get Course Performance (Instructor)

```python
from apps.analytics.selectors import get_course_performance_summary
from apps.courses.models import Course

course = Course.objects.get(id='course-uuid')
summary = get_course_performance_summary(course, days=30)

print(f"Total Enrollments: {summary['total_enrollments']}")
print(f"Completion Rate: {summary['avg_completion_rate']}%")
print(f"Rating: {summary['avg_rating']}/5.0")
```

### 2. Identify At-Risk Students

```python
from apps.analytics.selectors import identify_at_risk_students

at_risk = identify_at_risk_students(course, risk_threshold=70)

for student in at_risk:
    print(f"{student['user_name']}: Risk Score {student['risk_score']}")
    print(f"  Factors: {', '.join(student['risk_factors'])}")
```

### 3. Get Student Progress

```python
from apps.analytics.selectors import get_student_progress_overview
from apps.accounts.models import User

user = User.objects.get(email='student@example.com')
progress = get_student_progress_overview(user)

for course in progress:
    print(f"{course['course_title']}: {course['completion_percentage']}% complete")
```

### 4. Analyze Video Engagement

```python
from apps.analytics.selectors import get_video_watch_stats
from apps.courses.models import Lesson

lesson = Lesson.objects.get(id='lesson-uuid')
stats = get_video_watch_stats(lesson, days=30)

print(f"Completion Rate: {stats['completion_rate']}%")
print(f"Average Watch: {stats['avg_watch_position_minutes']} minutes")
```

### 5. Get Platform Growth

```python
from apps.analytics.selectors import get_growth_metrics

growth = get_growth_metrics(months=6)

for month_data in growth:
    print(f"{month_data['month']}: {month_data['users']} users")
    if 'user_growth_pct' in month_data:
        print(f"  Growth: {month_data['user_growth_pct']}%")
```

## Engagement Score Calculation

The engagement score (0-100) is calculated based on:

- **Time spent (40 points)**: 15+ minutes = max points
- **Lessons completed (30 points)**: 3+ lessons = max points
- **Quizzes taken (15 points)**: 2+ quizzes = max points
- **Assignments submitted (15 points)**: 1+ assignment = max points

## Risk Score Calculation

Students are flagged as at-risk based on:

- **No recent activity (40 points)**: No activity in 14 days
- **Low progress (30 points)**: Behind expected pace
- **Low engagement (30 points)**: Engagement score < 30

Risk threshold typically set at 70 (customize as needed).

## Database Indexes

All analytics models include optimized indexes for:
- Time-series queries (by date)
- User/course lookups
- Aggregation queries

## Best Practices

1. **Run tasks during off-peak hours** (scheduled for 1-5 AM)
2. **Monitor task execution** in Celery logs
3. **Archive old analytics data** after 1 year
4. **Cache frequently accessed metrics** in Redis
5. **Use selectors** for complex queries instead of raw SQL

## Configuration

### Celery Beat Schedule

Add to `config/settings/base.py`:

```python
from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    'compute-daily-course-analytics': {
        'task': 'analytics.compute_daily_course_analytics',
        'schedule': crontab(hour=1, minute=0),
    },
    'compute-daily-lesson-analytics': {
        'task': 'analytics.compute_daily_lesson_analytics',
        'schedule': crontab(hour=2, minute=0),
    },
    'compute-daily-platform-analytics': {
        'task': 'analytics.compute_daily_platform_analytics',
        'schedule': crontab(hour=3, minute=0),
    },
    'compute-weekly-user-analytics': {
        'task': 'analytics.compute_weekly_user_analytics',
        'schedule': crontab(day_of_week=1, hour=4, minute=0),
    },
    'compute-monthly-instructor-analytics': {
        'task': 'analytics.compute_monthly_instructor_analytics',
        'schedule': crontab(day_of_month=1, hour=5, minute=0),
    },
}
```

### Register App

Add to `INSTALLED_APPS` in settings:

```python
INSTALLED_APPS = [
    # ...
    'apps.analytics',
    # ...
]
```

### Register URLs

In `config/urls.py`:

```python
urlpatterns = [
    # ...
    path('api/analytics/', include('apps.analytics.urls')),
    # ...
]
```

## Performance Tips

1. **Use select_related/prefetch_related** in selectors
2. **Implement caching** for dashboard data (5-15 min TTL)
3. **Paginate large result sets**
4. **Use database aggregation** instead of Python loops
5. **Archive historical data** to separate tables

## Next Steps

After implementing the analytics app, you should:

1. Create the `insights` app for AI-powered recommendations
2. Set up monitoring and alerting for failed tasks
3. Implement data visualization components in frontend
4. Add export functionality (CSV, PDF reports)
5. Configure automated email reports for instructors

## Troubleshooting

### Tasks not running
- Check Celery worker is running: `celery -A celery_app worker -l info`
- Check Celery beat is running: `celery -A celery_app beat -l info`
- Verify timezone settings match

### Slow queries
- Check database indexes are created
- Use `EXPLAIN ANALYZE` for slow queries
- Consider materialized views for heavy aggregations

### Missing data
- Verify activity tracking is working
- Check task execution logs
- Run manual computation for specific dates