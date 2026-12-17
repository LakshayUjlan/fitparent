import json
import logging
from pathlib import Path

from PIL import Image
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions

from core.ai import generate_json, AIUnavailable

log = logging.getLogger('fitparent.scan')

EQUIPMENT_MAP = {
    'chair': 'chair',
    'bottle': 'water bottle',
    'cup': 'water bottle',
    'couch': 'couch',
    'sofa': 'couch',
    'bed': 'bed',
    'book': 'weight substitute',
    'backpack': 'weight substitute',
    'handbag': 'weight substitute',
    'umbrella': 'stick/pole',
    'bench': 'bench',
    'table': 'table',
    'laptop': 'desk/table',
    'keyboard': 'desk/table',
    'person': None,
}

_yolo_model = None
WEIGHTS = Path(__file__).resolve().parent.parent / 'yolov8n.pt'


def get_yolo():
    """Load YOLO on first scan instead of at import time, so the whole server
    doesn't need PyTorch just to start, and the weights path no longer depends
    on which folder you ran manage.py from."""
    global _yolo_model
    if _yolo_model is None:
        from ultralytics import YOLO
        _yolo_model = YOLO(str(WEIGHTS))
    return _yolo_model


class ScanEquipmentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user

        image_file = request.FILES.get('image')
        if not image_file:
            return Response({'error': 'No image provided'}, status=400)

        try:
            image = Image.open(image_file).convert('RGB')
        except Exception:
            return Response({'error': 'Could not read that image'}, status=400)

        try:
            results = get_yolo()(image, verbose=False)
        except ImportError:
            return Response(
                {'error': 'Equipment scan needs ultralytics: pip install ultralytics'},
                status=503,
            )

        detected = []
        for result in results:
            for box in result.boxes:
                class_name = result.names[int(box.cls)]
                confidence = float(box.conf)
                if confidence > 0.4 and class_name in EQUIPMENT_MAP:
                    equipment = EQUIPMENT_MAP[class_name]
                    if equipment and equipment not in detected:
                        detected.append(equipment)

        if not detected:
            detected.append('bodyweight only')

        conditions = []
        if user.has_knee_injury: conditions.append("knee injury")
        if user.has_back_injury: conditions.append("back injury")
        if user.has_arthritis: conditions.append("arthritis")
        if user.has_hypertension: conditions.append("hypertension")

        prompt = f"""
You are a fitness coach for older adults in India.
Generate a safe home workout using ONLY the equipment listed below.

Person profile:
- Age: {user.age or 60}
- Conditions: {', '.join(conditions) or 'none'}
- Activity level: {user.activity_level}

Equipment AVAILABLE (use ONLY these):
{chr(10).join(f'- {eq}' for eq in detected)}

STRICT RULES:
- Every exercise MUST use only the equipment listed above
- Do NOT suggest any equipment not in the list
- 4 to 5 exercises only
- Safe for older adults

Return ONLY valid JSON, no markdown, no backticks:
{{
  "equipment_found": {json.dumps(detected)},
  "workout_title": "Short title",
  "exercises": [
    {{
      "name": "Exercise name",
      "sets": 3,
      "reps": 10,
      "rest_seconds": 60,
      "equipment_used": "item from list",
      "instruction": "Simple instruction",
      "modification": "Easier version"
    }}
  ]
}}
"""

        ai_ok = True
        try:
            workout_data = generate_json(prompt)
            if not isinstance(workout_data, dict) or not workout_data.get('exercises'):
                raise AIUnavailable('unexpected shape')
        except AIUnavailable:
            ai_ok = False
            workout_data = {
                "equipment_found": detected,
                "workout_title": "Home Bodyweight Workout",
                "exercises": [
                    {"name": "Chair Squat", "sets": 3, "reps": 10, "rest_seconds": 90, "equipment_used": "chair", "instruction": "Sit and stand slowly", "modification": "Hold armrests"},
                    {"name": "Wall Push-up", "sets": 3, "reps": 10, "rest_seconds": 60, "equipment_used": "wall", "instruction": "Push against wall", "modification": "Stand closer to wall"},
                    {"name": "Seated Leg Raise", "sets": 2, "reps": 12, "rest_seconds": 60, "equipment_used": "chair", "instruction": "Raise legs while seated", "modification": "One leg at a time"},
                    {"name": "Single Leg Stand", "sets": 3, "reps": 30, "rest_seconds": 45, "equipment_used": "bodyweight", "instruction": "Stand on one leg near wall", "modification": "Touch wall for balance"},
                ]
            }

        return Response({
            'detected_equipment': detected,
            'workout': workout_data,
            'source': 'ai' if ai_ok else 'fallback',
        })