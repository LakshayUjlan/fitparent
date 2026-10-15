from rest_framework import serializers
from .models import WorkoutProgram, Exercise, WorkoutSession, ExerciseLog


class ExerciseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exercise
        fields = '__all__'


class WorkoutProgramSerializer(serializers.ModelSerializer):
    exercises = ExerciseSerializer(many=True, read_only=True)

    class Meta:
        model = WorkoutProgram
        fields = '__all__'


class ExerciseLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExerciseLog
        fields = '__all__'

    def validate_session(self, session):
        request = self.context.get('request')
        if request and session.user_id != request.user.id:
            raise serializers.ValidationError('Invalid session.')
        return session


class WorkoutSessionSerializer(serializers.ModelSerializer):
    exercise_logs = ExerciseLogSerializer(many=True, read_only=True)

    class Meta:
        model = WorkoutSession
        fields = '__all__'
        read_only_fields = ['user', 'date', 'started_at']