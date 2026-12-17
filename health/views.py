from rest_framework.response import Response
from rest_framework import generics, permissions
from .models import PainLog, RecoveryLog
from .serializers import PainLogSerializer, RecoveryLogSerializer
from django.db.models import Avg
from datetime import timedelta
from django.utils import timezone

class PainLogCreateView(generics.CreateAPIView):
    serializer_class = PainLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PainLogHistoryView(generics.ListAPIView):
    serializer_class = PainLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return PainLog.objects.filter(user=self.request.user).order_by('-date')


class RecoveryLogCreateView(generics.CreateAPIView):
    serializer_class = RecoveryLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class RecoveryLogHistoryView(generics.ListAPIView):
    serializer_class = RecoveryLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return RecoveryLog.objects.filter(user=self.request.user).order_by('-date')
class ProgressSummaryView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        today = timezone.localdate()
        two_weeks_ago = today - timedelta(days=14)

        # Pain averages
        pain_logs = PainLog.objects.filter(user=user).order_by('-date')[:7]
        avg_pain = pain_logs.aggregate(
            knee=Avg('knee_pain'),
            back=Avg('back_pain'),
            shoulder=Avg('shoulder_pain')
        )

        # Weekly streak
        from workouts.models import WorkoutSession
        sessions = WorkoutSession.objects.filter(
            user=user, completed=True
        ).order_by('-date')

        total_sessions = sessions.count()

        # Calculate streak
        # Consecutive days with a completed session, ending today or yesterday.
        # (Old version counted sessions, so two workouts in a day broke it.)
        days_done = set(sessions.values_list('date', flat=True))
        streak = 0
        check_date = today if today in days_done else today - timedelta(days=1)
        while check_date in days_done:
            streak += 1
            check_date -= timedelta(days=1)

        week_start = today - timedelta(days=today.weekday())
        week_days_done = sorted(
            (d - week_start).days for d in days_done if week_start <= d <= today
        )

        # Recovery averages
        recovery_logs = RecoveryLog.objects.filter(
            user=user, date__gte=two_weeks_ago
        )
        avg_recovery = recovery_logs.aggregate(
            sleep=Avg('sleep_hours'),
            water=Avg('water_glasses'),
            energy=Avg('energy_score')
        )

        # Pain trend (last 7 days)
        pain_trend = list(pain_logs.values('date', 'knee_pain', 'back_pain', 'shoulder_pain'))
        pain_trend = [
            {
                'date': str(p['date']),
                'knee': p['knee_pain'],
                'back': p['back_pain'],
                'shoulder': p['shoulder_pain'],
            }
            for p in pain_trend
        ]

        return Response({
            'streak': streak,
            'total_sessions': total_sessions,
            'week_days_done': week_days_done,  # 0=Mon .. 6=Sun
            'avg_pain': {
                'knee': round(avg_pain['knee'] or 0, 1),
                'back': round(avg_pain['back'] or 0, 1),
                'shoulder': round(avg_pain['shoulder'] or 0, 1),
            },
            'avg_recovery': {
                'sleep': round(avg_recovery['sleep'] or 0, 1),
                'water': round(avg_recovery['water'] or 0, 1),
                'energy': round(avg_recovery['energy'] or 0, 1),
            },
            'pain_trend': pain_trend,
        })