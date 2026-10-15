from django.db import models
from users.models import User


class WorkoutProgram(models.Model):
    PROGRAM_CHOICES = [
        ('beginner', 'Beginner Parent Strength'),
        ('knee_friendly', 'Knee-Friendly Strength'),
        ('back_friendly', 'Back-Friendly Strength'),
        ('arthritis', 'Arthritis-Friendly Program'),
        ('weight_loss', 'Weight Loss + Strength'),
        ('balance', 'Balance & Fall Prevention'),
        ('chair', 'Chair Workouts'),
        ('mobility', 'Mobility & Flexibility'),
    ]

    name = models.CharField(max_length=100)
    slug = models.CharField(max_length=50, choices=PROGRAM_CHOICES, unique=True)
    description = models.TextField()
    duration_weeks = models.PositiveIntegerField(default=4)
    sessions_per_week = models.PositiveIntegerField(default=3)

    def __str__(self):
        return self.name


class Exercise(models.Model):
    CATEGORY_CHOICES = [
        ('strength', 'Strength'),
        ('mobility', 'Mobility'),
        ('balance', 'Balance'),
        ('cardio', 'Cardio'),
        ('stretching', 'Stretching'),
    ]

    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('expert', 'Expert'),
    ]

    EQUIPMENT_CHOICES = [
        ('bodyweight', 'Bodyweight'),
        ('dumbbell', 'Dumbbell'),
        ('barbell', 'Barbell'),
        ('kettlebell', 'Kettlebell'),
        ('resistance_band', 'Resistance Band'),
        ('chair', 'Chair'),
        ('wall', 'Wall'),
        ('floor', 'Floor'),
        ('other', 'Other'),
    ]

    program = models.ForeignKey(
        WorkoutProgram,
        on_delete=models.CASCADE,
        related_name='exercises',
        null=True,
        blank=True
    )

    name = models.CharField(max_length=200)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='strength')
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='beginner')
    equipment = models.CharField(max_length=50, choices=EQUIPMENT_CHOICES, default='bodyweight')
    muscle_group = models.CharField(max_length=100, blank=True)
    secondary_muscles = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    instructions = models.TextField(blank=True)
    image_url = models.URLField(blank=True, max_length=500)

    # Safety flags
    is_knee_safe = models.BooleanField(default=True)
    is_back_safe = models.BooleanField(default=True)
    is_shoulder_safe = models.BooleanField(default=True)
    is_arthritis_safe = models.BooleanField(default=True)
    is_hypertension_safe = models.BooleanField(default=True)

    # Default reps/sets
    default_sets = models.PositiveIntegerField(default=3)
    default_reps = models.PositiveIntegerField(default=10)
    default_rest_seconds = models.PositiveIntegerField(default=60)

    # Source tracking
    source_id = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.muscle_group})"


class CachedWorkout(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='cached_workouts'
    )
    date = models.DateField(auto_now_add=True)
    muscle_group = models.CharField(max_length=50, blank=True)
    workout_data = models.JSONField()

    class Meta:
        unique_together = ('user', 'date', 'muscle_group')

    def __str__(self):
        return f"{self.user.username} — {self.date} — {self.muscle_group}"


class WorkoutSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sessions')
    program = models.ForeignKey(WorkoutProgram, on_delete=models.SET_NULL, null=True)
    date = models.DateField(auto_now_add=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.get_full_name()} — {self.date}"


class ExerciseLog(models.Model):
    session = models.ForeignKey(
        WorkoutSession,
        on_delete=models.CASCADE,
        related_name='exercise_logs'
    )
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE)
    set_number = models.PositiveIntegerField()
    reps_done = models.PositiveIntegerField()
    weight_kg = models.FloatField(default=0)

    def __str__(self):
        return f"{self.exercise.name} — Set {self.set_number}"


class WeeklyPlan(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='weekly_plans')
    week_start = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name()} — week of {self.week_start}"


class PlannedDay(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('done', 'Done'),
        ('missed', 'Missed'),
        ('rest', 'Rest Day'),
    ]

    plan = models.ForeignKey(
        WeeklyPlan,
        on_delete=models.CASCADE,
        related_name='days'
    )
    date = models.DateField()
    target_muscle_group = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['date']

    def __str__(self):
        return f"{self.date} — {self.target_muscle_group} ({self.status})"


class YogaPose(models.Model):
    FOCUS_CHOICES: list[tuple[str, str]] = [
        ('flexibility', 'Flexibility'),
        ('balance', 'Balance'),
        ('strength', 'Strength'),
        ('relaxation', 'Relaxation'),
        ('core', 'Core'),
        ('back_care', 'Back Care'),
        ('full_body', 'Full Body'),
    ]

    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('expert', 'Expert'),
    ]

    sanskrit_name = models.CharField(max_length=200, blank=True)
    english_name = models.CharField(max_length=200)
    procedure = models.TextField(blank=True)          # steps joined with newlines
    targets = models.CharField(max_length=300, blank=True)   # comma-joined body areas
    benefits = models.TextField(blank=True)
    contraindications = models.TextField(blank=True)
    image_url = models.URLField(blank=True, max_length=500)

    focus_area = models.CharField(max_length=20, choices=FOCUS_CHOICES, default='full_body')
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='beginner')
    default_hold_seconds = models.PositiveIntegerField(default=30)

    # Safety flags — same pattern as Exercise
    is_knee_safe = models.BooleanField(default=True)
    is_back_safe = models.BooleanField(default=True)
    is_shoulder_safe = models.BooleanField(default=True)
    is_arthritis_safe = models.BooleanField(default=True)
    is_hypertension_safe = models.BooleanField(default=True)

    source_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.english_name} ({self.focus_area})"


class CachedYogaFlow(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='cached_yoga_flows'
    )
    date = models.DateField(auto_now_add=True)
    focus_area = models.CharField(max_length=50, blank=True)  # cache key, mirrors CachedWorkout.muscle_group
    flow_data = models.JSONField()

    class Meta:
        unique_together = ('user', 'date', 'focus_area')

    def __str__(self):
        return f"{self.user.username} — {self.date} — {self.focus_area}"