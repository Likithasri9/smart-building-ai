
"""
AI-Based Occupancy-Aware Smart Building Energy Saving System

Python simulator for rooms 102–510.
Room 101 is exclusively connected through Wokwi ESP32.

Data flow:
Python Simulator -> FastAPI -> Preprocessing -> ML Prediction
-> Vacancy Controller -> Database -> Dashboard

Run:
    py scripts/simulate_pipeline.py
"""

import time
import random
import requests

from datetime import datetime, timezone


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_URL = "http://127.0.0.1:8000/api/sensors/readings"

INTERVAL = 30  # Seconds between batches

REQUEST_TIMEOUT = 10

# If your backend requires an API key, set it here.
API_KEY = None

# Example:
# API_KEY = "your-admin-or-api-key"


# --------------------------------------------------
# ROOM CONFIGURATION
# --------------------------------------------------

# Five floors, ten rooms per floor.
# Room 101 is excluded because Wokwi handles it.

ROOM_IDS = [
    room_id
    for floor in range(1, 6)
    for room_id in range(
        floor * 100 + 1,
        floor * 100 + 11
    )
    if room_id != 101
]


# --------------------------------------------------
# INITIAL OCCUPANCY STATES
# --------------------------------------------------

rng = random.Random()

occupancy_states = {
    room_id: rng.choice([True, False])
    for room_id in ROOM_IDS
}


# --------------------------------------------------
# SENSOR READING GENERATOR
# --------------------------------------------------

def generate_reading(room_id):

    occupied = occupancy_states[room_id]

    # Occasionally change the room's occupancy.
    if rng.random() < 0.08:
        occupied = not occupied
        occupancy_states[room_id] = occupied

    # Temperature
    if occupied:
        temperature = rng.uniform(24.0, 28.0)
    else:
        temperature = rng.uniform(20.0, 25.0)

    # Humidity
    humidity = rng.uniform(35.0, 65.0)

    # Light sensor
    if occupied:
        ldr_raw = rng.randint(900, 1800)
    else:
        ldr_raw = rng.randint(50, 400)

    # Gas sensor
    if occupied:
        gas_raw = rng.randint(900, 1800)
    else:
        gas_raw = rng.randint(50, 500)

    # PIR motion sensor
    pir = int(
        occupied and rng.random() < 0.75
    )

    return {
        "room_id": room_id,
        "source": "simulation",
        "temperature": round(temperature, 2),
        "humidity": round(humidity, 2),
        "ldr_raw": ldr_raw,
        "gas_raw": gas_raw,
        "pir": pir,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }


# --------------------------------------------------
# API REQUEST
# --------------------------------------------------

def send_reading(payload):

    headers = {
        "accept": "application/json",
        "Content-Type": "application/json"
    }

    if API_KEY:
        headers["x-api-key"] = API_KEY

    try:

        response = requests.post(
            API_URL,
            json=payload,
            headers=headers,
            timeout=REQUEST_TIMEOUT
        )

        if response.status_code == 201:

            result = response.json()

            print(
                f"Room {payload['room_id']} | "
                f"SUCCESS | "
                f"Occupied: {result.get('occupied')} | "
                f"Confidence: {result.get('confidence')} | "
                f"Light: {result.get('light')} | "
                f"HVAC: {result.get('hvac')}"
            )

            return True

        else:

            print(
                f"Room {payload['room_id']} | "
                f"HTTP ERROR: {response.status_code} | "
                f"{response.text}"
            )

            return False

    except requests.exceptions.RequestException as error:

        print(
            f"Room {payload['room_id']} | "
            f"CONNECTION ERROR: {error}"
        )

        return False

    except ValueError as error:

        print(
            f"Room {payload['room_id']} | "
            f"INVALID RESPONSE: {error}"
        )

        return False


# --------------------------------------------------
# MAIN SIMULATION
# --------------------------------------------------

def main():

    print("\n" + "=" * 65)

    print("   SMART BUILDING AI - PYTHON ROOM SIMULATOR")

    print("=" * 65)

    print(f"API Endpoint : {API_URL}")

    print(f"Total Rooms  : {len(ROOM_IDS)}")

    print("Room 101     : Wokwi ESP32")

    print("Rooms 102-510: Python Simulation")

    print(f"Interval     : {INTERVAL} seconds")

    print("=" * 65)

    print("\nStarting simulation...\n")

    while True:

        successful = 0
        failed = 0

        print("\nStarting new reading batch")
        print("-" * 65)

        for room_id in ROOM_IDS:

            payload = generate_reading(room_id)

            if send_reading(payload):
                successful += 1
            else:
                failed += 1

        print("-" * 65)

        print(
            f"Batch completed | "
            f"Successful: {successful} | "
            f"Failed: {failed} | "
            f"Total: {len(ROOM_IDS)}"
        )

        print(
            f"Next batch in {INTERVAL} seconds..."
        )

        time.sleep(INTERVAL)


# --------------------------------------------------
# PROGRAM ENTRY
# --------------------------------------------------

if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:

        print("\n\nPython simulator stopped.")

        print("Wokwi Room 101 connection is unaffected.")
