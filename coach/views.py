from django.core.cache import cache
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from core.ai import generate_text, generate_json, AIUnavailable
from health.models import PainLog, RecoveryLog
from workouts.models import WorkoutSession
from .intent import classify_intent
from .schedule import (
    reconcile_missed_days,
    get_or_create_weekly_plan,
    get_today_planned_day,
    get_missed_count,
    get_schedule_summary
)
from .workout_generator import generate_structured_workout

class CoachMessageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        today = timezone.localdate()

        cache_key = f"coach_message_{user.id}_{today}"

        cached_message = cache.get(cache_key)

        if cached_message:
            return Response({"message": cached_message})

        pain_logs = list(PainLog.objects.filter(user=user).order_by('-date')[:3])
        recovery = RecoveryLog.objects.filter(user=user).order_by('-date').first()
        total_sessions = WorkoutSession.objects.filter(user=user, completed=True).count()

        conditions = []
        if user.has_knee_injury: conditions.append("knee injury")
        if user.has_back_injury: conditions.append("back injury")
        if user.has_arthritis: conditions.append("arthritis")
        if user.has_diabetes: conditions.append("diabetes")
        if user.has_hypertension: conditions.append("hypertension")

        pain_summary = "\n".join([
            f"- Knee: {log.knee_pain}/10 | Back: {log.back_pain}/10 | Shoulder: {log.shoulder_pain}/10"
            for log in pain_logs
        ]) or "No pain logs yet."

        recovery_summary = (
            f"Sleep: {recovery.sleep_hours}h, Water: {recovery.water_glasses} glasses, Energy: {recovery.energy_score}/10"
        ) if recovery else "No recovery data yet."

        prompt = f"""
You are a caring fitness coach for older adults in India.
Give a short warm motivational message (max 3 sentences) to this user.

Name: {user.get_full_name() or user.username}
Age: {user.age or 'unknown'}
Conditions: {', '.join(conditions) or 'none'}
Workouts done: {total_sessions}
Recent pain: {pain_summary}
Recovery: {recovery_summary}
User message: {request.data.get('message', 'Motivate me for today')}

Rules:
- Simple warm language like a family friend
- If pain >= 5 suggest rest
- End with one specific tip for today
- Max 3 sentences
"""

        try:
            message = generate_text(prompt)
            cache.set(cache_key, message, 60 * 60 * 6)
            source = 'ai'
        except AIUnavailable:
            message = "You're doing great! Every workout makes you stronger. Today, focus on breathing steadily through each exercise. 💪"
            source = 'fallback'
        return Response({'message': message, 'source': source})
class WorkoutPlanView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        conditions = []
        if user.has_knee_injury: conditions.append("knee injury")
        if user.has_back_injury: conditions.append("back injury")
        if user.has_shoulder_injury: conditions.append("shoulder injury")
        if user.has_arthritis: conditions.append("arthritis")
        if user.has_diabetes: conditions.append("diabetes")
        if user.has_hypertension: conditions.append("hypertension")

        pain_logs = list(PainLog.objects.filter(user=user).order_by('-date')[:3])
        pain_summary = "\n".join([
            f"- Knee: {log.knee_pain}/10 | Back: {log.back_pain}/10 | Shoulder: {log.shoulder_pain}/10"
            for log in pain_logs
        ]) or "No pain logs yet."

        prompt = f"""
You are a fitness coach for older adults in India.
Generate a safe workout plan for today for this person.

Profile:
- Age: {user.age or 60}
- Weight: {user.weight_kg or 70} kg
- Conditions: {', '.join(conditions) or 'none'}
- Activity level: {user.activity_level}
- Recent pain levels: {pain_summary}

Return ONLY a JSON array of exercises, no extra text, no markdown, no backticks.
Format exactly like this:
[
  {{
    "name": "Chair Squat",
    "sets": 3,
    "reps": 10,
    "rest_seconds": 90,
    "instruction": "Sit and stand from chair slowly",
    "modification": "Hold chair arms for support"
  }}
]

Rules:
- 4 to 6 exercises only
- If knee pain >= 5, avoid squats and lunges
- If back pain >= 5, avoid deadlifts and forward bends
- If shoulder pain >= 5, avoid overhead exercises
- Always include one balance exercise
- Always include one mobility exercise
- Keep reps between 8-15, sets between 2-3
"""

        try:
            exercises = generate_json(prompt)
            if not isinstance(exercises, list) or not exercises:
                raise AIUnavailable('unexpected shape')
        except AIUnavailable:
            exercises = [
                {"name": "Chair Squat", "sets": 3, "reps": 10, "rest_seconds": 90, "instruction": "Sit and stand from chair slowly", "modification": "Hold chair arms for support"},
                {"name": "Wall Push-up", "sets": 3, "reps": 10, "rest_seconds": 60, "instruction": "Stand facing wall, push slowly", "modification": "Move feet closer to wall"},
                {"name": "Seated Leg Raise", "sets": 2, "reps": 12, "rest_seconds": 60, "instruction": "Sit and raise each leg slowly", "modification": "One leg at a time"},
                {"name": "Single Leg Stand", "sets": 3, "reps": 30, "rest_seconds": 45, "instruction": "Stand on one leg near wall", "modification": "Touch wall lightly for balance"},
                {"name": "Shoulder Rolls", "sets": 2, "reps": 10, "rest_seconds": 30, "instruction": "Roll shoulders forward and back", "modification": "Sit down if needed"},
            ]

        return Response({'exercises': exercises})

class SmartCoachView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        message = request.data.get('message', '')

        # Step 1 — always reconcile missed days first
        reconcile_missed_days(user)

        # Step 2 — classify intent
        intent_data = classify_intent(message)
        intent = intent_data.get('intent', 'single_workout')
        muscle_group = intent_data.get('muscle_group')
        tone = intent_data.get('tone', 'neutral')
        missed_count = get_missed_count(user)

        # Step 3 — route to correct handler
        if intent == 'check_schedule':
            summary = get_schedule_summary(user)
            if not summary['has_plan']:
                return Response({
                    'type': 'no_plan',
                    'message': "You don't have a weekly plan yet. Type 'give me a full week plan' to get started!"
                })
            return Response({
                'type': 'schedule',
                'schedule': summary
            })

        elif intent == 'full_week_plan':
            split = generate_weekly_split(user)
            get_or_create_weekly_plan(user, split)
            # Build today's workout for the muscle group the plan says is today
            today_plan = get_today_planned_day(user)
            today_muscle = muscle_group or (today_plan.target_muscle_group if today_plan else None)
            if today_muscle == 'rest':
                workout = None
            else:
                workout = generate_structured_workout(user, today_muscle, tone, missed_count)
            return Response({
                'type': 'full_week_plan',
                'split': split,
                'today_workout': workout,
                'missed_count': missed_count,
            })

        else:
            # single_workout or general_question — just give a workout
            today_plan = get_today_planned_day(user)
            effective_muscle = muscle_group or (today_plan.target_muscle_group if today_plan else None)
            if effective_muscle == 'rest':
                effective_muscle = None
            workout = generate_structured_workout(user, effective_muscle, tone, missed_count)
            # Today is now marked done only when the session is actually
            # completed (see workouts.views.CompleteSessionView), not merely
            # because a workout was generated.

            return Response({
                'type': 'single_workout',
                'workout': workout,
                'missed_count': missed_count,
                'comeback_message': get_comeback_message(missed_count, tone) if missed_count > 0 else None,
            })


def generate_weekly_split(user) -> dict:
    conditions = []
    if user.has_knee_injury: conditions.append("knee injury")
    if user.has_back_injury: conditions.append("back injury")
    if user.has_arthritis: conditions.append("arthritis")

    prompt = f"""
Generate a safe weekly workout split for an older adult.
Age: {user.age or 60}, Conditions: {', '.join(conditions) or 'none'}, Activity: {user.activity_level}

Return ONLY valid JSON, no markdown:
{{
  "monday": "chest",
  "tuesday": "legs",
  "wednesday": "rest",
  "thursday": "back",
  "friday": "shoulders",
  "saturday": "full_body",
  "sunday": "rest"
}}

Rules:
- At least 2 rest days
- No two heavy days back to back
- If knee injury, avoid legs day or make it "light_legs"
- If back injury, avoid heavy back day
- Use only: chest, legs, back, shoulders, arms, core, full_body, cardio, rest
"""
    allowed = {'chest', 'legs', 'light_legs', 'back', 'shoulders', 'arms', 'core', 'full_body', 'cardio', 'rest'}
    days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    try:
        data = generate_json(prompt)
        split = {d: (data.get(d) if data.get(d) in allowed else 'rest') for d in days}
        return split
    except (AIUnavailable, AttributeError):
        return {
            "monday": "chest",
            "tuesday": "legs",
            "wednesday": "rest",
            "thursday": "back",
            "friday": "shoulders",
            "saturday": "full_body",
            "sunday": "rest"
        }


def get_comeback_message(missed_count: int, tone: str) -> str:
    if missed_count >= 5:
        return "Welcome back! It's been a while — let's start light and rebuild your rhythm. No pressure today."
    elif missed_count >= 3:
        return "Good to see you back! Let's ease back in with a gentler session today."
    elif missed_count >= 1:
        return "You missed a couple of days — that's okay! Let's pick up where we left off."
    return None
