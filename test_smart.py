"""Manual smoke test for the smart coach. Run the server first, then:
   FP_USER=yourname FP_PASS=yourpass python test_smart.py
"""
import os
import requests

BASE = os.getenv('FP_BASE', 'http://localhost:8000/api')
login = requests.post(f'{BASE}/users/login/', json={
    'username': os.environ['FP_USER'],
    'password': os.environ['FP_PASS'],
})
print('Login:', login.status_code)
token = login.json().get('access')
headers = {'Authorization': f'Bearer {token}'}

for msg in ['lets hit chest today', 'give me a full week plan', 'what should I do today']:
    r = requests.post(f'{BASE}/coach/smart/', json={'message': msg}, headers=headers)
    print(f'\n--- {msg} ---\n', r.status_code, r.json())
