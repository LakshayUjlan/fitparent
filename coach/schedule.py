from django.utils import timezone
from datetime import timedelta, date
from workouts.models import WeeklyPlan, PlannedDay


def get_week_start(d: date) -> date:
    # Returns the Monday of the week containing date d
    return d - timedelta(days=d.weekday())


def reconcile_missed_days(user):
    today = timezone.localdate()
    missed = PlannedDay.objects.filter(
        plan__user=user,
        date__lt=today,
        status='pending'
    ).exclude(target_muscle_group='rest')
    missed.update(status='missed')
    return missed.count()


def get_or_create_weekly_plan(user, split: dict) -> WeeklyPlan:
    today = timezone.localdate()
    week_start = get_week_start(today)
    plan, created = WeeklyPlan.objects.get_or_create(
        user=user,
        week_start=week_start
    )

    if created:
        day_names = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        for i, day_name in enumerate(day_names):
            # A plan made mid-week shouldn't count the days already gone as
            # "missed" (that triggered a false "you missed workouts" message).
            if week_start + timedelta(days=i) < today:
                continue
            PlannedDay.objects.create(
                plan=plan,
                date=week_start + timedelta(days=i),
                target_muscle_group=split.get(day_name, 'rest'),
                status='rest' if split.get(day_name, 'rest') == 'rest' else 'pending'
            )

    return plan


def get_today_planned_day(user):
    today = timezone.localdate()
    return PlannedDay.objects.filter(
        plan__user=user,
        date=today
    ).first()


def get_missed_count(user, days=14) -> int:
    cutoff = timezone.localdate() - timedelta(days=days)
    return PlannedDay.objects.filter(
        plan__user=user,
        status='missed',
        date__gte=cutoff
    ).count()


def get_schedule_summary(user) -> dict:
    today = timezone.localdate()
    week_start = get_week_start(today)

    plan = WeeklyPlan.objects.filter(
        user=user,
        week_start=week_start
    ).first()

    if not plan:
        return {'has_plan': False}

    days = list(plan.days.all())
    today_day = next((d for d in days if d.date == today), None)
    missed = [d for d in days if d.status == 'missed']
    done = [d for d in days if d.status == 'done']

    return {
        'has_plan': True,
        'week_start': str(week_start),
        'today': {
            'muscle_group': today_day.target_muscle_group if today_day else None,
            'status': today_day.status if today_day else None,
        },
        'days': [
            {
                'date': str(d.date),
                'muscle_group': d.target_muscle_group,
                'status': d.status
            }
            for d in days
        ],
        'missed_count': len(missed),
        'done_count': len(done),
    }