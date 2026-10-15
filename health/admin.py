from django.contrib import admin
from .models import PainLog, RecoveryLog

admin.site.register(PainLog)
admin.site.register(RecoveryLog)