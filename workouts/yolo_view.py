import os
import json
from PIL import Image
from ultralytics import YOLO
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from google import genai
from health.models import PainLog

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

yolo_model = YOLO('yolov8n.pt')


class ScanEquipmentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user

        image_file = request.FILES.get('image')
        if not image_file:
            return Response({'error': 'No image provided'}, status=400)

        image = Image.open(image_file)
        results = yolo_model(image)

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

        try:
            client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
            response = client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt
            )
            print('GEMINI RAW:', response.text)
            clean = response.text.strip().replace('```json', '').replace('```', '').strip()
            workout_data = json.loads(clean)
        except Exception as e:
            print('GEMINI ERROR:', str(e))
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
            'workout': workout_data
        })