class InsightException(Exception):
    """Base exception for insights app"""
    pass


class InsightGenerationError(InsightException):
    """Error during insight generation"""
    pass


class InvalidInsightTargetError(InsightException):
    """Invalid target for insight generation"""
    pass


class InsightStorageError(InsightException):
    """Error storing insights"""
    pass


class AlertDeliveryError(InsightException):
    """Error delivering insight alerts"""
    pass