from django.urls import path
from .views import (
    ProgramListView, StartSessionView,
    CompleteSessionView, LogExerciseView, SessionHistoryView
)
from .yolo_view import ScanEquipmentView

urlpatterns = [
    path('programs/', ProgramListView.as_view()),
    path('session/start/', StartSessionView.as_view()),
    path('session/<int:session_id>/complete/', CompleteSessionView.as_view()),
    path('session/log-exercise/', LogExerciseView.as_view()),
    path('session/history/', SessionHistoryView.as_view()),
    path('scan-equipment/', ScanEquipmentView.as_view()),
]