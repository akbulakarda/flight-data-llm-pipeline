import os
import sys
import tempfile
import json
import requests
import subprocess
from openai import OpenAI

# Environment Variables

OPEN_SKY_URL = "https://opensky-network.org/api/states/all"

# OpenAI models
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
AERO_API_KEY = os.getenv("AERO_API_KEY")

def play_tts_mac(client: OpenAI, text: str):
    audio = client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice="alloy",
        input=text
    )

    # write to a temporary file, play it, then delete it
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        tmp_path = f.name
        f.write(audio.read())

    try:
        subprocess.run(["afplay", tmp_path], check=False)
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


def parse_state_to_dict(state):
    def safe(i):
        return state[i] if i < len(state) else None

    return {
        "icao24": safe(0),
        "callsign": safe(1).strip() if safe(1) else None,
        "origin_country": safe(2),

        "longitude": safe(5),
        "latitude": safe(6),
    }


def get_flight_info(latitude: str, longitude: str):
    lat = float(latitude)
    lon = float(longitude)

    delta = 1

    params = {
        "lamin": lat - delta,
        "lamax": lat + delta,
        "lomin": lon - delta,
        "lomax": lon + delta
    }


    response = requests.get(
        OPEN_SKY_URL,
        params=params,
        timeout=20
    )

    if response.status_code != 200:
        raise RuntimeError(f"OpenSky error {response.status_code}: {response.text}")
    
    data = response.json()
    return data


def get_flight_details_aeroapi(callsign: str):
    ident = callsign.strip()

    url = f"https://aeroapi.flightaware.com/aeroapi/flights/{ident}"

    headers = {
        "x-apikey" : AERO_API_KEY
    }

    params = {
        "ident_type" : "designator",
        "max_pages" : 1
    }

    response = requests.get(url, headers=headers, params=params, timeout=20)

    if response.status_code != 200:
        raise RuntimeError(
            f"AeroAPI error {response.status_code}: {response.text}"
        )
    
    return response.json()



def describe_flight_llm(client: OpenAI, flight: dict) -> str:
    prompt = (
        "You are an aviation narrator.\n\n"
        "Task:\n"
        "Write exactly ONE short, natural paragraph describing the aircraft shown in the data.\n"
        "The tone should be calm, clear, and informative, as if explaining a plane overhead to a curious observer who wants to know the details of the plane above.\n\n"
        "Rules:\n"
        "- Start the paragraph with: Hello Arda.\n"
        "- Use ONLY the information explicitly present in the JSON.\n"
        "- You MAY expand known airline codes (IATA or ICAO) into their commonly used airline names.\n"
        "- Do NOT guess or invent origin, destination, timing, or aircraft details.\n"
        "- Do NOT use bullet points, labels, headings, or line breaks.\n"
        "- If you see Int'l, it means International"
        "- Keep the paragraph concise, fluent, and human sounding.\n\n"
        "- Finally wish a pleasant day.\n"
        "Data:\n"
        f"{json.dumps(flight, ensure_ascii=False)}"
    )

    response = client.responses.create(
        model="gpt-5-mini",
        input=prompt,
    )

    return response.output_text.strip()



def pick_best_flight(flights):
    if not flights:
        print("a")
        return None
    
    enroute = [f for f in flights if isinstance(f.get("status"), str) and "En Route" in f["status"]]

    if enroute:
        return enroute[0]

   
    in_progress = [f for f in flights if isinstance(f.get("progress_percent"), int) and 0 < f["progress_percent"] < 100]
    if in_progress:
        return max(in_progress, key=lambda f: f.get("progress_percent", 0))

    return flights[0]




def extract_fields(aero_json):
    best = pick_best_flight(aero_json.get("flights", []))
    if not best:
        return {}
    
    origin = best.get("origin") or {}
    dest = best.get("destination") or {}

    return {
        "aircraft": best.get("aircraft_type"),
        "airline": best.get("operator_iata") or best.get("operator") or best.get("operator_icao"),
        "flight_number": best.get("ident_iata") or best.get("ident") or best.get("flight_number"),
        "origin_airport": origin.get("name") or origin.get("code_icao") or origin.get("code"),
        "destination_airport": dest.get("name") or dest.get("code_icao") or dest.get("code"),
    }

            
def flight_details(latitude: str, longitude: str, tts: bool):
    flight_info = get_flight_info(latitude, longitude)
    states = flight_info.get("states")
    
    if not states:
        print("No flights found in this area.")
        return 
    
    first_state = states[0]
    flight_dict = parse_state_to_dict(first_state)

    callsign = flight_dict.get("callsign")

    if not callsign:
        print("No callsign available from OpenSky, cannot query AeroAPI.")
        return

    aero_data = get_flight_details_aeroapi(callsign)

    aero_fields = extract_fields(aero_data)

    if not aero_fields:
        print("AeroAPI returned no matching flights for this callsign")
        return

    openai_key = OPENAI_API_KEY
    
    if not openai_key:
        raise RuntimeError("Missing OPENAI_API_KEY env var")
    
    client = OpenAI(api_key=openai_key)

    paragraph = describe_flight_llm(client, aero_fields)

    if not paragraph:
        print("LLM returned empty text.")
        return 
    
    if tts:
        play_tts_mac(client, paragraph)
        print(paragraph)
    else:
        print(paragraph)


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 flight_llm.py <latitude> <longitude> [tts]")
        sys.exit(1)

    latitude = sys.argv[1]
    longitude = sys.argv[2]
    tts = len(sys.argv) >= 4 and sys.argv[3].lower() == "tts"

    flight_details(latitude, longitude, tts)


if __name__ == '__main__':
    main()