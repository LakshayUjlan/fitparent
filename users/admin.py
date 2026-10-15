from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Health Profile', {
            'fields': (
                'role', 'age', 'weight_kg', 'height_cm',
                'has_knee_injury', 'has_back_injury', 'has_shoulder_injury',
                'has_arthritis', 'has_diabetes', 'has_hypertension',
                'activity_level', 'monitoring',
            )
        }),
    )