from typing import Optional
from openai import AsyncOpenAI
from app.core.config import settings
import json

DEPARTMENTS = [
    "Water Supply",
    "Road Infrastructure",
    "Electricity",
    "Sanitation & Waste",
    "Public Health",
    "Education",
    "Police & Security",
    "Municipal Administration",
    "Parks & Recreation",
    "Taxation & Revenue",
]

OFFICERS = [
    "Officer Sharma",
    "Officer Patel",
    "Officer Gupta",
    "Officer Reddy",
    "Officer Khan",
]

CLASSIFY_PROMPT = """You are an AI assistant for Jansevak, a smart governance platform.
Your task is to classify citizen complaints, suggest a priority level, and recommend an officer.

Available departments:
{departments}

Available officers:
{officers}

Priority levels: low, medium, high

Given the complaint, respond with ONLY a valid JSON object like:
{{
  "department": "<department name from the list>",
  "priority": "<low|medium|high>",
  "suggested_officer": "<officer name from the list>",
  "reason": "<brief one-line explanation>"
}}

Do not include anything else in your response."""

CHAT_PROMPT = """You are Jansevak AI Assistant, helping government administrators manage complaints efficiently.
You are concise, professional, and helpful. You understand governance, complaint management, and public service.
Answer clearly and briefly."""


class AIAgent:
    def __init__(self):
        self.client: Optional[AsyncOpenAI] = None
        if settings.OPENAI_API_KEY:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    def _check_client(self):
        if not self.client:
            raise ValueError("OpenAI API key not configured. Set OPENAI_API_KEY in .env")

    async def classify_complaint(self, title: str, description: str) -> dict:
        self._check_client()
        dept_list = "\n".join(f"- {d}" for d in DEPARTMENTS)
        officer_list = "\n".join(f"- {o}" for o in OFFICERS)
        prompt = CLASSIFY_PROMPT.format(departments=dept_list, officers=officer_list)
        user_message = f"Complaint Title: {title}\nDescription: {description}"

        response = await self.client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=0.1,
            max_tokens=200,
        )
        content = response.choices[0].message.content.strip()
        return json.loads(content)

    async def chat(self, messages: list[dict]) -> str:
        self._check_client()
        full_messages = [{"role": "system", "content": CHAT_PROMPT}] + messages
        response = await self.client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=full_messages,
            temperature=0.7,
            max_tokens=600,
        )
        return response.choices[0].message.content.strip()


agent = AIAgent()
