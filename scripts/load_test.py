import time
import asyncio
import httpx
import sys

API_URL = "http://localhost:8000/api/predict"
STATUS_URL = "http://localhost:8000/api/status"

# List of 10 different apps to simulate unique parallel user queries
TEST_APPS = [
    "https://play.google.com/store/apps/details?id=com.whatsapp",
    "https://play.google.com/store/apps/details?id=com.instagram.android",
    "https://play.google.com/store/apps/details?id=com.facebook.katana",
    "https://play.google.com/store/apps/details?id=com.facebook.orca",
    "https://play.google.com/store/apps/details?id=com.spotify.music",
    "https://play.google.com/store/apps/details?id=com.snapchat.android",
    "https://play.google.com/store/apps/details?id=com.twitter.android",
    "https://play.google.com/store/apps/details?id=com.netflix.mediaclient",
    "https://play.google.com/store/apps/details?id=com.pinterest",
    "https://play.google.com/store/apps/details?id=com.viber.voip"
]

async def simulate_user(client: httpx.AsyncClient, user_id: int, app_url: str):
    print(f"[User {user_id}] Submitting URL: {app_url}...")
    start_time = time.time()
    
    # 1. Submit prediction request
    try:
        resp = await client.post(API_URL, json={"url": app_url}, timeout=10.0)
        if resp.status_code != 200:
            print(f"[User {user_id}] Failed to enqueue: Status {resp.status_code} - {resp.text}")
            return {"user_id": user_id, "success": False, "error": "Enqueue Failed"}
        
        data = resp.json()
        task_id = data.get("task_id")
        enqueue_latency = time.time() - start_time
        print(f"[User {user_id}] Enqueued successfully (Latency: {enqueue_latency:.3f}s). Task ID: {task_id}")
    except Exception as e:
        print(f"[User {user_id}] Error enqueuing: {e}")
        return {"user_id": user_id, "success": False, "error": str(e)}

    # 2. Poll status until complete
    poll_count = 0
    while True:
        await asyncio.sleep(2.0)
        poll_count += 1
        try:
            status_resp = await client.get(f"{STATUS_URL}/{task_id}", timeout=5.0)
            if status_resp.status_code != 200:
                print(f"[User {user_id}] Status check failed: {status_resp.status_code}")
                continue
            
            status_data = status_resp.json()
            status = status_data.get("status")
            
            if status == "success":
                total_duration = time.time() - start_time
                app_name = status_data.get("result", {}).get("app_name", "Unknown")
                tier = status_data.get("result", {}).get("ml_prediction", {}).get("tier_label", "Unknown")
                print(f"[User {user_id}] SUCCESS! '{app_name}' -> Predicted Tier: {tier} (Completed in {total_duration:.1f}s after {poll_count} polls)")
                return {
                    "user_id": user_id,
                    "success": True,
                    "app_name": app_name,
                    "duration": total_duration,
                    "polls": poll_count
                }
            elif status == "failed":
                total_duration = time.time() - start_time
                error = status_data.get("error", "Unknown error")
                print(f"[User {user_id}] FAILED: {error} (Duration: {total_duration:.1f}s)")
                return {"user_id": user_id, "success": False, "error": error}
            else:
                # Still pending or processing
                print(f"[User {user_id}] Task status: {status} (Poll #{poll_count})")
        except Exception as e:
            print(f"[User {user_id}] Error checking status: {e}")

async def run_load_test(num_users: int):
    print(f"\n============================================================")
    print(f"      STARTING CONCURRENCY TEST FOR {num_users} PARALLEL USERS")
    print(f"============================================================\n")
    
    urls_to_test = TEST_APPS[:num_users]
    
    async with httpx.AsyncClient() as client:
        start_time = time.time()
        # Fire all requests concurrently
        tasks = [simulate_user(client, i + 1, url) for i, url in enumerate(urls_to_test)]
        results = await asyncio.gather(*tasks)
        total_test_duration = time.time() - start_time
        
    # Compile metrics
    successful = [r for r in results if r and r.get("success")]
    failed = [r for r in results if r and not r.get("success")]
    
    print(f"\n============================================================")
    print(f"                      TEST SUMMARY")
    print(f"============================================================")
    print(f"Total Simulating Users: {num_users}")
    print(f"Successful Tasks:       {len(successful)}")
    print(f"Failed Tasks:           {len(failed)}")
    print(f"Total Test Duration:    {total_test_duration:.2f} seconds")
    
    if successful:
        avg_time = sum(r["duration"] for r in successful) / len(successful)
        max_time = max(r["duration"] for r in successful)
        min_time = min(r["duration"] for r in successful)
        print(f"Average Completion:    {avg_time:.2f} seconds")
        print(f"Fastest Completion:    {min_time:.2f} seconds")
        print(f"Slowest Completion:    {max_time:.2f} seconds")
    print(f"============================================================\n")

if __name__ == "__main__":
    users = 2
    if len(sys.argv) > 1:
        try:
            users = int(sys.argv[1])
        except ValueError:
            print("Invalid user count. Using default: 2")
            
    if users < 1 or users > 10:
        print("User count must be between 1 and 10.")
        sys.exit(1)
        
    asyncio.run(run_load_test(users))
