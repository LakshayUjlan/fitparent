import json
import os
from google import genai
from django.utils import timezone
from datetime import timedelta
from health.models import PainLog
from workouts.models import Exercise, CachedWorkout, WorkoutSession


def get_progression_level(user):
    """Determine difficulty tier from recent completed session streak."""
    recent_sessions = WorkoutSession.objects.filter(
        user=user
    ).order_by('-date')[:14]  # look at last 14 sessions

    completed_count = sum(1 for s in recent_sessions if s.completed)

    if completed_count >= 10:
        return 'expert'
    elif completed_count >= 4:
        return 'intermediate'
    return 'beginner'


def get_recently_used_exercise_ids(user, lookback_days=5):
    """Collect exercise IDs used in the last N days to avoid repeats."""
    cutoff = timezone.now().date() - timedelta(days=lookback_days)
    recent_workouts = CachedWorkout.objects.filter(user=user, date__gte=cutoff)

    used_ids = set()
    for w in recent_workouts:
        for ex in w.workout_data.get('exercises', []):
            if ex.get('id') is not None:
                used_ids.add(ex['id'])
    return used_ids


def get_safe_exercises(user, muscle_group=None, tone='neutral', progression_level='beginner', exclude_ids=None):
    filters = {}

    if user.has_knee_injury:
        filters['is_knee_safe'] = True
    if user.has_back_injury:
        filters['is_back_safe'] = True
    if user.has_shoulder_injury:
        filters['is_shoulder_safe'] = True
    if user.has_arthritis:
        filters['is_arthritis_safe'] = True
    if user.has_hypertension:
        filters['is_hypertension_safe'] = True

    # Difficulty now driven by progression, capped down if user is tired
    difficulty_map = {
        'beginner': ['beginner'],
        'intermediate': ['beginner', 'intermediate'],
        'expert': ['intermediate', 'expert'],
    }
    if tone == 'tired':
        filters['difficulty'] = 'beginner'
    else:
        filters['difficulty__in'] = difficulty_map.get(progression_level, ['beginner'])

    qs = Exercise.objects.filter(**filters)

    if muscle_group and muscle_group.lower() not in ['full_body', 'general']:
        muscle_qs = qs.filter(muscle_group=muscle_group.lower())
        if muscle_qs.count() >= 4:
            qs = muscle_qs

    qs = qs.filter(equipment__in=['bodyweight', 'dumbbell', 'resistance_band', 'other'])

    # Avoid recently used exercises, but don't let the pool go empty
    if exclude_ids:
        fresh_qs = qs.exclude(id__in=exclude_ids)
        if fresh_qs.count() >= 4:
            qs = fresh_qs

    return list(qs.values(
        'id', 'name', 'muscle_group', 'equipment',
        'instructions', 'default_sets', 'default_reps',
        'default_rest_seconds', 'image_url'
    )[:30])


def generate_structured_workout(user, muscle_group=None, tone='neutral', missed_count=0):
    today = timezone.now().date()

    progression_level = get_progression_level(user)
    cache_key = f"{muscle_group or 'full_body'}_{tone}_{missed_count}_{progression_level}"

    # Check cache first — skip Gemini if already generated today
    cached = CachedWorkout.objects.filter(
        user=user,
        date=today,
        muscle_group=cache_key
    ).first()

    if cached:
        print(f'✓ Using cached workout for {user.username} — {cache_key}')
        return cached.workout_data

    exclude_ids = get_recently_used_exercise_ids(user)
    exercises_pool = get_safe_exercises(user, muscle_group, tone, progression_level, exclude_ids)

    if not exercises_pool:
        return get_fallback_workout()

    conditions = []
    if user.has_knee_injury: conditions.append("knee injury")
    if user.has_back_injury: conditions.append("back injury")
    if user.has_shoulder_injury: conditions.append("shoulder injury")
    if user.has_arthritis: conditions.append("arthritis")
    if user.has_hypertension: conditions.append("hypertension")

    pain_logs = list(PainLog.objects.filter(user=user).order_by('-date')[:3])
    pain_summary = "\n".join([
        f"- Knee: {log.knee_pain}/10, Back: {log.back_pain}/10, Shoulder: {log.shoulder_pain}/10"
        for log in pain_logs
    ]) or "No pain logs yet."

    intensity_note = ""
    if missed_count >= 3:
        intensity_note = "Use LIGHT intensity — user missed many workouts, rebuild confidence with easy exercises."
    elif missed_count >= 1:
        intensity_note = "Use MODERATE intensity — user missed some workouts."
    elif tone == 'tired':
        intensity_note = "Use LIGHT intensity — user is tired, injured, or requested easy workout. Pick the gentlest exercises available. Lower reps (6-8), fewer sets (2)."
    elif tone == 'motivated':
        intensity_note = "Use HIGH intensity — user wants a heavy/hard workout. Pick more challenging exercises. Higher reps (12-15), more sets (3-4)."
    elif progression_level == 'expert':
        intensity_note = "Use STRONG intensity — user has a consistent completion streak and is ready for tougher sessions. Higher reps (12-15), more sets (3-4), pick the hardest safe exercises available."
    elif progression_level == 'intermediate':
        intensity_note = "Use MODERATE-HIGH intensity — user has built some consistency. Reps (10-12), sets (3)."

    image_lookup = {ex['id']: ex.get('image_url', '') for ex in exercises_pool}

    prompt = f"""
You are a fitness coach for older adults in India.
Select the best 4-5 exercises from the list below for today's session.

User profile:
- Age: {user.age or 60}
- Conditions: {', '.join(conditions) or 'none'}
- Activity level: {user.activity_level}
- Progression level: {progression_level}
- Recent pain: {pain_summary}
- Intensity: {intensity_note or 'Normal'}
- Focus: {muscle_group or 'full body'}

Available exercises (pick ONLY from this list):
{json.dumps(exercises_pool, indent=2)}

Return ONLY valid JSON, no markdown:
{{
  "muscle_group": "{muscle_group or 'full_body'}",
  "session_title": "Short motivating title",
  "intensity": "light" | "moderate" | "strong",
  "coach_note": "One warm sentence about today",
  "exercises": [
    {{
      "id": <exercise id from list>,
      "name": "<exact name from list>",
      "sets": <number>,
      "reps": <number>,
      "rest_seconds": <number>,
      "instruction": "<from the instructions field>",
      "modification": "One easier alternative"
    }}
  ]
}}

Rules:
- Pick ONLY exercises from the provided list
- Use exact names and IDs from the list
- 4 to 5 exercises only
- Adjust sets/reps based on intensity
- Prefer variety: avoid picking the same muscle group focus every time unless the user asked for it
"""

    try:
        client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        clean = response.text.strip().replace('```json', '').replace('```', '').strip()
        result = json.loads(clean)

        for ex in result.get('exercises', []):
            ex['image_url'] = image_lookup.get(ex.get('id'), '')

        # Save to cache
        CachedWorkout.objects.create(
            user=user,
            date=today,
            muscle_group=cache_key,
            workout_data=result
        )
        print(f'✓ Cached new workout for {user.username} — {cache_key}')

        return result
    except Exception as e:
        print('WORKOUT GEN ERROR:', str(e))
        return get_fallback_workout()


def get_fallback_workout():
    return {
        "muscle_group": "full_body",
        "session_title": "Today's Workout",
        "intensity": "moderate",
        "coach_note": "Let's take it one exercise at a time. You've got this!",
        "exercises": [
            {"name": "Chair Squat", "sets": 3, "reps": 10, "rest_seconds": 90,
             "image_url": "",
             "instruction": "Sit and stand from chair slowly", "modification": "Hold armrests for support"},
            {"name": "Wall Push-up", "sets": 3, "reps": 10, "rest_seconds": 60,
             "image_url": "",
             "instruction": "Stand facing wall, push slowly", "modification": "Move feet closer to wall"},
            {"name": "Seated Leg Raise", "sets": 2, "reps": 12, "rest_seconds": 60,
             "image_url": "",
             "instruction": "Raise each leg while seated", "modification": "One leg at a time"},
            {"name": "Single Leg Stand", "sets": 3, "reps": 30, "rest_seconds": 45,
             "image_url": "",
             "instruction": "Stand on one leg near wall", "modification": "Touch wall lightly for balance"},
        ]
    }