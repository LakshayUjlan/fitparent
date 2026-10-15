import json
import os
from django.core.management.base import BaseCommand
from workouts.models import Exercise


MUSCLE_GROUP_MAP = {
    'chest': 'chest',
    'biceps': 'arms',
    'triceps': 'arms',
    'forearms': 'arms',
    'middle back': 'back',
    'lower back': 'back',
    'lats': 'back',
    'traps': 'back',
    'shoulders': 'shoulders',
    'abductors': 'legs',
    'adductors': 'legs',
    'hamstrings': 'legs',
    'quadriceps': 'legs',
    'glutes': 'legs',
    'calves': 'legs',
    'abdominals': 'core',
    'neck': 'full_body',
}

EQUIPMENT_MAP = {
    'body only': 'bodyweight',
    'dumbbell': 'dumbbell',
    'barbell': 'barbell',
    'kettlebells': 'kettlebell',
    'bands': 'resistance_band',
    'cable': 'other',
    'machine': 'other',
    'e-z curl bar': 'barbell',
    'exercise ball': 'other',
    'foam roll': 'other',
    'medicine ball': 'other',
    'other': 'other',
    'none': 'bodyweight',
}

KNEE_UNSAFE = ['squat', 'lunge', 'jump', 'run', 'leap', 'hop', 'leg press', 'step up']
BACK_UNSAFE = ['deadlift', 'good morning', 'hyperextension', 'sit-up', 'bent over']
SHOULDER_UNSAFE = ['overhead', 'shoulder press', 'upright row', 'behind neck']
ARTHRITIS_UNSAFE = ['jump', 'plyometric', 'high impact', 'explosive']
HYPERTENSION_UNSAFE = ['heavy', 'max', 'power', 'olympic']


def is_safe(name, instructions, unsafe_keywords):
    text = (name + ' ' + instructions).lower()
    return not any(kw in text for kw in unsafe_keywords)


def build_image_url(images):
    if not images:
        return ''
    base = 'https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/'
    return base + images[0].replace(' ', '%20')


class Command(BaseCommand):
    help = 'Seed exercises from free-exercise-db JSON'

    def handle(self, *args, **kwargs):
        json_path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'exercises_raw.json')

        with open(json_path, 'r', encoding='utf-8') as f:
            raw = json.load(f)

        self.stdout.write(f'Loading {len(raw)} exercises...')

        created = 0
        updated = 0
        skipped = 0

        for item in raw:
            try:
                name = item.get('name', '').strip()
                if not name:
                    skipped += 1
                    continue

                primary = item.get('primaryMuscles', [])
                secondary = item.get('secondaryMuscles', [])
                equipment_raw = item.get('equipment', 'other') or 'other'
                category_raw = item.get('category', 'strength') or 'strength'
                level = item.get('level', 'beginner') or 'beginner'
                instructions = ' '.join(item.get('instructions', []))
                images = item.get('images', [])
                image_url = build_image_url(images)

                # Map muscle group
                muscle = 'full_body'
                for p in primary:
                    if p.lower() in MUSCLE_GROUP_MAP:
                        muscle = MUSCLE_GROUP_MAP[p.lower()]
                        break

                equipment = EQUIPMENT_MAP.get(equipment_raw.lower(), 'other')

                category_map = {
                    'strength': 'strength',
                    'stretching': 'mobility',
                    'cardio': 'cardio',
                    'plyometrics': 'cardio',
                    'powerlifting': 'strength',
                    'olympic weightlifting': 'strength',
                    'strongman': 'strength',
                }
                category = category_map.get(category_raw.lower(), 'strength')

                difficulty_map = {
                    'beginner': 'beginner',
                    'intermediate': 'intermediate',
                    'expert': 'expert',
                }
                difficulty = difficulty_map.get(level.lower(), 'beginner')

                check_text = name + ' ' + instructions
                is_knee_safe = is_safe(check_text, '', KNEE_UNSAFE)
                is_back_safe = is_safe(check_text, '', BACK_UNSAFE)
                is_shoulder_safe = is_safe(check_text, '', SHOULDER_UNSAFE)
                is_arthritis_safe = is_safe(check_text, '', ARTHRITIS_UNSAFE)
                is_hypertension_safe = is_safe(check_text, '', HYPERTENSION_UNSAFE)

                fields = dict(
                    category=category,
                    difficulty=difficulty,
                    equipment=equipment,
                    muscle_group=muscle,
                    secondary_muscles=', '.join(secondary),
                    description=category_raw,
                    instructions=instructions,
                    is_knee_safe=is_knee_safe,
                    is_back_safe=is_back_safe,
                    is_shoulder_safe=is_shoulder_safe,
                    is_arthritis_safe=is_arthritis_safe,
                    is_hypertension_safe=is_hypertension_safe,
                    default_sets=3,
                    default_reps=10,
                    default_rest_seconds=60,
                    source_id=item.get('id', ''),
                    image_url=image_url,
                )

                obj, was_created = Exercise.objects.update_or_create(
                    name=name,
                    defaults=fields
                )

                if was_created:
                    created += 1
                else:
                    updated += 1

            except Exception as e:
                self.stdout.write(f'Error on {item.get("name", "unknown")}: {e}')
                skipped += 1

        self.stdout.write(self.style.SUCCESS(
            f'Done! Created {created}, updated {updated}, skipped {skipped}'
        ))