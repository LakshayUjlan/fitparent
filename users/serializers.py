from rest_framework import serializers
from .models import User

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'password',
            'first_name', 'last_name', 'role',
            'age', 'weight_kg', 'height_cm',
            'has_knee_injury', 'has_back_injury', 'has_shoulder_injury',
            'has_arthritis', 'has_diabetes', 'has_hypertension',
            'activity_level',
            # --- NEW: questionnaire fields ---
            'biological_sex', 'primary_goal', 'fitness_level',
            'workout_location', 'target_weight_kg',
        ]
    
    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email',
            'first_name', 'last_name', 'role',
            'age', 'weight_kg', 'height_cm',
            'has_knee_injury', 'has_back_injury', 'has_shoulder_injury',
            'has_arthritis', 'has_diabetes', 'has_hypertension',
            'activity_level',
            # --- NEW: questionnaire fields ---
            'biological_sex', 'primary_goal', 'fitness_level',
            'workout_location', 'target_weight_kg',
        ]