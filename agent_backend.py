import os
import json
from email.message import EmailMessage

import httpx
import aiosqlite
from dotenv import load_dotenv

from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient


DB_PATH = "app_data.db"


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS customer_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id TEXT NOT NULL,
                note TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.commit()


async def get_user_from_api(user_id: int) -> str:
    """Fetch a sample user profile from a public API."""
    url = f"https://jsonplaceholder.typicode.com/users/{user_id}"
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()

    result = {
        "id": data["id"],
        "name": data["name"],
        "email": data["email"],
        "company": data["company"]["name"],
        "city": data["address"]["city"],
    }
    return json.dumps(result, indent=2)


async def save_customer_note(customer_id: str, note: str) -> str:
    """Save a note into the local SQLite database."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO customer_notes (customer_id, note) VALUES (?, ?)",
            (customer_id, note),
        )
        await db.commit()
    return f"Saved note for customer_id={customer_id}"


async def get_customer_notes(customer_id: str) -> str:
    """Retrieve notes for a customer from the SQLite database."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT id, customer_id, note, created_at
            FROM customer_notes
            WHERE customer_id = ?
            ORDER BY created_at DESC
            """,
            (customer_id,),
        )
        rows = await cursor.fetchall()

    if not rows:
        return f"No notes found for customer_id={customer_id}"

    notes = [
        {
            "id": row[0],
            "customer_id": row[1],
            "note": row[2],
            "created_at": row[3],
        }
        for row in rows
    ]
    return json.dumps(notes, indent=2)


async def send_email(to_email: str, subject: str, body: str) -> str:
    """Send an email via SMTP, or simulate sending in dev mode."""
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = os.getenv("SMTP_PORT")
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    email_from = os.getenv("EMAIL_FROM", smtp_username or "noreply@example.com")

    if not all([smtp_host, smtp_port, smtp_username, smtp_password]):
        return (
            f"[DEV MODE] Email not actually sent.\n"
            f"To: {to_email}\n"
            f"Subject: {subject}\n\n"
            f"{body}"
        )

    msg = EmailMessage()
    msg["From"] = email_from
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    import smtplib

    with smtplib.SMTP(smtp_host, int(smtp_port)) as server:
        server.starttls()
        server.login(smtp_username, smtp_password)
        server.send_message(msg)

    return f"Email sent successfully to {to_email}"


async def get_weather(city: str) -> str:
    """Get current weather for a city using Open-Meteo geocoding + forecast APIs."""
    async with httpx.AsyncClient(timeout=20.0) as client:
        geo_resp = await client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en", "format": "json"},
        )
        geo_resp.raise_for_status()
        geo_data = geo_resp.json()

        results = geo_data.get("results", [])
        if not results:
            return f"Could not find location '{city}'."

        place = results[0]
        latitude = place["latitude"]
        longitude = place["longitude"]
        resolved_name = place["name"]
        country = place.get("country", "")
        admin1 = place.get("admin1", "")

        weather_resp = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "apparent_temperature",
                    "is_day",
                    "precipitation",
                    "weather_code",
                    "wind_speed_10m",
                ],
                "timezone": "auto",
                "forecast_days": 1,
            },
        )
        weather_resp.raise_for_status()
        weather_data = weather_resp.json()

    current = weather_data.get("current", {})
    units = weather_data.get("current_units", {})

    result = {
        "location": {
            "name": resolved_name,
            "admin1": admin1,
            "country": country,
            "latitude": latitude,
            "longitude": longitude,
        },
        "current_weather": {
            "temperature": f"{current.get('temperature_2m')} {units.get('temperature_2m', '')}",
            "apparent_temperature": f"{current.get('apparent_temperature')} {units.get('apparent_temperature', '')}",
            "relative_humidity": f"{current.get('relative_humidity_2m')} {units.get('relative_humidity_2m', '')}",
            "precipitation": f"{current.get('precipitation')} {units.get('precipitation', '')}",
            "wind_speed": f"{current.get('wind_speed_10m')} {units.get('wind_speed_10m', '')}",
            "weather_code": current.get("weather_code"),
            "is_day": current.get("is_day"),
            "time": current.get("time"),
        },
    }
    return json.dumps(result, indent=2)


async def build_agent():
    load_dotenv()
    await init_db()

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is missing. Add it to your .env file.")

    model_client = OpenAIChatCompletionClient(
        model="gpt-4o",
        api_key=api_key,
    )

    agent = AssistantAgent(
        name="operations_agent",
        model_client=model_client,
        tools=[
            get_user_from_api,
            save_customer_note,
            get_customer_notes,
            send_email,
            get_weather,
        ],
        system_message=(
            "You are a helpful operations assistant. "
            "Use tools when needed. "
            "Use the API tool for user/customer lookup. "
            "Use database tools to save or retrieve notes. "
            "Use the email tool when the user asks to send a notification. "
            "Use the weather tool when the user asks about weather in a city. "
            "Always give a concise final answer."
        ),
        reflect_on_tool_use=True,
        model_client_stream=False,
    )
    return agent, model_client


async def ask_agent(task: str) -> str:
    agent, model_client = await build_agent()
    try:
        result = await agent.run(task=task)
        messages = getattr(result, "messages", [])
        if messages:
            last = messages[-1]
            content = getattr(last, "content", None)
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                return "\n".join(str(item) for item in content)
        return str(result)
    finally:
        await model_client.close()
