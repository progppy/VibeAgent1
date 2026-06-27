import csv
import json
import os
from typing import Any

import httpx
from pydantic import BaseModel, Field


class FetchWebPageArgs(BaseModel):
    url: str = Field(..., description="The full URL of the web page to fetch")


class GetWeatherArgs(BaseModel):
    city: str = Field(..., description="City name, optionally with country code (e.g. 'London,UK')")


class ParseCsvArgs(BaseModel):
    file_path: str = Field(..., description="Absolute or relative path to the CSV file")
    max_rows: int = Field(default=20, description="Maximum number of data rows to include in output")


class ReadFileArgs(BaseModel):
    file_path: str = Field(..., description="Absolute or relative path to the text file to read")


TOOL_REGISTRY: dict[str, dict[str, Any]] = {}


async def fetch_web_page(url: str) -> str:
    """Fetch content from a web page and return it as text."""
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        text = response.text

        if len(text) > 8000:
            text = text[:8000] + "\n\n... [content truncated at 8000 characters]"

        return f"Status: {response.status_code}\nContent-Type: {content_type}\n\n{text}"


async def get_weather(city: str) -> str:
    """Get current weather for a city using wttr.in (no API key required)."""
    url = f"https://wttr.in/{city}?format=j1"
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()

    current = data.get("current_condition", [{}])[0]
    location = data.get("nearest_area", [{}])[0]

    weather_desc = current.get("weatherDesc", [{}])[0].get("value", "N/A")
    temp_c = current.get("temp_C", "N/A")
    feels_like = current.get("FeelsLikeC", "N/A")
    humidity = current.get("humidity", "N/A")
    wind_speed = current.get("windspeedKmph", "N/A")
    wind_dir = current.get("winddir16Point", "N/A")
    visibility = current.get("visibility", "N/A")

    return (
        f"Weather for {location.get('areaName', [{}])[0].get('value', city)}, "
        f"{location.get('country', [{}])[0].get('value', '')}\n"
        f"Condition: {weather_desc}\n"
        f"Temperature: {temp_c}°C (feels like {feels_like}°C)\n"
        f"Humidity: {humidity}%\n"
        f"Wind: {wind_speed} km/h {wind_dir}\n"
        f"Visibility: {visibility} km"
    )


async def parse_csv(file_path: str, max_rows: int = 20) -> str:
    """Parse a CSV file and return summary information."""
    if not os.path.exists(file_path):
        return f"Error: File not found at '{file_path}'"

    try:
        with open(file_path, "r", newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)

        if not rows:
            return f"File '{file_path}' is empty."

        headers = rows[0]
        data_rows = rows[1:]
        display_rows = data_rows[:max_rows]

        output = [
            f"CSV File: {file_path}",
            f"Columns ({len(headers)}): {', '.join(headers)}",
            f"Total data rows: {len(data_rows)}",
            f"Showing first {len(display_rows)} rows:\n",
        ]

        col_widths = [max(len(str(row[i])) if i < len(row) else 0 for row in [headers] + display_rows) for i in range(len(headers))]

        header_line = " | ".join(str(h).ljust(col_widths[i]) for i, h in enumerate(headers))
        output.append(header_line)
        output.append("-" * len(header_line))

        for row in display_rows:
            padded = []
            for i in range(len(headers)):
                val = row[i] if i < len(row) else ""
                padded.append(str(val).ljust(col_widths[i]))
            output.append(" | ".join(padded))

        if len(data_rows) > max_rows:
            output.append(f"\n... and {len(data_rows) - max_rows} more rows.")

        return "\n".join(output)

    except Exception as e:
        return f"Error parsing CSV: {type(e).__name__}: {e}"


async def read_file(file_path: str) -> str:
    """Read a local text file and return its contents."""
    if not os.path.exists(file_path):
        return f"Error: File not found at '{file_path}'"

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        if len(content) > 8000:
            content = content[:8000] + "\n\n... [content truncated at 8000 characters]"

        file_size = os.path.getsize(file_path)
        return f"File: {file_path} ({file_size} bytes)\n{'-' * 40}\n{content}"

    except Exception as e:
        return f"Error reading file: {type(e).__name__}: {e}"


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "fetch_web_page",
            "description": "Fetch and return the text content of a web page given its URL.",
            "parameters": FetchWebPageArgs.model_json_schema(),
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather conditions for a given city worldwide using wttr.in.",
            "parameters": GetWeatherArgs.model_json_schema(),
        },
    },
    {
        "type": "function",
        "function": {
            "name": "parse_csv",
            "description": "Parse a local CSV file, returning column names, row count, and a sample of the data.",
            "parameters": ParseCsvArgs.model_json_schema(),
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read and return the contents of a local text file.",
            "parameters": ReadFileArgs.model_json_schema(),
        },
    },
]

TOOL_HANDLERS = {
    "fetch_web_page": fetch_web_page,
    "get_weather": get_weather,
    "parse_csv": parse_csv,
    "read_file": read_file,
}
