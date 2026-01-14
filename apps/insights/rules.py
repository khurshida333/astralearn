"""
Business rules for generating insights based on analytics data - FREE COURSES VERSION
"""
from django.utils import timezone
from datetime import timedelta, datetime
from typing import Dict, List, Any, Optional, Tuple
from decimal import Decimal


class InsightRules:
    """
    Collection of rules to generate insights from analytics data
    """
    
    @staticmethod
    def calculate_engagement_level(engagement_score: int, last_active_days: int) -> str:
        """
        Determine user engagement level
        """
        if last_active_days > 30:
            return "inactive"
        elif engagement_score >= 70:
            return "high"
        elif engagement_score >= 40:
            return "medium"
        else:
            return "low"
    
    @staticmethod
    def identify_at_risk_student(
        login_days_last_week: int,
        progress_last_week: Decimal,
        average_engagement: Decimal,
        days_since_last_activity: int
    ) -> Tuple[bool, str, int]:
        """
        Identify if student is at risk of dropping out
        Returns: (is_at_risk, reason, risk_score)
        """
        risk_score = 0
        reasons = []
        
        # Rule 1: No activity in last 7 days
        if days_since_last_activity >= 7:
            risk_score += 40
            reasons.append("No activity in 7+ days")
        
        # Rule 2: Low engagement score
        if average_engagement < 30:
            risk_score += 30
            reasons.append("Low engagement score")
        
        # Rule 3: Declining progress
        if progress_last_week < 5:  # Less than 5% progress last week
            risk_score += 20
            reasons.append("Slow progress rate")
        
        # Rule 4: Irregular login pattern
        if login_days_last_week == 0:
            risk_score += 10
            reasons.append("No logins last week")
        
        is_at_risk = risk_score >= 50
        reason = "; ".join(reasons) if reasons else "No risk factors detected"
        
        return is_at_risk, reason, min(risk_score, 100)
    
    @staticmethod
    def generate_course_insights(
        completion_rate: Decimal,
        avg_rating: Decimal,
        dropout_rate: Decimal,
        avg_time_to_complete: int,
        enrollment_trend: str  # 'increasing', 'stable', 'decreasing'
    ) -> List[Dict[str, Any]]:
        """
        Generate insights for a course
        """
        insights = []
        
        # Completion rate insights
        if completion_rate < 30:
            insights.append({
                "type": "warning",
                "title": "Low Completion Rate",
                "message": f"Only {completion_rate}% of students complete this course. Consider breaking content into smaller modules.",
                "priority": "high",
                "action": "review_course_structure",
                "data": {"completion_rate": float(completion_rate)}
            })
        elif completion_rate > 70:
            insights.append({
                "type": "success",
                "title": "High Completion Rate",
                "message": f"Excellent! {completion_rate}% of students complete the course.",
                "priority": "low",
                "action": None,
                "data": {"completion_rate": float(completion_rate)}
            })
        
        # Rating insights
        if avg_rating < 3.0:
            insights.append({
                "type": "warning",
                "title": "Low Student Satisfaction",
                "message": f"Average rating is {avg_rating:.1f}/5. Consider gathering student feedback.",
                "priority": "medium",
                "action": "request_feedback",
                "data": {"avg_rating": float(avg_rating)}
            })
        
        # Dropout insights
        if dropout_rate > 40:
            insights.append({
                "type": "danger",
                "title": "High Dropout Rate",
                "message": f"{dropout_rate}% of students drop the course. Review early lessons for difficulty spikes.",
                "priority": "high",
                "action": "analyze_dropout_patterns",
                "data": {"dropout_rate": float(dropout_rate)}
            })
        
        # Time to complete insights
        if avg_time_to_complete > (7 * 24 * 60):  # More than 7 days in minutes
            insights.append({
                "type": "info",
                "title": "Long Completion Time",
                "message": f"Students take an average of {avg_time_to_complete//(24*60)} days to complete. Consider if course is too long.",
                "priority": "medium",
                "action": "review_course_length",
                "data": {"avg_time_days": avg_time_to_complete//(24*60)}
            })
        
        # Enrollment trend insights
        if enrollment_trend == 'decreasing':
            insights.append({
                "type": "warning",
                "title": "Declining Enrollment",
                "message": "Course enrollment is decreasing. May need content refresh or promotion.",
                "priority": "medium",
                "action": "refresh_content",
                "data": {"trend": enrollment_trend}
            })
        elif enrollment_trend == 'increasing':
            insights.append({
                "type": "success",
                "title": "Growing Popularity",
                "message": "Course enrollment is increasing! Consider creating advanced follow-up content.",
                "priority": "low",
                "action": "create_advanced_content",
                "data": {"trend": enrollment_trend}
            })
        
        return insights
    
    @staticmethod
    def generate_lesson_insights(
        drop_off_rate: Decimal,
        avg_watch_time_percentage: Decimal,
        completion_time_variance: Decimal
    ) -> List[Dict[str, Any]]:
        """
        Generate insights for individual lessons
        """
        insights = []
        
        if drop_off_rate > 50:
            insights.append({
                "type": "danger",
                "title": "High Drop-off Rate",
                "message": f"{drop_off_rate}% of students drop off at this lesson. Content may be too difficult or unclear.",
                "priority": "high",
                "action": "review_lesson_content",
                "metric": "drop_off_rate",
                "value": float(drop_off_rate)
            })
        
        if avg_watch_time_percentage < 60:
            insights.append({
                "type": "warning",
                "title": "Low Video Engagement",
                "message": f"Students watch only {avg_watch_time_percentage}% of video on average. Consider making videos more engaging or shorter.",
                "priority": "medium",
                "action": "optimize_video_content",
                "metric": "avg_watch_time",
                "value": float(avg_watch_time_percentage)
            })
        
        if completion_time_variance > 200:  # High variance in completion times
            insights.append({
                "type": "info",
                "title": "Inconsistent Learning Pace",
                "message": "Students complete this lesson at very different speeds. Content may have varying difficulty levels.",
                "priority": "low",
                "action": "standardize_difficulty",
                "metric": "completion_variance",
                "value": float(completion_time_variance)
            })
        
        return insights
    
    @staticmethod
    def generate_instructor_insights(
        student_satisfaction: Decimal,
        completion_rate: Decimal,
        student_growth: Decimal,
        response_time_hours: Decimal
    ) -> List[Dict[str, Any]]:
        """
        Generate insights for instructors - FREE VERSION (no revenue)
        """
        insights = []
        
        if student_satisfaction < 3.5:
            insights.append({
                "type": "warning",
                "title": "Improve Student Satisfaction",
                "message": f"Student satisfaction rating is {student_satisfaction:.1f}/5. Consider increasing engagement.",
                "priority": "medium",
                "action": "improve_engagement",
                "metric": "satisfaction",
                "value": float(student_satisfaction)
            })
        
        if completion_rate < 50:
            insights.append({
                "type": "warning",
                "title": "Course Completion Needs Improvement",
                "message": f"Only {completion_rate}% of students complete your courses. Review course structure and support.",
                "priority": "high",
                "action": "analyze_completion_barriers",
                "metric": "completion_rate",
                "value": float(completion_rate)
            })
        
        if student_growth < 10:  # Less than 10% month-over-month growth
            insights.append({
                "type": "info",
                "title": "Student Growth Opportunity",
                "message": "Consider promoting your courses to attract more students.",
                "priority": "low",
                "action": "promote_courses",
                "metric": "growth_rate",
                "value": float(student_growth)
            })
        
        if response_time_hours > 48:
            insights.append({
                "type": "warning",
                "title": "Slow Response Time",
                "message": f"Average response time is {response_time_hours:.1f} hours. Try to respond within 24 hours.",
                "priority": "medium",
                "action": "improve_response_time",
                "metric": "response_time",
                "value": float(response_time_hours)
            })
        
        # Positive insights for good performance
        if student_satisfaction >= 4.5:
            insights.append({
                "type": "success",
                "title": "Excellent Student Satisfaction",
                "message": f"Great job! Students rate your courses {student_satisfaction:.1f}/5.",
                "priority": "low",
                "action": "maintain_quality",
                "metric": "satisfaction",
                "value": float(student_satisfaction)
            })
        
        if completion_rate >= 70:
            insights.append({
                "type": "success",
                "title": "High Course Completion",
                "message": f"Excellent! {completion_rate}% of students complete your courses.",
                "priority": "low",
                "action": "share_best_practices",
                "metric": "completion_rate",
                "value": float(completion_rate)
            })
        
        return insights
    
    @staticmethod
    def generate_platform_insights(
        active_users_trend: str,
        course_creation_rate: Decimal,
        engagement_growth: Decimal,
        support_tickets: int
    ) -> List[Dict[str, Any]]:
        """
        Generate platform-level insights for administrators - FREE VERSION
        """
        insights = []
        
        if active_users_trend == 'decreasing':
            insights.append({
                "type": "danger",
                "title": "Declining Active Users",
                "message": "Active users are decreasing. Investigate retention issues.",
                "priority": "high",
                "action": "analyze_retention",
                "audience": "admin"
            })
        elif active_users_trend == 'increasing':
            insights.append({
                "type": "success",
                "title": "Growing User Base",
                "message": "Active users are increasing! Platform is gaining popularity.",
                "priority": "low",
                "action": "scale_infrastructure",
                "audience": "admin"
            })
        
        if course_creation_rate < 5:  # Less than 5% month-over-month
            insights.append({
                "type": "warning",
                "title": "Low Course Creation Rate",
                "message": "New course creation is slowing down. Consider encouraging instructors.",
                "priority": "medium",
                "action": "encourage_instructors",
                "audience": "admin"
            })
        elif course_creation_rate > 20:
            insights.append({
                "type": "success",
                "title": "High Course Creation",
                "message": "Excellent course creation rate! Content library is expanding rapidly.",
                "priority": "low",
                "action": "curate_content",
                "audience": "admin"
            })
        
        if engagement_growth < 0:  # Negative engagement growth
            insights.append({
                "type": "warning",
                "title": "Decreasing Engagement",
                "message": "User engagement is decreasing. Review content quality and user experience.",
                "priority": "high",
                "action": "improve_engagement_features",
                "audience": "admin"
            })
        
        if support_tickets > 100:  # High volume of support tickets
            insights.append({
                "type": "warning",
                "title": "High Support Volume",
                "message": f"{support_tickets} support tickets this month. Consider improving documentation and UX.",
                "priority": "medium",
                "action": "improve_documentation",
                "audience": "admin"
            })
        
        # Content quality insights
        if engagement_growth > 20:  # High engagement growth
            insights.append({
                "type": "success",
                "title": "High Engagement Growth",
                "message": f"User engagement is growing by {engagement_growth}%. Platform content is resonating well.",
                "priority": "low",
                "action": "analyze_success_factors",
                "audience": "admin"
            })
        
        return insights
    
    @staticmethod
    def generate_learning_path_insights(
        prerequisite_completion: Decimal,
        sequential_progress: Decimal,
        skill_gap_identification: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Generate insights about learning paths and skill progression
        """
        insights = []
        
        if prerequisite_completion < 60:
            insights.append({
                "type": "warning",
                "title": "Prerequisite Knowledge Gaps",
                "message": f"Only {prerequisite_completion}% of students complete prerequisites. Students may struggle with advanced content.",
                "priority": "medium",
                "action": "review_prerequisites",
                "metric": "prerequisite_completion",
                "value": float(prerequisite_completion)
            })
        
        if sequential_progress < 50:
            insights.append({
                "type": "info",
                "title": "Non-linear Learning Patterns",
                "message": "Students often skip around in courses. Consider more modular content structure.",
                "priority": "low",
                "action": "modularize_content",
                "metric": "sequential_progress",
                "value": float(sequential_progress)
            })
        
        if skill_gap_identification:
            insights.append({
                "type": "info",
                "title": "Common Skill Gaps Identified",
                "message": f"Students commonly struggle with: {', '.join(skill_gap_identification[:3])}",
                "priority": "medium",
                "action": "create_remedial_content",
                "data": {"skill_gaps": skill_gap_identification}
            })
        
        return insights