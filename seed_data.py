import httpx
import asyncio

urls = [
    "https://www.youtube.com/watch?v=kJQP7kiw5Fk",
    "https://www.youtube.com/watch?v=JGwWNGJdvx8",
    "https://www.youtube.com/shorts/OmCptRs0Fxw",
    "https://www.youtube.com/watch?v=jNQXAC9IVRw",
    "https://www.youtube.com/watch?v=FGNn28Zk398"
]

async def seed_data():
    async with httpx.AsyncClient(timeout=30.0) as client:
        for url in urls:
            try:
                print(f"Adding {url} ...")
                resp = await client.post("http://127.0.0.1:8000/api/videos", json={"url": url})
                print(f"Result: {resp.status_code} - {resp.text}")
            except Exception as e:
                print(f"Failed to add {url}: {e}")

if __name__ == "__main__":
    asyncio.run(seed_data())
