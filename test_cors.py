"""
Quick CORS test script.
Run this after starting the API server to verify CORS is working.
"""

import requests

def test_cors():
    """Test CORS configuration."""
    
    base_url = "http://localhost:8000"
    
    print("=" * 60)
    print("CORS Configuration Test")
    print("=" * 60)
    
    # Test 1: Get CORS info
    print("\n1. Checking CORS configuration...")
    try:
        response = requests.get(f"{base_url}/cors-info")
        if response.status_code == 200:
            cors_info = response.json()
            print("✅ CORS Info endpoint accessible")
            print(f"   Allow all origins: {cors_info['allow_all_origins']}")
            print(f"   Configured origins: {cors_info['configured_origins']}")
            print(f"   Allow credentials: {cors_info['allow_credentials']}")
        else:
            print(f"❌ CORS Info endpoint returned {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API server. Is it running?")
        print(f"   Start it with: uvicorn app.main:app --host 0.0.0.0 --port 8000")
        return False
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False
    
    # Test 2: Simulate cross-origin request
    print("\n2. Testing cross-origin request with Origin header...")
    try:
        headers = {
            "Origin": "http://example.com",
            "Content-Type": "application/json"
        }
        response = requests.get(f"{base_url}/health", headers=headers)
        
        # Check for CORS headers in response
        cors_header = response.headers.get("Access-Control-Allow-Origin")
        if cors_header:
            print(f"✅ Access-Control-Allow-Origin: {cors_header}")
            if cors_header == "*":
                print("   ✅ Wildcard (*) - allows ALL origins")
        else:
            print("❌ No Access-Control-Allow-Origin header in response")
            
        expose_headers = response.headers.get("Access-Control-Expose-Headers")
        if expose_headers:
            print(f"✅ Access-Control-Expose-Headers: {expose_headers}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False
    
    # Test 3: Preflight request (OPTIONS)
    print("\n3. Testing preflight request (OPTIONS)...")
    try:
        headers = {
            "Origin": "http://example.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type"
        }
        response = requests.options(f"{base_url}/api/v1/chat", headers=headers)
        
        allow_origin = response.headers.get("Access-Control-Allow-Origin")
        allow_methods = response.headers.get("Access-Control-Allow-Methods")
        allow_headers = response.headers.get("Access-Control-Allow-Headers")
        
        if allow_origin:
            print(f"✅ Access-Control-Allow-Origin: {allow_origin}")
        else:
            print("❌ No Access-Control-Allow-Origin in preflight response")
            
        if allow_methods:
            print(f"✅ Access-Control-Allow-Methods: {allow_methods}")
            
        if allow_headers:
            print(f"✅ Access-Control-Allow-Headers: {allow_headers}")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False
    
    # Test 4: Test with different origins
    print("\n4. Testing multiple origins...")
    test_origins = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://192.168.1.100:8080",
        "https://yourdomain.com",
        "https://app.example.com"
    ]
    
    for origin in test_origins:
        try:
            headers = {"Origin": origin}
            response = requests.get(f"{base_url}/health", headers=headers)
            cors_header = response.headers.get("Access-Control-Allow-Origin")
            if cors_header == "*" or cors_header == origin:
                print(f"   ✅ {origin} - allowed")
            else:
                print(f"   ❌ {origin} - blocked")
        except:
            pass
    
    print("\n" + "=" * 60)
    print("CORS Test Complete!")
    print("=" * 60)
    print("\nTo test from a browser:")
    print("1. Open browser console (F12)")
    print("2. Run:")
    print(f"   fetch('{base_url}/health')")
    print("     .then(r => r.json())")
    print("     .then(d => console.log('Success!', d))")
    print("     .catch(e => console.error('CORS Error:', e))")
    print("\n" + "=" * 60)
    
    return True


if __name__ == "__main__":
    import sys
    success = test_cors()
    sys.exit(0 if success else 1)
