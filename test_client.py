"""
test_client.py
Simple test client to demonstrate conversation flow and timeout handling
"""

import requests
import time
import json

BASE_URL = "http://localhost:8000"

def pretty_print(response_json):
    """Pretty print JSON response"""
    print(json.dumps(response_json, indent=2))
    print("\n" + "="*80 + "\n")

def test_new_conversation():
    """Test starting a new conversation"""
    print("TEST 1: Starting New Conversation")
    print("-" * 80)
    
    response = requests.post(
        f"{BASE_URL}/chat",
        json={
            "statement": "",
            "conversation": []
        }
    )
    
    print(f"Status Code: {response.status_code}")
    pretty_print(response.json())
    return response.json()

def test_user_query(conversation_history):
    """Test sending a user query"""
    print("TEST 2: User Query")
    print("-" * 80)
    
    current_time = time.time()
    
    response = requests.post(
        f"{BASE_URL}/chat",
        json={
            "statement": "What is your website?",
            "conversation": conversation_history.get("conversation", []),
            "last_activity_time": current_time
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Timestamp: {current_time}")
    pretty_print(response.json())
    return response.json()

def test_closing_statement(conversation_history):
    """Test sending a closing statement"""
    print("TEST 3: Closing Statement")
    print("-" * 80)
    
    response = requests.post(
        f"{BASE_URL}/chat",
        json={
            "statement": "Thanks for the help!",
            "conversation": conversation_history.get("conversation", [])
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Completed: {response.json().get('completed')}")
    pretty_print(response.json())
    return response.json()

def test_timeout(conversation_history):
    """Test timeout scenario (simulated)"""
    print("TEST 4: Timeout Scenario (35 seconds ago)")
    print("-" * 80)
    
    # Simulate timestamp from 35 seconds ago
    old_timestamp = time.time() - 35
    
    response = requests.post(
        f"{BASE_URL}/chat",
        json={
            "statement": "",
            "conversation": conversation_history.get("conversation", []),
            "last_activity_time": old_timestamp
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Old Timestamp: {old_timestamp}")
    print(f"Current Time: {time.time()}")
    print(f"Time Difference: {time.time() - old_timestamp:.1f} seconds")
    print(f"Completed: {response.json().get('completed')}")
    pretty_print(response.json())
    return response.json()

def test_multiple_queries(conversation_history):
    """Test multiple back-and-forth queries"""
    print("TEST 5: Multiple Queries")
    print("-" * 80)
    
    queries = [
        "What services do you provide?",
        "How can I contact you?",
        "What are your business hours?"
    ]
    
    current_conv = conversation_history
    
    for i, query in enumerate(queries, 1):
        print(f"\nQuery {i}: {query}")
        print("-" * 40)
        
        current_time = time.time()
        response = requests.post(
            f"{BASE_URL}/chat",
            json={
                "statement": query,
                "conversation": current_conv.get("conversation", []),
                "last_activity_time": current_time
            }
        )
        
        print(f"Status Code: {response.status_code}")
        current_conv = response.json()
        
        # Show only the latest exchange
        conv = current_conv.get("conversation", [])
        if len(conv) >= 2:
            print(f"User: {conv[-2].get('message')}")
            print(f"Agent: {conv[-1].get('message')}")
        
        print()
        time.sleep(1)  # Brief pause between queries
    
    pretty_print(current_conv)
    return current_conv

def run_all_tests():
    """Run all test scenarios"""
    print("\n" + "="*80)
    print("SLM CHATBOT - COMPREHENSIVE TEST SUITE")
    print("="*80 + "\n")
    
    try:
        # Test 1: New conversation
        result1 = test_new_conversation()
        
        # Test 2: User query
        result2 = test_user_query(result1)
        
        # Test 3: Continue with another query
        result3 = test_user_query(result2)
        
        # Test 4: Multiple queries
        result4 = test_multiple_queries(result3)
        
        # Test 5: Closing statement
        result5 = test_closing_statement(result4)
        
        # Test 6: Timeout scenario
        # Start fresh conversation for timeout test
        fresh_start = test_new_conversation()
        fresh_query = test_user_query(fresh_start)
        test_timeout(fresh_query)
        
        print("\n" + "="*80)
        print("ALL TESTS COMPLETED SUCCESSFULLY!")
        print("="*80 + "\n")
        
    except requests.exceptions.ConnectionError:
        print("\nERROR: Could not connect to the server.")
        print("Make sure the server is running at http://localhost:8000")
        print("\nStart the server with:")
        print("  python -m app.main")
    except Exception as e:
        print(f"\nERROR: {str(e)}")
        import traceback
        traceback.print_exc()

def interactive_chat():
    """Interactive chat mode for manual testing"""
    print("\n" + "="*80)
    print("INTERACTIVE CHAT MODE")
    print("="*80)
    print("Commands:")
    print("  - Type your message to chat")
    print("  - Type 'quit' or 'exit' to end")
    print("  - Type 'timeout' to simulate 30-second timeout")
    print("="*80 + "\n")
    
    # Start new conversation
    conversation = {"conversation": []}
    last_activity_time = time.time()
    
    try:
        # Get initial greeting
        response = requests.post(
            f"{BASE_URL}/chat",
            json={"statement": "", "conversation": []}
        )
        conversation = response.json()
        print(f"Agent: {conversation['conversation'][0]['message']}\n")
        
        while True:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit']:
                print("\nEnding chat session. Goodbye!")
                break
            
            if user_input.lower() == 'timeout':
                # Simulate timeout
                last_activity_time = time.time() - 35
                print("\n[Simulating 35-second timeout...]")
                user_input = ""
            
            # Send message
            response = requests.post(
                f"{BASE_URL}/chat",
                json={
                    "statement": user_input,
                    "conversation": conversation.get("conversation", []),
                    "last_activity_time": last_activity_time
                }
            )
            
            result = response.json()
            conversation = result
            last_activity_time = time.time()
            
            # Display agent's response
            conv = result.get("conversation", [])
            if conv:
                agent_msg = conv[-1].get("message", "")
                print(f"\nAgent: {agent_msg}")
                
                if result.get("completed"):
                    print("\n[Conversation ended - 'completed' flag is True]")
                    print("Start a new session? (y/n): ", end="")
                    if input().lower() == 'y':
                        conversation = {"conversation": []}
                        last_activity_time = time.time()
                        response = requests.post(
                            f"{BASE_URL}/chat",
                            json={"statement": "", "conversation": []}
                        )
                        conversation = response.json()
                        print(f"\nAgent: {conversation['conversation'][0]['message']}")
                    else:
                        break
            print()
            
    except requests.exceptions.ConnectionError:
        print("\nERROR: Could not connect to the server.")
        print("Make sure the server is running at http://localhost:8000")
    except KeyboardInterrupt:
        print("\n\nChat interrupted. Goodbye!")
    except Exception as e:
        print(f"\nERROR: {str(e)}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        interactive_chat()
    else:
        run_all_tests()
        
        print("\nTo run in interactive mode, use:")
        print("  python test_client.py interactive")