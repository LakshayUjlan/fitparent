from django.db import models
from users.models import User

class PainLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pain_logs')
    date = models.DateField(auto_now_add=True)
    knee_pain = models.PositiveIntegerField(default=0)   # 0–10
    back_pain = models.PositiveIntegerField(default=0)
    shoulder_pain = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)
    
    # Auto flag — set to True if any pain >= 5
    high_pain_flag = models.BooleanField(default=False)
    
    def save(self, *args, **kwargs):
        # Automatically flag high pain on save
        self.high_pain_flag = any([
            self.knee_pain >= 5,
            self.back_pain >= 5,
            self.shoulder_pain >= 5,
        ])
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.user.get_full_name()} pain log — {self.date}"


class RecoveryLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recovery_logs')
    date = models.DateField(auto_now_add=True)
    sleep_hours = models.FloatField(default=7)
    water_glasses = models.PositiveIntegerField(default=8)
    steps = models.PositiveIntegerField(default=0)
    energy_score = models.PositiveIntegerField(default=5)  # 1–10
    
    def __str__(self):
        return f"{self.user.get_full_name()} recovery — {self.date}"