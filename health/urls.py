from django.urls import path
from .views import (
    PainLogCreateView, PainLogHistoryView,
    RecoveryLogCreateView, RecoveryLogHistoryView , ProgressSummaryView
)

urlpatterns = [
    path('pain/log/', PainLogCreateView.as_view()),
    path('pain/history/', PainLogHistoryView.as_view()),
    path('recovery/log/', RecoveryLogCreateView.as_view()),
    path('recovery/history/', RecoveryLogHistoryView.as_view()),
    path('progress-summary/', ProgressSummaryView.as_view()),
]