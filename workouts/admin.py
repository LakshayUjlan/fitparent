from django.contrib import admin
from .models import WorkoutProgram, Exercise, WorkoutSession, ExerciseLog

admin.site.register(WorkoutProgram)
admin.site.register(Exercise)
admin.site.register(WorkoutSession)
admin.site.register(ExerciseLog)