from django.urls import path
from .views import CoachMessageView, WorkoutPlanView, SmartCoachView

urlpatterns = [
    path('message/', CoachMessageView.as_view()),
    path('workout-plan/', WorkoutPlanView.as_view()),
    path('smart/', SmartCoachView.as_view()),
]