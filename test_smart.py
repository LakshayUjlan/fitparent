import requests

# Step 1 - login to get token
login = requests.post('http://localhost:8000/api/users/login/', json={
    'username': 'Lakshay',  # change this
    'password': '9718' ,  # change this
})
print('Login response:', login.status_code, login.json())

token = login.json().get('access')
print('Token:', token[:20] if token else 'LOGIN FAILED')

# Step 2 - test smart coach
headers = {'Authorization': f'Bearer {token}'}

# Test 1 - single workout
res1 = requests.post('http://localhost:8000/api/coach/smart/', 
    json={'message': 'lets hit chest today'},
    headers=headers
)
print('\n--- TEST 1: lets hit chest today ---')
print(res1.json())

# Test 2 - full week plan
res2 = requests.post('http://localhost:8000/api/coach/smart/',
    json={'message': 'give me a full week plan'},
    headers=headers
)
print('\n--- TEST 2: full week plan ---')
print(res2.json())

# Test 3 - check schedule
res3 = requests.post('http://localhost:8000/api/coach/smart/',
    json={'message': 'what should I do today'},
    headers=headers
)
print('\n--- TEST 3: check schedule ---')
print(res3.json())
