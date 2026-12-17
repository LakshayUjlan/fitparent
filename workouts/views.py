from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from .models import WorkoutProgram, WorkoutSession, ExerciseLog
from .serializers import WorkoutProgramSerializer, WorkoutSessionSerializer, ExerciseLogSerializer


class ProgramListView(generics.ListAPIView):
    serializer_class = WorkoutProgramSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = WorkoutProgram.objects.all()


class StartSessionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        program_id = request.data.get('program_id')
        session = WorkoutSession.objects.create(
            user=request.user,
            program_id=program_id
        )
        return Response(WorkoutSessionSerializer(session).data)


class CompleteSessionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, session_id):
        try:
            session = WorkoutSession.objects.get(id=session_id, user=request.user)
            session.completed = True
            session.completed_at = timezone.now()
            session.save()
            from .models import PlannedDay
            PlannedDay.objects.filter(
                plan__user=request.user, date=timezone.localdate(), status__in=['pending', 'missed']
            ).update(status='done', completed_at=timezone.now())
            return Response(WorkoutSessionSerializer(session).data)
        except WorkoutSession.DoesNotExist:
            return Response({'error': 'Session not found'}, status=404)


class LogExerciseView(generics.CreateAPIView):
    """Accepts a single set (object) or many sets (list) in one request."""
    serializer_class = ExerciseLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer(self, *args, **kwargs):
        if isinstance(kwargs.get('data'), list):
            kwargs['many'] = True
        return super().get_serializer(*args, **kwargs)


class SessionHistoryView(generics.ListAPIView):
    serializer_class = WorkoutSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WorkoutSession.objects.filter(
            user=self.request.user
        ).order_by('-date')