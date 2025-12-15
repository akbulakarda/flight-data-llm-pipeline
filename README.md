# Flight Data LLM Pipeline

This project is a Python script that retrieves live aircraft data from public and commercial aviation APIs, enriches the raw flight state with additional metadata, and generates a short natural language description using a Large Language Model. The script optionally converts the generated text into speech on macOS.

## Overview

The pipeline combines three main components:

- OpenSky Network API for retrieving live aircraft state vectors in a geographic area

- FlightAware AeroAPI for enriching a flight using its callsign

- OpenAI API for generating a concise, human readable description of the flight

Each step is executed sequentially, transforming raw, machine oriented data into a structured and readable output.

## Data Sources

**OpenSky Network API**

The OpenSky Network provides real time aircraft surveillance data collected from ADS-B transponders.
In this project, the states/all endpoint is used to retrieve aircraft currently flying within a bounding box defined by latitude and longitude.

The response contains a list of state vectors, including:

ICAO aircraft identifier

Callsign (if available)

Origin country

Geographic coordinates

Only a subset of the available fields is extracted to keep the pipeline focused and robust.

**FlightAware AeroAPI**

FlightAware AeroAPI is used to enrich the flight information obtained from OpenSky.
Once a callsign is available, the script queries AeroAPI to retrieve additional flight metadata, such as:

Airline or operator

Aircraft type

Flight number

Origin and destination airports

**LLM Based Summarization**

After the flight data is structured, it is passed to a Large Language Model via the OpenAI API.
The model receives only the extracted and normalized fields and is instructed to generate a single short paragraph describing the aircraft in a calm and informative tone.

Strict prompting rules are applied to ensure that:

- No information is invented

- Only fields present in the data are used

- The output remains concise and natural

**Text to Speech (Optional)**

On macOS, the generated description can be converted to speech using OpenAI’s text to speech API.
The audio is written to a temporary file, played using the native afplay command, and then removed.

This feature is optional and controlled via a command line flag.

## Requirements

- Python 3.10 or newer

- Internet access to external APIs

```bash
pip install -r requirements.txt
```

## Environment Variables

```bash
export OPENAI_API_KEY="your_openai_api_key"
export AERO_API_KEY="your_flightaware_aeroapi_key"
```

## Usage

Run the script by providing a latitude and longitude:

```bash
python3 flight_llm.py <latitude> <longitude>
```

Enable text to speech output:
```bash
python3 flight_llm.py <latitude> <longitude> tts
```

## Final Note on API Access

This project does not include any API credentials.

To run the script, users must obtain their own API keys from the respective service providers and set them as environment variables:

- OpenAI API key for LLM and text to speech functionality

- FlightAware AeroAPI key for enriched flight metadata

Access to the OpenSky Network API is public and does not require authentication for basic usage.
