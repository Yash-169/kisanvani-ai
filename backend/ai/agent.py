import json
from typing import Any, Awaitable, Callable

from google import genai
from google.genai import types
from groq import AsyncGroq

from ai.prompts import build_system_prompt
from ai.rag import AgriKnowledgeBase
from integrations.mandi_client import get_mandi_prices
from integrations.weather_client import get_weather_forecast
from src.config import settings

ToolCallback = Callable[[str, dict[str, Any], str], Awaitable[None]]


class AgriAgent:
    """Multilingual tool-calling agricultural consultant (Gemini primary, Groq fallback)."""

    def __init__(self, kb: AgriKnowledgeBase | None = None) -> None:
        self.kb = kb or AgriKnowledgeBase()
        self._gemini = genai.Client(api_key=settings.GEMINI_API_KEY) if settings.GEMINI_API_KEY else None
        self._groq = AsyncGroq(api_key=settings.GROQ_API_KEY) if settings.GROQ_API_KEY else None

    async def _execute_tool(
        self,
        name: str,
        args: dict[str, Any],
        on_tool_call: ToolCallback | None = None,
    ) -> dict[str, Any]:
        if name == "search_agri_knowledge":
            result = {
                "advisories": self.kb.search(
                    query=args.get("query", ""),
                    crop=args.get("crop", ""),
                )
            }
            summary = f"Found {len(result['advisories'])} agri advisories"
        elif name == "get_weather_forecast":
            result = await get_weather_forecast(args.get("location", "Nashik"))
            summary = (
                f"{result.get('location')}: {result.get('current_temp_c')}°C"
                if "current_temp_c" in result
                else result.get("error", "Weather lookup")
            )
        elif name == "get_mandi_prices":
            result = await get_mandi_prices(
                crop=args.get("crop", ""),
                location=args.get("location", "Maharashtra"),
            )
            top = (result.get("results") or [{}])[0]
            summary = (
                f"{top.get('crop', '')} @ {top.get('market', '')}: ₹{top.get('modal_price', '')}/qtl"
                if top
                else "No Mandi records"
            )
        else:
            result = {"error": f"Unknown tool: {name}"}
            summary = result["error"]

        if on_tool_call:
            await on_tool_call(name, args, summary)
        return result

    async def respond(
        self,
        user_text: str,
        language: str,
        history: list[dict[str, str]],
        farmer: dict[str, Any] | None = None,
        on_tool_call: ToolCallback | None = None,
    ) -> str:
        """Generate a concise spoken reply using Gemini 2.5 Flash or Groq fallback."""
        system_prompt = build_system_prompt(farmer, language)

        if self._gemini:
            try:
                return await self._respond_gemini(
                    system_prompt, user_text, history, on_tool_call
                )
            except Exception:
                pass

        if self._groq:
            try:
                return await self._respond_groq(
                    system_prompt, user_text, history, on_tool_call
                )
            except Exception:
                pass

        if language == "hi":
            return "माफ कीजिए, अभी सिस्टम व्यस्त है। कृपया थोड़ी देर बाद फिर से बोलें।"
        if language == "en":
            return "Sorry, the service is temporarily busy. Please repeat your question."
        return "माफ करा, सध्या सेवा व्यस्त आहे. कृपया तुमचा प्रश्न पुन्हा विचारा."

    async def _respond_gemini(
        self,
        system_prompt: str,
        user_text: str,
        history: list[dict[str, str]],
        on_tool_call: ToolCallback | None,
    ) -> str:
        tool_decls = types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name="search_agri_knowledge",
                    description="Search curated Indian agricultural advisories for crop pests, diseases, and soil care.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {
                            "query": {"type": "STRING", "description": "Symptoms or farming question"},
                            "crop": {"type": "STRING", "description": "Crop name in English, e.g. cotton, onion, wheat"},
                        },
                        "required": ["query"],
                    },
                ),
                types.FunctionDeclaration(
                    name="get_weather_forecast",
                    description="Get live weather and 3-day rain/temperature forecast for an Indian village, town, or district.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {
                            "location": {"type": "STRING", "description": "City, town, or district name, e.g. Nashik"},
                        },
                        "required": ["location"],
                    },
                ),
                types.FunctionDeclaration(
                    name="get_mandi_prices",
                    description="Get current Mandi (agricultural market) crop prices in India.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {
                            "crop": {"type": "STRING", "description": "Crop name in English, e.g. onion, cotton, soybean"},
                            "location": {"type": "STRING", "description": "Market, district, or state, e.g. Nashik or Maharashtra"},
                        },
                        "required": ["crop"],
                    },
                ),
            ]
        )

        contents: list[types.Content] = []
        for turn in history[-8:]:
            role = "user" if turn["speaker"] == "farmer" else "model"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=turn["text"])]))
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_text)]))

        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=[tool_decls],
            temperature=0.4,
            max_output_tokens=220,
        )

        response = await self._gemini.aio.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config=config,
        )

        for _ in range(3):
            fn_calls = response.function_calls
            if not fn_calls:
                break
            contents.append(response.candidates[0].content)
            fn_parts = []
            for call in fn_calls:
                args = dict(call.args or {})
                result = await self._execute_tool(call.name, args, on_tool_call)
                fn_parts.append(
                    types.Part.from_function_response(name=call.name, response=result)
                )
            contents.append(types.Content(role="user", parts=fn_parts))
            response = await self._gemini.aio.models.generate_content(
                model="gemini-2.5-flash",
                contents=contents,
                config=config,
            )

        return (response.text or "").strip()

    async def _respond_groq(
        self,
        system_prompt: str,
        user_text: str,
        history: list[dict[str, str]],
        on_tool_call: ToolCallback | None,
    ) -> str:
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "search_agri_knowledge",
                    "description": "Search Indian agricultural advisories for crop pests, diseases, and soil care.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string"},
                            "crop": {"type": "string"},
                        },
                        "required": ["query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_weather_forecast",
                    "description": "Get live weather and 3-day forecast for an Indian location.",
                    "parameters": {
                        "type": "object",
                        "properties": {"location": {"type": "string"}},
                        "required": ["location"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_mandi_prices",
                    "description": "Get Mandi crop prices in India.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "crop": {"type": "string"},
                            "location": {"type": "string"},
                        },
                        "required": ["crop"],
                    },
                },
            },
        ]

        messages: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for turn in history[-8:]:
            role = "user" if turn["speaker"] == "farmer" else "assistant"
            messages.append({"role": role, "content": turn["text"]})
        messages.append({"role": "user", "content": user_text})

        resp = await self._groq.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            tools=tools,
            temperature=0.4,
            max_tokens=220,
        )
        msg = resp.choices[0].message

        if msg.tool_calls:
            messages.append(msg.model_dump(exclude_none=True))
            for tc in msg.tool_calls:
                args = json.loads(tc.function.arguments or "{}")
                result = await self._execute_tool(tc.function.name, args, on_tool_call)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                )
            resp = await self._groq.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                temperature=0.4,
                max_tokens=220,
            )
            msg = resp.choices[0].message

        return (msg.content or "").strip()
