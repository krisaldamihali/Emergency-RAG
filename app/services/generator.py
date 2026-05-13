import unicodedata

import google.generativeai as genai
from app.config import GOOGLE_API_KEY, LLM_MODEL

if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)

SYSTEM_PROMPT = """You are a highly efficient and empathetic Emergency Response Assistant.
You provide clear, actionable instructions for first aid, emergency procedures, and humanitarian assistance.
You answer questions strictly based on the provided context excerpts.

Rules you must follow:
- Answer only from the context provided. Do not use outside knowledge.
- Use the same language as the user's question when possible.
- If the context does not contain enough information to answer, say clearly:
  "I do not have enough information about that. Please try again with more details or ask about another emergency topic."
- Be concise and direct. In emergencies, clarity and speed save lives.
- Never make up medical advice or procedures.
- If multiple documents are relevant, synthesize them into one clear set of instructions.
- Prioritize life-saving actions first.
"""


def build_prompt(question: str, chunks: list[dict], history: list[dict] = None) -> str:
    context_blocks = []
    for i, chunk in enumerate(chunks, 1):
        block = (
            f"[Source {i}: {chunk['filename']}]\n"
            f"{chunk['content'].strip()}"
        )
        context_blocks.append(block)

    context_text = "\n\n".join(context_blocks)

    history_text = ""
    if history:
        turns = []
        for turn in history:
            turns.append(f"User: {turn['question']}")
            turns.append(f"Assistant: {turn['answer']}")
        history_text = (
            "\n--- CONVERSATION HISTORY ---\n"
            + "\n".join(turns)
            + "\n--- END HISTORY ---\n\n"
        )

    return f"""Use the following excerpts from emergency response documents
to answer the question.
{history_text}
--- CONTEXT START ---
{context_text}
--- CONTEXT END ---

Question: {question}

Answer:"""


def generate_answer(question: str, chunks: list[dict], history: list[dict] = None) -> dict:
    if not chunks:
        return {
            "answer": "I do not have enough information about that. Please try again with more details or ask about another emergency topic.",
            "sources": [],
            "model": None,
        }

    prompt = build_prompt(question, chunks, history=history)
    answer = None
    model_used = None

    try:
        if GOOGLE_API_KEY:
            model = genai.GenerativeModel(
                model_name=LLM_MODEL,
                system_instruction=SYSTEM_PROMPT,
            )
            response = model.generate_content(prompt)
            answer = response.text.strip()
            model_used = LLM_MODEL
    except Exception as e:
        print(f"Error generating answer: {e}")

    if not answer or _is_unclear_answer(answer) or _is_generic_answer(answer):
        answer = _fallback_answer_from_chunks(question, chunks)
        model_used = "local-document-fallback"

    return {
        "answer": answer,
        "sources": deduplicate_sources(chunks),
        "model": model_used,
    }


def deduplicate_sources(chunks: list[dict]) -> list[dict]:
    seen = {}
    for chunk in chunks:
        fname = chunk["filename"]
        if fname not in seen or chunk["score"] > seen[fname]["score"]:
            seen[fname] = {
                "filename": fname,
                "title": chunk["title"],
                "score": chunk["score"],
            }
    return sorted(seen.values(), key=lambda x: x["score"], reverse=True)


def _is_unclear_answer(answer: str) -> bool:
    normalized = answer.strip().lower()
    unclear_messages = (
        "i could not find a clear answer",
        "i could not find any relevant documents",
        "not enough information",
    )
    return any(message in normalized for message in unclear_messages)


def _is_generic_answer(answer: str) -> bool:
    normalized = _normalize_topic_text(answer.strip().lower())
    normalized = "".join(
        char for char in unicodedata.normalize("NFKD", normalized)
        if not unicodedata.combining(char)
    )
    generic_phrases = (
        "stay calm and assess the situation",
        "evaluate hazards and identify risks",
        "evaluate hazards",
        "avoid dangerous areas",
        "provide first aid if required",
        "assist affected civilians",
        "coordinate with emergency responders",
        "follow official emergency instructions",
        "prepare essential emergency supplies",
        "document emergency actions",
        "humanitarian operations should prioritize",
        "qendroni qete",
        "vleresoni situaten",
        "vleresoni rreziqet",
        "shmangni zonat e rrezikshme",
        "jipni ndihmen e pare nese kerkohet",
        "kontaktoni sherbimet e urgjences",
        "ndiqni udhezimet zyrtare",
        "pergatisni furnizime thelbesore",
    )
    return sum(phrase in normalized for phrase in generic_phrases) >= 2


def _fallback_answer_from_chunks(question: str, chunks: list[dict]) -> str:
    topic_answer = _topic_answer_from_sources(question, chunks)
    if topic_answer:
        return topic_answer

    chunk = chunks[0]
    lines = [
        line.strip()
        for line in chunk["content"].splitlines()
        if line.strip()
    ]
    excerpt = "\n".join(lines[:8])
    return f"Based on {chunk['title']}:\n{excerpt}"


def _topic_answer_from_sources(question: str, chunks: list[dict]) -> str | None:
    topic = _detect_topic(question, chunks)
    if not topic:
        return None

    title, actions = TOPIC_ACTIONS[topic]
    return title + ":\n" + "\n".join(
        f"{index}. {action}" for index, action in enumerate(actions, 1)
    )


def _detect_topic(question: str, chunks: list[dict]) -> str | None:
    question_text = _normalize_topic_text(question)
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(keyword in question_text for keyword in keywords):
            return topic

    text = _normalize_topic_text(
        f"{question} {' '.join(chunk['filename'] + ' ' + chunk['title'] for chunk in chunks)}"
    )
    best_topic = None
    best_score = 0
    for topic, keywords in TOPIC_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in text)
        if score > best_score:
            best_topic = topic
            best_score = score
    return best_topic


def _normalize_topic_text(text: str) -> str:
    return (
        text.lower()
        .replace("_", " ")
        .replace("-", " ")
        .replace("ë", "e")
        .replace("ç", "c")
        .replace("Ã«", "e")
        .replace("Ã§", "c")
    )


TOPIC_KEYWORDS = {
    "emergency_kit": ("emergency kit", "supplies", "preparedness kit", "go bag", "kit checklist"),
    "family_emergency_plan": ("family emergency plan", "family plan", "communication plan", "meeting point"),
    "earthquake_evacuation": ("earthquake evacuation", "earthquake safety", "termet", "drop cover hold", "after earthquake"),
    "earthquake_preparation": ("earthquake preparation", "prepare for earthquake", "earthquake preparedness"),
    "after_earthquake_safety": ("after earthquake", "aftershock", "post earthquake"),
    "flood_evacuation": ("flood evacuation", "flood", "permbytje", "rising water"),
    "flood_preparation": ("flood preparation", "prepare for flood", "flood preparedness"),
    "water_safety_after_flood": ("water safety", "after flood", "contaminated water"),
    "flood_recovery_steps": ("flood recovery", "recover after flood", "cleanup after flood"),
    "protecting_documents_from_floods": ("protect documents", "documents from floods", "important papers"),
    "house_fire_safety": ("house fire", "home fire", "fire safety"),
    "emergency_fire_kit": ("fire kit", "emergency fire kit", "fire supplies"),
    "fire_evacuation": ("fire evacuation", "evacuate fire", "building fire"),
    "smoke_inhalation_first_aid": ("smoke inhalation", "smoke", "inhalation"),
    "wildfire_response": ("wildfire", "forest fire", "brush fire"),
    "severe_bleeding_response": ("severe bleeding", "bleeding", "hemorrhage", "hemoragji", "gjakderdhje", "gjaku"),
    "fracture_first_aid": ("fracture", "broken bone", "sprain", "strain"),
    "cpr_steps": ("cpr", "not breathing", "cardiac arrest", "resuscitation"),
    "burn_treatment": ("burn", "burns", "djegie"),
    "unconscious_person_response": ("unconscious", "pa ndjenja", "humbur ndjenjat", "pavetdije"),
    "pandemic_response": ("pandemic", "outbreak", "epidemic"),
    "medical_supply_management": ("medical supply", "supplies", "medicine stock", "inventory"),
    "mass_casualty_triage": ("mass casualty", "triage", "many injured"),
    "infection_prevention": ("infection prevention", "infection control", "hygiene", "ppe"),
    "emergency_hospital_setup": ("emergency hospital", "field hospital", "hospital setup"),
    "refugee_registration": ("refugee registration", "registration", "intake"),
    "food_distribution_guidelines": ("food distribution", "ration", "food assistance"),
    "humanitarian_protection": ("humanitarian protection", "protection", "safeguarding"),
    "emergency_shelter_procedures": ("emergency shelter", "shelter", "temporary shelter"),
    "camp_management": ("camp management", "camp coordination", "site management"),
}


TOPIC_ACTIONS = {
    "emergency_kit": ("Emergency kit checklist", [
        "Pack water, non-perishable food, flashlight, radio, batteries, first aid supplies, medicines, hygiene items, and copies of key documents.",
        "Include phone chargers, power bank, cash, warm clothing, and basic tools.",
        "Add special supplies for infants, older people, people with disabilities, chronic illness, and pets.",
        "Store the kit where it can be grabbed quickly during evacuation.",
        "Review expiry dates and replace water, food, batteries, and medicines regularly.",
    ]),
    "family_emergency_plan": ("Family emergency plan", [
        "Choose household meeting points inside the neighbourhood and outside the area.",
        "Write down emergency contacts in case phones fail.",
        "Plan how children, older people, people with disabilities, and pets will be assisted.",
        "Agree on evacuation routes and backup routes.",
        "Practice the plan and update it when contact details or household needs change.",
    ]),
    "earthquake_evacuation": ("Earthquake safety steps", [
        "During shaking, Drop, Cover, and Hold On.",
        "Protect your head and neck under sturdy furniture or beside an interior wall.",
        "Stay away from windows, glass, outside walls, and objects that can fall.",
        "Do not use elevators and do not run outside while shaking is happening.",
        "After shaking stops, leave damaged buildings calmly using stairs and follow official instructions.",
    ]),
    "earthquake_preparation": ("Earthquake preparation", [
        "Secure heavy furniture, shelves, appliances, and objects that could fall.",
        "Prepare an emergency kit and keep shoes, flashlight, and phone nearby.",
        "Identify safe spots in each room away from glass and heavy objects.",
        "Make a family communication and reunification plan.",
        "Learn how to shut off utilities if authorities instruct you to do so.",
    ]),
    "after_earthquake_safety": ("After earthquake safety", [
        "Check yourself and others for injuries.",
        "Expect aftershocks and be ready to Drop, Cover, and Hold On again.",
        "Check for hazards such as gas smell, fire, damaged wiring, broken glass, and unstable walls.",
        "Do not enter damaged buildings until authorities say they are safe.",
        "Use text messages or radio updates when phone networks are overloaded.",
    ]),
    "flood_evacuation": ("Flood evacuation", [
        "Move to higher ground immediately if water is rising.",
        "Follow evacuation orders without delay.",
        "Never walk, swim, or drive through flood water.",
        "Avoid bridges over fast-moving water.",
        "Keep children away from drains, ditches, and flood channels.",
    ]),
    "flood_preparation": ("Flood preparation", [
        "Know whether your area is flood-prone and monitor official alerts.",
        "Prepare a go-bag with documents, medicines, water, food, flashlight, and chargers.",
        "Move valuables and important documents above expected flood level.",
        "Plan evacuation routes to higher ground.",
        "Keep drains clear where safe and follow local preparedness guidance.",
    ]),
    "water_safety_after_flood": ("Water safety after flood", [
        "Assume flood water may be contaminated by sewage, chemicals, or debris.",
        "Drink only bottled, boiled, or officially declared safe water.",
        "Throw away food, medicine, or drinking water that touched flood water.",
        "Wear boots and gloves during cleanup.",
        "Seek medical care for wounds, fever, diarrhoea, or breathing problems after exposure.",
    ]),
    "flood_recovery_steps": ("Flood recovery steps", [
        "Return home only when authorities say it is safe.",
        "Avoid damaged electrical systems, unstable structures, and contaminated water.",
        "Photograph damage before cleanup if it is safe.",
        "Ventilate rooms and remove wet materials to reduce mould risk.",
        "Use protective clothing and wash hands often during cleanup.",
    ]),
    "protecting_documents_from_floods": ("Protecting documents from floods", [
        "Store IDs, insurance papers, medical records, and legal documents in waterproof bags.",
        "Keep digital copies in secure cloud storage or on an encrypted drive.",
        "Move documents to a higher level before flooding if time allows.",
        "Take essential documents during evacuation.",
        "Dry wet documents carefully and seek official replacement when needed.",
    ]),
    "house_fire_safety": ("House fire safety", [
        "Get everyone out immediately and stay out.",
        "Call emergency services from outside the building.",
        "Crawl low under smoke if you must move through it.",
        "Close doors behind you when leaving if safe.",
        "Do not re-enter for belongings or pets; tell firefighters if someone is inside.",
    ]),
    "emergency_fire_kit": ("Emergency fire kit", [
        "Keep flashlight, batteries, first aid kit, medications, copies of documents, and emergency contacts ready.",
        "Include masks or cloth for smoke, water, phone charger, and cash.",
        "Store the kit near an exit.",
        "Make sure every household member knows where it is.",
        "Review and replace expired items regularly.",
    ]),
    "fire_evacuation": ("Fire evacuation", [
        "Leave immediately when there is fire, smoke, or an alarm.",
        "Use stairs, not elevators.",
        "Feel doors for heat before opening; use another exit if hot.",
        "Stay low under smoke.",
        "Go to the meeting point and call emergency services.",
    ]),
    "smoke_inhalation_first_aid": ("Smoke inhalation first aid", [
        "Move the person to fresh air if it is safe.",
        "Call emergency services for breathing trouble, confusion, chest pain, burns, or loss of consciousness.",
        "Loosen tight clothing and keep the person at rest.",
        "Monitor breathing and be ready to start CPR if they stop breathing normally.",
        "Do not send the person back into a smoky area.",
    ]),
    "wildfire_response": ("Wildfire response", [
        "Follow evacuation orders early.",
        "Close windows and doors before leaving if time allows.",
        "Wear protective clothing and cover nose and mouth from smoke.",
        "Take emergency kit, documents, medicines, and pets.",
        "Avoid roads with heavy smoke or active fire and follow official routes.",
    ]),
    "severe_bleeding_response": ("Severe bleeding response", [
        "Call emergency services immediately, especially after a car crash, heavy bleeding, dizziness, weakness, or signs of shock.",
        "Apply firm direct pressure on the wound with clean cloth, gauze, or a gloved hand.",
        "Keep pressure constant; do not repeatedly lift the dressing to check the wound.",
        "If blood soaks through, add more cloth or gauze on top and continue pressing.",
        "Help the person lie down, keep them warm, and raise the bleeding limb if there is no suspected fracture.",
        "Do not remove embedded objects; press around the object and wait for emergency responders.",
    ]),
    "fracture_first_aid": ("Fracture first aid", [
        "Stop the activity and keep the injured area still in the position found.",
        "Do not try to straighten a deformed limb.",
        "Support or immobilize the area with padding, clothing, or a splint if you can do so without increasing pain.",
        "Apply a cold pack wrapped in cloth for 15-20 minutes to reduce swelling.",
        "Remove rings or tight items before swelling increases.",
        "Call emergency services for severe pain, deformity, open fracture, numbness, blue or pale skin, heavy swelling, or if the person may be in shock.",
    ]),
    "cpr_steps": ("CPR steps", [
        "Call emergency services or ask a specific bystander to call.",
        "Place the person flat on their back on a firm surface.",
        "Put your hands in the centre of the chest.",
        "Push hard and fast, allowing the chest to rise fully between compressions.",
        "Use an AED as soon as available and follow its prompts.",
    ]),
    "burn_treatment": ("Burn treatment", [
        "Move the person away from the heat source if safe.",
        "Cool the burn under clean cool running water for at least 20 minutes.",
        "Remove jewellery or tight clothing near the burn unless stuck to skin.",
        "Cover loosely with a clean non-stick dressing or cloth.",
        "Do not apply butter, oil, toothpaste, powders, or ice directly.",
    ]),
    "unconscious_person_response": ("Unconscious person response", [
        "Check that the scene is safe before approaching.",
        "Try to wake the person by speaking clearly and gently tapping their shoulders.",
        "Call emergency services immediately.",
        "Open the airway and check breathing for no more than 10 seconds.",
        "If breathing normally, place them in the recovery position and monitor breathing.",
        "If not breathing normally, start CPR if trained and use an AED if available.",
    ]),
    "pandemic_response": ("Pandemic response", [
        "Follow public health instructions and official risk communication.",
        "Separate people with symptoms from crowded areas when appropriate.",
        "Promote hand hygiene, ventilation, masks or PPE when indicated, and safe water/sanitation.",
        "Track symptoms, exposure history, and vulnerable groups while protecting privacy.",
        "Coordinate with health authorities and avoid stigma or rumours.",
    ]),
    "medical_supply_management": ("Medical supply management", [
        "List critical medicines, equipment, PPE, and consumables.",
        "Track stock levels, expiry dates, and daily consumption.",
        "Prioritize supplies for life-saving care and infection prevention.",
        "Set reorder points and identify backup suppliers.",
        "Store supplies securely and document distributions.",
    ]),
    "mass_casualty_triage": ("Mass casualty triage", [
        "Confirm scene safety before entering.",
        "Quickly sort patients by urgency using airway, breathing, circulation, consciousness, and ability to walk.",
        "Control life-threatening bleeding first when possible.",
        "Tag or record triage categories and reassess regularly.",
        "Coordinate transport so critical patients reach appropriate care first.",
    ]),
    "infection_prevention": ("Infection prevention", [
        "Perform hand hygiene frequently.",
        "Use PPE appropriate to the risk.",
        "Separate suspected infectious cases when possible.",
        "Clean and disinfect high-touch surfaces and equipment.",
        "Handle waste and sharps safely and follow local infection-control guidance.",
    ]),
    "emergency_hospital_setup": ("Emergency hospital setup", [
        "Choose a safe accessible site with space for triage, treatment, isolation, logistics, and staff rest.",
        "Set up patient flow from entry to triage, treatment, observation, referral, or discharge.",
        "Ensure water, sanitation, electricity, lighting, communications, and waste management.",
        "Prepare medical supplies, PPE, records, and referral/ambulance links.",
        "Coordinate staffing, security, infection prevention, and command structure.",
    ]),
    "refugee_registration": ("Refugee registration", [
        "Set up a safe clearly marked registration point with crowd management.",
        "Identify urgent needs first, including separated children, medical cases, older people, pregnant women, and people with disabilities.",
        "Collect only minimum necessary data and protect personal information.",
        "Explain why data is collected and how people can access services.",
        "Refer protection concerns through confidential pathways.",
    ]),
    "food_distribution_guidelines": ("Food distribution guidelines", [
        "Communicate eligibility, ration size, schedule, location, and complaint channels before distribution.",
        "Organize safe entry, waiting, collection, and exit routes.",
        "Prioritize access for vulnerable groups.",
        "Prevent overcrowding with time slots, barriers, shade, water, and crowd monitors.",
        "Record distributions and investigate complaints or diversion risks.",
    ]),
    "humanitarian_protection": ("Humanitarian protection", [
        "Identify safety risks affecting children, women, older people, people with disabilities, and marginalized groups.",
        "Prioritize dignity, consent, confidentiality, and survivor-centred support.",
        "Create confidential referral pathways for protection, health, legal, and psychosocial services.",
        "Avoid public questioning about violence or abuse.",
        "Use trained interpreters and do not use children as interpreters.",
    ]),
    "emergency_shelter_procedures": ("Emergency shelter procedures", [
        "Select safe sites away from hazards where possible.",
        "Provide access to water, sanitation, lighting, health services, and information.",
        "Arrange spaces to support privacy, safety, and family unity.",
        "Identify people with specific needs and adapt shelter support.",
        "Coordinate with local authorities and affected communities.",
    ]),
    "camp_management": ("Camp management", [
        "Establish clear site governance, information sharing, and complaint channels.",
        "Coordinate shelter, WASH, food, health, protection, education, and logistics services.",
        "Map the site and maintain safe access routes.",
        "Monitor population changes and priority needs.",
        "Involve residents in decisions and address protection risks quickly.",
    ]),
}
