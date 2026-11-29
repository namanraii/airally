# Submission text

Live app: https://airally-namanraiis-projects.vercel.app
Demo video: https://airally-namanraiis-projects.vercel.app/demo.mp4
Repository: https://github.com/namanraii/airally

## Deployed version updates

AirAlly turns live air-quality and weather data for any city into a personalised daily plan for families and communities. Features: live PM2.5/PM10/NO₂/O₃ with NAQI or US AQI; 48-hour forecast with best and avoid windows; winter smog-trap risk; hour-by-hour low-emission routine; household guidance for infants, children, adults and older adults; interactive indoor air lab; ranked sustainable alternatives with quantified impact ranges and assumptions; community brief for societies and schools; tool-grounded chat; English and Hindi. Backend: FastAPI, deterministic engine, typed validation, caching, rate limiting, security headers. If Gemini is unavailable, built-in rules keep the app working.

## GenAI services used

Google Gemini (google-genai SDK, model id from GEMINI_MODEL) is used to write a structured plan narrative from verified facts, to phrase tool-grounded chat, and to support Hindi or English wording. Computed numbers are inserted server-side through [[fact:...]] and [[tool:...]] slots. Output is schema-checked, rejected if it names an unknown action or writes its own multi-digit number, and replaced by a rule narrative on failure. Inputs are screened for emergencies and prompt injection before any model call.
