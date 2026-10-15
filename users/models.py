from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = [
        ('parent', 'Parent'),
        ('family', 'Family Member'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='parent')
    age = models.PositiveIntegerField(null=True, blank=True)
    weight_kg = models.FloatField(null=True, blank=True)
    height_cm = models.FloatField(null=True, blank=True)

    # --- NEW: Q4 biological sex (needed for BMR/TDEE/target HR formulas) ---
    SEX_CHOICES = [('male', 'Male'), ('female', 'Female')]
    biological_sex = models.CharField(max_length=6, choices=SEX_CHOICES, null=True, blank=True)

    # --- NEW: Q1 primary goal ---
    GOAL_CHOICES = [
        ('lose_weight', 'Lose Weight'),
        ('build_muscle', 'Build Muscle'),
        ('get_fitter', 'Get Fitter'),
        ('improve_mobility', 'Improve Mobility'),
    ]
    primary_goal = models.CharField(max_length=20, choices=GOAL_CHOICES, default='get_fitter')

    # --- NEW: Q2 fitness level (distinct from activity_level below — this drives
    # exercise difficulty selection, activity_level below is for TDEE/calorie calc) ---
    FITNESS_LEVEL_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]
    fitness_level = models.CharField(max_length=15, choices=FITNESS_LEVEL_CHOICES, default='beginner')

    # --- NEW: Q3 workout location ---
    LOCATION_CHOICES = [
        ('home', 'At Home (No Equipment)'),
        ('gym', 'At the Gym (Full Equipment)'),
    ]
    workout_location = models.CharField(max_length=5, choices=LOCATION_CHOICES, default='home')

    # --- NEW: Q5 weight target (weight_kg above = current weight already) ---
    target_weight_kg = models.FloatField(null=True, blank=True)
    
    # Medical conditions (checkboxes) — these ARE your Q6 joint limitations already,
    # no new fields needed: has_knee_injury, has_back_injury, has_shoulder_injury
    has_knee_injury = models.BooleanField(default=False)
    has_back_injury = models.BooleanField(default=False)
    has_shoulder_injury = models.BooleanField(default=False)
    has_arthritis = models.BooleanField(default=False)
    has_diabetes = models.BooleanField(default=False)
    has_hypertension = models.BooleanField(default=False)
    
    # Activity level
    ACTIVITY_CHOICES = [
        ('sedentary', 'Not active at all'),
        ('light', 'Light — some walking'),
        ('moderate', 'Moderate — exercise sometimes'),
    ]
    activity_level = models.CharField(max_length=20, choices=ACTIVITY_CHOICES, default='sedentary')
    
    # Family linking — family members can monitor a parent
    monitoring = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='family_monitors'
    )

    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"