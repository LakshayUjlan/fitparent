from rest_framework import serializers
from .models import PainLog, RecoveryLog


class PainLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = PainLog
        fields = '__all__'
        read_only_fields = ['user', 'date', 'high_pain_flag']


class RecoveryLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecoveryLog
        fields = '__all__'
        read_only_fields = ['user', 'date']