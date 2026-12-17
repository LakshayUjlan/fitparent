from core.ai import generate_json, AIUnavailable

VALID_INTENTS = {'single_workout', 'full_week_plan', 'check_schedule', 'general_question'}
VALID_MUSCLES = {'chest', 'legs', 'back', 'shoulders', 'arms', 'core', 'full_body', 'cardio'}
VALID_TONES = {'motivated', 'tired', 'returning_after_gap', 'neutral'}

MUSCLE_KEYWORDS = {
    'chest': ['chest', 'push', 'bench', 'pec'],
    'legs': ['legs', 'leg', 'squat', 'lower body', 'quads', 'hamstring', 'glutes'],
    'back': ['back', 'pull', 'row', 'lat'],
    'shoulders': ['shoulders', 'shoulder', 'delt', 'overhead'],
    'arms': ['arms', 'bicep', 'tricep', 'curl'],
    'core': ['core', 'abs', 'abdominal', 'plank'],
    'full_body': ['full body', 'full', 'everything', 'general'],
    'cardio': ['cardio', 'walk', 'run', 'steps'],
}

TONE_KEYWORDS = {
    'tired': ['tired', 'exhausted', 'low energy', 'fatigue', 'sleepy', 'rest', 'easy', 'light', 'gentle', 'injured', 'hurt', 'pain', 'sore'],
    'motivated': ['motivated', 'energized', 'pumped', 'lets go', "let's go", 'ready', 'heavy', 'hard', 'intense', 'strong', 'push'],
    'returning_after_gap': ['been a while', 'missed', 'back', 'returning', 'gap', 'haven\'t worked'],
}

SCHEDULE_KEYWORDS = ['schedule', 'plan', 'what today', 'what should', 'my plan', 'this week']
WEEK_KEYWORDS = ['full week', 'week plan', 'weekly', 'whole week', 'weekly plan']


def classify_intent_locally(message: str) -> dict:
    msg = message.lower()

    # Week-plan check MUST come first: "give me a full week plan" contains
    # "plan", which used to match SCHEDULE_KEYWORDS and never create a plan.
    if any(kw in msg for kw in WEEK_KEYWORDS):
        return {'intent': 'full_week_plan', 'muscle_group': None, 'tone': 'neutral'}

    if any(kw in msg for kw in SCHEDULE_KEYWORDS):
        return {'intent': 'check_schedule', 'muscle_group': None, 'tone': 'neutral'}

    # Detect muscle group
    muscle_group = None
    for muscle, keywords in MUSCLE_KEYWORDS.items():
        if any(kw in msg for kw in keywords):
            muscle_group = muscle
            break

    # Detect tone
    tone = 'neutral'
    for t, keywords in TONE_KEYWORDS.items():
        if any(kw in msg for kw in keywords):
            tone = t
            break

    return {
        'intent': 'single_workout',
        'muscle_group': muscle_group,
        'tone': tone,
    }


def classify_intent(message: str) -> dict:
    # Try local classification first — zero API calls
    result = classify_intent_locally(message)

    # Only call Gemini if local classification is ambiguous
    # (no muscle group detected and not a schedule/week request)
    if result['intent'] == 'single_workout' and result['muscle_group'] is None and result['tone'] == 'neutral':
        try:
            prompt = f"""
Classify this fitness message. Return ONLY JSON:
{{"intent": "single_workout" | "full_week_plan" | "check_schedule" | "general_question",
  "muscle_group": "chest" | "legs" | "back" | "shoulders" | "arms" | "core" | "full_body" | "cardio" | null,
  "tone": "motivated" | "tired" | "returning_after_gap" | "neutral"}}

Message: "{message}"
"""
            data = generate_json(prompt)
            return {
                'intent': data.get('intent') if data.get('intent') in VALID_INTENTS else 'single_workout',
                'muscle_group': data.get('muscle_group') if data.get('muscle_group') in VALID_MUSCLES else None,
                'tone': data.get('tone') if data.get('tone') in VALID_TONES else 'neutral',
            }
        except (AIUnavailable, AttributeError):
            pass

    return result