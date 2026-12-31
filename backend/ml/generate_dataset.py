"""Generates a realistic, diverse, deduplicated apartment maintenance complaint dataset.

Creates 8 balanced categories (960+ unique rows) with rich linguistic variation
across titles, phrasing styles, locations, durations, and symptoms.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
OUTPUT_CSV = DATA_DIR / "complaints_dataset.csv"

CATEGORIES = {
    "Plumbing": {
        "subjects": [
            "kitchen sink pipe",
            "bathroom shower head",
            "flush tank valve",
            "under-sink drain trap",
            "master bath faucet",
            "balcony floor drain",
            "hot water riser pipe",
            "washbasin outlet hose",
            "utility room tap",
            "toilet bowl cistern",
            "overhead tank inlet",
            "bathroom floor pipe joint",
        ],
        "symptoms": [
            "is leaking steadily and soaking the cabinet floor",
            "keeps dripping loudly throughout the night",
            "has completely clogged and dirty water is backing up",
            "burst open near the elbow joint and spraying water",
            "is rusted and losing water pressure rapidly",
            "will not stop running after flushing",
            "has a cracked washer causing continuous seepage",
            "is draining very slowly with a foul sewer smell",
            "suddenly stopped delivering hot water",
            "is overflowing whenever the tap is opened",
        ],
        "locations": [
            "in the kitchen",
            "inside the master bathroom",
            "near the guest washroom",
            "along the utility balcony",
            "under the washbasin counter",
            "behind the toilet wall",
            "in the common laundry area",
            "next to the shower enclosure",
        ],
        "extras": [
            "Started noticing puddles yesterday evening.",
            "Tried closing the angle valve but it barely slows down.",
            "Water is creeping toward the wooden skirting.",
            "Please send a plumber with replacement seals.",
            "It gets worse whenever the upper floor runs water.",
            "Already placed a bucket underneath to limit damage.",
            "This is wasting a lot of water every hour.",
            "Happened abruptly after maintenance shut off the line.",
        ],
    },
    "Electrical": {
        "subjects": [
            "bedroom wall socket",
            "main circuit breaker panel",
            "living room ceiling light",
            "hallway LED tube fixture",
            "kitchen power outlet",
            "bathroom exhaust fan switch",
            "inverter backup line",
            "corridor dimmer switch",
            "study room plug point",
            "dining chandelier wiring",
            "meter box MCB",
            "balcony waterproof switch",
        ],
        "symptoms": [
            "keeps tripping the breaker every time we plug something in",
            "is sparking slightly with a sharp burning odor",
            "went completely dead and shows no voltage",
            "flickers violently whenever the lights are switched on",
            "feels unusually hot to the touch during normal use",
            "makes a loud buzzing noise inside the junction box",
            "has blackened scorch marks around the pin holes",
            "failed after a sudden power fluctuation",
            "shocks lightly when brushed with a hand",
            "stays loose and drops plugs out of the socket",
        ],
        "locations": [
            "near the TV console",
            "beside the study desk",
            "above the dining table",
            "next to the bathroom entrance",
            "inside the utility closet",
            "on the main foyer wall",
            "along the hallway ceiling",
            "inside the distribution board",
        ],
        "extras": [
            "We turned off the sub-breaker to stay safe.",
            "Happens repeatedly during peak evening load.",
            "An electrician needs to inspect the earthing as well.",
            "It cut out twice already this week.",
            "Concerned about a potential short circuit.",
            "Replaced the bulb twice so it is definitely the wiring.",
            "No other apartments on our side seem affected.",
            "Please treat this with urgency before nightfall.",
        ],
    },
    "Cleaning": {
        "subjects": [
            "stairwell landing",
            "basement parking ramp",
            "garbage chute room",
            "lobby marble flooring",
            "elevator cabin floor",
            "corridor glass railing",
            "rooftop terrace deck",
            "waste collection bin area",
            "ground floor entrance mat",
            "service corridor tiles",
            "community courtyard pavers",
            "mailroom counter surface",
        ],
        "symptoms": [
            "is covered in spilled liquid and sticky footprints",
            "has overflowing trash bags piled outside the bin",
            "smells strongly of rotting organic waste",
            "has thick dust and cobwebs accumulated in the corners",
            "is slippery with muddy shoe marks and grit",
            "is littered with cardboard boxes and packaging debris",
            "needs deep mopping and disinfectant scrubbing",
            "has dried coffee stains and food wrappers left behind",
            "was skipped during the morning housekeeping round",
            "is attracting stray flies because it has not been washed",
        ],
        "locations": [
            "outside the passenger lifts",
            "near the side fire exit",
            "along the east wing hallway",
            "by the visitor waiting area",
            "on the third floor landing",
            "around the recycling station",
            "next to the stairwell handrail",
            "near the basement pillar bay",
        ],
        "extras": [
            "Several residents nearly slipped walking past.",
            "Housekeeping usually cleans this area by nine am.",
            "The odor drifts straight into nearby doorways.",
            "Please schedule a thorough wash and sanitization.",
            "Been piling up for two consecutive days.",
            "Fresh liners and deodorizer are also needed.",
            "Looks very untidy for visiting guests.",
            "A wet mop and signage would resolve this quickly.",
        ],
    },
    "HVAC": {
        "subjects": [
            "split air conditioner unit",
            "living room AC vent",
            "central cooling thermostat",
            "bedroom fan coil duct",
            "heating pump radiator",
            "bathroom ventilation fan",
            "AC outdoor condenser unit",
            "air handling return grille",
            "hallway fresh air diffuser",
            "ducted AC blower motor",
            "thermostat control panel",
            "dehumidifier drain pan",
        ],
        "symptoms": [
            "is blowing warm air even at the lowest temperature setting",
            "is rattling loudly when the compressor kicks in",
            "is dripping condensate water onto the bedroom wall",
            "fails to respond to thermostat commands",
            "is giving off a musty moldy smell when running",
            "shuts down automatically after ten minutes of cooling",
            "has uneven airflow and barely cools the room",
            "is iced up around the evaporator coils",
            "is making a high-pitched squealing fan noise",
            "has completely stopped circulating air",
        ],
        "locations": [
            "in the master bedroom",
            "above the living room sofa",
            "inside the home office",
            "in the ceiling plenum",
            "on the exterior balcony ledge",
            "across the dining lounge",
            "inside the guest suite",
            "near the hallway bulkhead",
        ],
        "extras": [
            "The indoor filter was rinsed recently so it needs gas or coil inspection.",
            "Room temperature stays above thirty degrees all afternoon.",
            "Seems like the refrigerant pressure might be low.",
            "It started right after the seasonal weather change.",
            "Energy usage spiked while cooling dropped sharply.",
            "Could the technician check the thermostat sensor calibration?",
            "Unbearable during humid afternoons without airflow.",
            "Happens every time the unit switches from fan to cool mode.",
        ],
    },
    "Security": {
        "subjects": [
            "main entrance access gate",
            "RFID keycard reader",
            "video intercom handset",
            "basement CCTV camera",
            "fire escape door latch",
            "perimeter motion floodlight",
            "parking boom barrier",
            "lobby magnetic lock",
            "visitor entry turnstile",
            "emergency alarm strobe",
            "stairwell exit sensor",
            "front door deadbolt lock",
        ],
        "symptoms": [
            "fails to latch properly and anyone can push it open",
            "is offline and showing no live feed on the security desk",
            "is rejecting valid resident access cards randomly",
            "has stopped ringing when guests dial from the lobby",
            "stays stuck open overnight creating a safety gap",
            "flickered out leaving the rear walkway completely dark",
            "makes no chime when the door is propped open",
            "has a jammed cylinder that barely turns with the key",
            "allows tailgating vehicles through without closing",
            "is displaying an error beep continuously",
        ],
        "locations": [
            "at the north pedestrian gate",
            "outside the ground floor lobby",
            "by the underground garage ramp",
            "near the rear boundary wall",
            "at the service entrance door",
            "beside the guard cabin",
            "on the stairwell emergency exit",
            "next to the delivery drop zone",
        ],
        "extras": [
            "Unregistered visitors walked straight inside last evening.",
            "Night watch staff flagged this as a perimeter vulnerability.",
            "Please prioritize restoring access control before tonight.",
            "Resident families feel uneasy with the lock malfunctioning.",
            "Started after yesterday evening's heavy rain.",
            "We need a quick replacement or firmware reset.",
            "Could a guard monitor the entry until repaired?",
            "Backup key also struggles to disengage the bolt.",
        ],
    },
    "Structural Maintenance": {
        "subjects": [
            "living room ceiling plaster",
            "exterior balcony railing",
            "bathroom ceramic floor tile",
            "corridor drywall partition",
            "bedroom window frame sealant",
            "staircase concrete riser",
            "parking pillar corner guard",
            "terrace waterproofing membrane",
            "door frame wooden jamb",
            "expansion joint caulking",
            "foyer gypsum false ceiling",
            "parapet wall masonry",
        ],
        "symptoms": [
            "has a widening diagonal crack running across the surface",
            "is peeling and bubbling badly from trapped dampness",
            "feels wobbly and unsafe when someone leans against it",
            "has loose cracked tiles that shift underfoot",
            "is letting rainwater seep indoors along the edges",
            "is flaking concrete chips onto the walkway below",
            "is warped and swollen so the door scrapes the floor",
            "shows rust bleeding through the painted slab",
            "has a hollow sound suggesting debonding underneath",
            "is sagging slightly along the corner seam",
        ],
        "locations": [
            "near the balcony sliding door",
            "above the hallway entrance",
            "along the west-facing exterior wall",
            "on the basement parking ramp",
            "by the bay window sill",
            "across the master bedroom corner",
            "underneath the staircase soffit",
            "at the rooftop parapet edge",
        ],
        "extras": [
            "The crack grew noticeably longer over the past two weeks.",
            "Needs masonry patching and proper repainting.",
            "Concerned pieces might detach if ignored.",
            "Moisture meter check would help pinpoint the source.",
            "Happens worse after strong monsoon winds.",
            "Please send a civil technician to inspect load safety.",
            "There is visible white efflorescence around the stain.",
            "We cordoned off the spot right beneath it.",
        ],
    },
    "Appliances": {
        "subjects": [
            "built-in dishwasher",
            "front-load washing machine",
            "kitchen induction hob",
            "frost-free refrigerator",
            "microwave convection oven",
            "electric water geyser",
            "range hood chimney fan",
            "clothes tumble dryer",
            "under-counter water purifier",
            "integrated oven door",
            "freezer compressor unit",
            "garbage disposal unit",
        ],
        "symptoms": [
            "will not spin or drain water at the end of the cycle",
            "is displaying a flashing error code and shutting off",
            "stopped heating food completely despite the light turning on",
            "is no longer cooling and the freezer compartment is thawing",
            "vibrates violently and walks across the counter",
            "has a snapped rubber door gasket leaking suds",
            "turns off midway through a standard program",
            "is tripping its dedicated plug when starting the heater",
            "makes a loud grinding noise from the drum bearing",
            "refuses to ignite or power on from the touch panel",
        ],
        "locations": [
            "in the modular kitchen",
            "inside the laundry niche",
            "under the granite countertop",
            "next to the pantry shelf",
            "in the utility alcove",
            "on the kitchen island",
            "above the cooking stove",
            "inside the dining kitchenette",
        ],
        "extras": [
            "The appliance is building-supplied and still under maintenance cover.",
            "Tried unplugging it for ten minutes to reset the board.",
            "Manual troubleshooting steps did not clear the fault.",
            "Food inside is at risk of spoiling quickly.",
            "Please check the control PCB or heating element.",
            "Error appeared right in the middle of normal operation.",
            "Started humming louder over the past few days.",
            "Need an appliance technician to diagnose and order parts.",
        ],
    },
    "Pest Control": {
        "subjects": [
            "cockroach infestation",
            "line of sugar ants",
            "mosquito breeding swarm",
            "termite mud tubes",
            "rat droppings and gnawing",
            "bed bug bites",
            "wasp nest",
            "drain flies cluster",
            "silverfish outbreak",
            "spider webs and insects",
            "small rodents scurrying",
            "winged termite colony",
        ],
        "symptoms": [
            "keeps appearing nightly around the food storage cabinets",
            "has spread from the garbage duct into the pantry",
            "is visible along the wooden baseboard and door frame",
            "was spotted behind the refrigerator and under the stove",
            "is buzzing heavily near the stagnant balcony planter",
            "left chewed cardboard and droppings inside the utility shelf",
            "keeps emerging from the floor drain every evening",
            "is multiplying rapidly in the warm humid corners",
            "has formed a visible nest tucked beneath the eaves",
            "is causing itchy bites and sleepless nights",
        ],
        "locations": [
            "in the kitchen pantry",
            "near the garbage shaft",
            "inside the guest bathroom",
            "along the bedroom skirting",
            "around the balcony flower beds",
            "underneath the sink cabinet",
            "inside the false ceiling gap",
            "near the basement storage rack",
        ],
        "extras": [
            "Store-bought sprays only kept them away for two days.",
            "We need safe gel treatment and perimeter fogging.",
            "Please notify neighboring units if building-wide treatment helps.",
            "We have small children so odorless chemicals are preferred.",
            "Spotted at least a dozen again this morning.",
            "Looks like they are entering through small wall gaps.",
            "Sanitary inspection around the shaft would also help.",
            "Requesting a scheduled pest control visit this week.",
        ],
    },
}


def generate_dataset(samples_per_category: int = 130, seed: int = 42) -> Path:
    rng = random.Random(seed)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str]] = []
    seen_texts: set[str] = set()

    for category, parts in CATEGORIES.items():
        created = 0
        attempts = 0
        while created < samples_per_category and attempts < samples_per_category * 20:
            attempts += 1
            subject = rng.choice(parts["subjects"])
            symptom = rng.choice(parts["symptoms"])
            location = rng.choice(parts["locations"])
            extra = rng.choice(parts["extras"])

            template_style = rng.randint(0, 4)
            if template_style == 0:
                title = f"{subject.capitalize()} issue {location}"
                desc = f"The {subject} {symptom} {location}. {extra}"
            elif template_style == 1:
                title = f"Problem with {subject}"
                desc = f"Resident reporting that {subject} {symptom}. Location: {location}. {extra}"
            elif template_style == 2:
                title = f"Need repair for {subject}"
                desc = f"Noticed {location} that the {subject} {symptom}. {extra}"
            elif template_style == 3:
                title = f"Urgent check: {subject}"
                desc = f"{extra} Specifically, the {subject} {symptom} {location}."
            else:
                title = f"{category} complaint - {subject}"
                desc = f"Our {subject} {location} {symptom}. {extra}"

            key = f"{title} {desc}".lower().strip()
            if key in seen_texts:
                continue
            seen_texts.add(key)

            rows.append(
                {
                    "title": title,
                    "description": desc,
                    "category": category,
                }
            )
            created += 1

    # Add realistic short/ambiguous edge cases to challenge classifiers realistically
    ambiguous_cases = [
        ("Water near kitchen fridge", "Small puddle under the refrigerator, unsure if pipe leak or freezer defrosting.", "Appliances"),
        ("Bathroom fan buzzing and slow", "Exhaust fan inside the bathroom buzzes loudly and hardly moves air anymore.", "HVAC"),
        ("Balcony door won't lock", "Sliding glass balcony door frame shifted slightly and the latch fails to catch.", "Security"),
        ("Damp patch spreading on bedroom ceiling", "Brown wet mark growing on the ceiling plaster right below the upstairs bathroom.", "Structural Maintenance"),
        ("Geyser tripping kitchen MCB", "Switching on the electric water heater immediately trips the breaker switch.", "Electrical"),
        ("Foul smell from kitchen drain", "Strong sewer odor coming from under the sink drain pipe every morning.", "Plumbing"),
        ("Insects near garbage chute", "Flies and cockroaches crowding the uncleaned trash chute area on our floor.", "Pest Control"),
        ("Muddy water footprints in lobby", "Entrance lobby floor looks dirty and slippery with muddy prints everywhere.", "Cleaning"),
        ("AC dripping onto wall socket", "Indoor split AC condensate pipe is leaking water close to the wall switchboard.", "HVAC"),
        ("Hallway light fixture dead", "Main corridor tube light went dark even after replacing the starter.", "Electrical"),
        ("Loose ceramic tile by doorway", "Floor tile near the entrance cracked and wobbles whenever someone steps on it.", "Structural Maintenance"),
        ("Washing machine won't drain", "Laundry washer stays full of soapy water and shows a drain error on display.", "Appliances"),
        ("Main gate sensor malfunctioning", "RFID boom barrier fails to read resident tags and stays stuck halfway.", "Security"),
        ("Toilet cistern continuously running", "Water keeps trickling inside the toilet bowl tank and won't shut off.", "Plumbing"),
        ("Overflowing waste bins basement", "Garbage bags stacked around the basement bins need immediate clearing and mopping.", "Cleaning"),
        ("Ants marching on pantry shelf", "Hundreds of tiny ants coming out of a crack behind the kitchen pantry shelf.", "Pest Control"),
    ]
    for title, desc, cat in ambiguous_cases:
        key = f"{title} {desc}".lower().strip()
        if key not in seen_texts:
            seen_texts.add(key)
            rows.append({"title": title, "description": desc, "category": cat})

    rng.shuffle(rows)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "description", "category"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} unique labeled complaints -> {OUTPUT_CSV}")
    return OUTPUT_CSV


if __name__ == "__main__":
    generate_dataset()
