#!/usr/bin/env python3
"""
Test the main FastAPI application with real Google Trends scraping
"""

import requests
import json
import time


def test_api_endpoint():
    """Test the FastAPI trends endpoint"""
    print("Testing FastAPI Application with Real Google Trends")
    print("=" * 55)
    
    # Test the trends endpoint
    try:
        print("1. Testing /trends endpoint...")
        
        # Make request to the trends endpoint
        url = "http://localhost:8000/trends"
        params = {
            "region": "IN",
            "limit": 8
        }
        
        print(f"   Making request to: {url}")
        print(f"   Parameters: {params}")
        
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            trends = data.get('trends', [])
            
            print(f"   ✓ Response Status: {response.status_code}")
            print(f"   ✓ Found {len(trends)} trending topics")
            print()
            
            print("   Trending Topics:")
            print("   " + "-" * 25)
            for i, trend in enumerate(trends, 1):
                print(f"   {i:2d}. {trend['keyword']}")
            
            print(f"\n   Sample Response:")
            print("   " + json.dumps(data, indent=4)[:400] + "...")
            
            return True
            
        else:
            print(f"   ✗ API returned status code: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    
    except requests.exceptions.ConnectionError:
        print("   ✗ Connection failed - is the server running?")
        print("   Start the server with: python main.py")
        return False
    except Exception as e:
        print(f"   ✗ Request failed: {e}")
        return False


def test_background_job():
    """Test the background job trigger"""
    try:
        print("\n2. Testing background job trigger...")
        
        url = "http://localhost:8000/trigger-collection"
        
        response = requests.post(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✓ Background job triggered: {data}")
            return True
        else:
            print(f"   ✗ Background job failed: {response.status_code}")
            return False
    
    except Exception as e:
        print(f"   ✗ Background job test failed: {e}")
        return False


def main():
    """Run the API tests"""
    try:
        # Test basic endpoint
        endpoint_success = test_api_endpoint()
        
        # Test background job
        job_success = test_background_job()
        
        print("\n" + "=" * 55)
        if endpoint_success:
            print("🎉 Google Trends API integration is working!")
            print("✅ Real trending data is being scraped and served")
        else:
            print("❌ API test failed")
        
        if job_success:
            print("✅ Background jobs are working")
        else:
            print("❌ Background job test failed")
        
    except Exception as e:
        print(f"Test execution failed: {e}")


if __name__ == "__main__":
    main()