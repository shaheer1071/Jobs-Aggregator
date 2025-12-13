import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_root():
    """Test GET /"""
    response = requests.get(f"{BASE_URL}/")
    print("GET /")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")
    return response.json()

def test_health():
    """Test GET /health"""
    response = requests.get(f"{BASE_URL}/health")
    print("GET /health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")
    return response.json()

def test_chat_test():
    """Test POST /chat/test"""
    payload = {
        "user_id": "test_user_123",
        "message": "Hello, this is a test message"
    }
    response = requests.post(f"{BASE_URL}/chat/test", json=payload)
    print("POST /chat/test")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")
    return response.json()

def test_jobs():
    """Test POST /jobs"""
    payload = {
        "query": "Python developer in New York"
    }
    response = requests.post(f"{BASE_URL}/jobs", json=payload)
    print("POST /jobs")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")
    return response.json()

def test_chat():
    """Test POST /chat"""
    payload = {
        "user_id": "user_456",
        "message": "I'm looking for a software engineer position",
        "timestamp": datetime.now().isoformat()
    }
    response = requests.post(f"{BASE_URL}/chat", json=payload)
    print("POST /chat")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")
    return response.json()

def test_chat_history(user_id="user_456", limit=10):
    """Test GET /chat/history"""
    params = {"user_id": user_id, "limit": limit}
    response = requests.get(f"{BASE_URL}/chat/history", params=params)
    print(f"GET /chat/history?user_id={user_id}&limit={limit}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")
    return response.json()

def test_user_jobs(user_id="user_456", limit=10):
    """Test GET /jobs/user/{user_id}"""
    params = {"limit": limit}
    response = requests.get(f"{BASE_URL}/jobs/user/{user_id}", params=params)
    print(f"GET /jobs/user/{user_id}?limit={limit}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")
    return response.json()

def test_get_profile(user_id="user_456"):
    """Test GET /profile/{user_id}"""
    response = requests.get(f"{BASE_URL}/profile/{user_id}")
    print(f"GET /profile/{user_id}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")
    return response.json()

if __name__ == "__main__":
    print("=" * 60)
    print("API TESTING - ALL ENDPOINTS")
    print("=" * 60 + "\n")
    
    try:
        # Test all endpoints
        test_root()
        test_health()
        test_chat_test()
        test_jobs()
        test_chat()
        test_chat_history()
        test_user_jobs()
        test_get_profile()
        
        print("=" * 60)
        print("ALL TESTS COMPLETED")
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("ERROR: Could not connect to the server.")
        print("Make sure the backend is running on http://localhost:8000")
    except Exception as e:
        print(f"ERROR: {e}")
