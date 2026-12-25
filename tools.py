from langchain_core.tools import tool


@tool
def build_skincare_routine(skin_type: str, main_concern: str) -> str:
    """
    Builds a practical AM and PM skincare routine tailored to a user's skin type
    and main concern.
    Example: skin_type = "oily", main_concern = "acne"
    """
    st = skin_type.lower().strip()
    concern = main_concern.lower().strip()

    if "oily" in st or "acne" in st:
        cleanser = "Gentle foaming gel cleanser (fragrance-free)"
        moisturizer = "Lightweight oil-free gel moisturizer (ceramides + niacinamide)"
    elif "dry" in st:
        cleanser = "Hydrating cream or milk cleanser"
        moisturizer = "Rich barrier-repair cream (ceramides, glycerin, hyaluronic acid)"
    elif "sensitive" in st:
        cleanser = "Ultra-gentle non-foaming syndet cleanser"
        moisturizer = "Soothing fragrance-free ceramide lotion"
    else:
        cleanser = "Balanced gentle gel cleanser"
        moisturizer = "Lightweight hydrating lotion (ceramides + hyaluronic acid)"

    if "acne" in concern or "pimple" in concern or "blackhead" in concern:
        am_active = "Niacinamide 4%-5% serum (controls oil & calms redness)"
        pm_active = "Salicylic Acid 2% (2-3x/week) OR Adapalene 0.1% (start 2x/week over moisturizer)"
        note = "Introduce only ONE active at a time. Never pick pimples and change pillowcases every 2-3 days."
    elif "dark" in concern or "spot" in concern or "pigment" in concern or "dull" in concern:
        am_active = "Vitamin C 10%-15% serum (brightening + antioxidant boost)"
        pm_active = "Azelaic Acid 10% (fades marks gently) or mild retinoid 2-3x/week"
        note = "Dark spots only fade if you wear SPF 50+ consistently every morning."
    elif "oil" in concern or "pore" in concern or "texture" in concern:
        am_active = "Niacinamide 5% serum"
        pm_active = "Salicylic Acid (BHA 2%) 2-4x/week to clear pores"
        note = "Avoid over-washing — stripping oil actually makes skin produce more sebum."
    elif "eye" in concern or "circle" in concern:
        am_active = "Caffeine under-eye serum + cold compress for 1-2 minutes"
        pm_active = "Gentle hydrating eye cream or plain moisturizer tapped lightly"
        note = "Prioritize 7-9 hours of sleep, hydration, and avoid rubbing your eyes."
    else:
        am_active = "Niacinamide 2%-5% serum (optional for smoothness & glow)"
        pm_active = "Gentle retinoid (adapalene/retinol) 2x/week after mastering the base routine"
        note = "Consistency for 8-12 weeks beats complicated 10-step routines every single time."

    return (
        f"Custom Routine ({skin_type.title()} skin · Focus: {main_concern.title()})\n"
        f"AM:\n"
        f"1. Cleanse: {cleanser} (or lukewarm water rinse if very dry)\n"
        f"2. Treat: {am_active}\n"
        f"3. Moisturize: {moisturizer}\n"
        f"4. Protect: Broad-spectrum SPF 50+ (2 finger lengths for face & neck)\n\n"
        f"PM:\n"
        f"1. Cleanse: {cleanser} (wash off sunscreen & oil thoroughly)\n"
        f"2. Treat: {pm_active}\n"
        f"3. Moisturize: {moisturizer}\n"
        f"4. Lips: Plain petrolatum or shea balm\n\n"
        f"Pro Tip: {note}"
    )


@tool
def recommend_haircut(face_shape: str, hair_type: str) -> str:
    """
    Recommends flattering haircuts, styling products, and grooming pairings
    based on face shape (oval, square, round, diamond, heart, oblong) and
    hair type (straight, wavy, curly, thinning).
    """
    shape = face_shape.lower().strip()
    ht = hair_type.lower().strip()

    styles = {
        "oval": (
            "Textured crop, modern quiff, classic side part, slick back, or medium curtains.",
            "Clean short stubble (3-5mm) or clean-shaven both frame oval faces well."
        ),
        "square": (
            "Textured quiff, buzz cut, crew cut, classic side part, or short textured fringe.",
            "Light stubble softens or accentuates strong angles; keep cheek lines crisp."
        ),
        "round": (
            "High/mid fade with textured top, pompadour, faux hawk, or angular side part (add height, keep sides tight).",
            "Short boxed beard or defined stubble adds vertical length and sharpens the jawline."
        ),
        "diamond": (
            "Textured fringe, messy curtains, side-swept flow, or medium layered style (keep slight width on sides/temples).",
            "Light stubble or neatly trimmed short beard balances narrower chin width."
        ),
        "heart": (
            "Side-swept fringe, medium curtains, textured crop, or medium flow (softens wider forehead).",
            "Short beard or clean stubble adds visual balance to the lower third."
        ),
        "oblong": (
            "Textured fringe, crew cut, side part, or medium layers with side volume (avoid towering height).",
            "Avoid long pointed beards; stick to clean-shaven or tight 2-3mm stubble."
        ),
        "long": (
            "Textured fringe, crew cut, side part, or medium layers with side volume (avoid towering height).",
            "Avoid long pointed beards; stick to clean-shaven or tight 2-3mm stubble."
        ),
    }

    cuts, beard = styles.get(
        shape,
        (
            "Textured crop, mid taper fade, or medium side-parted flow — safe, universally sharp picks.",
            "Well-lined short stubble (3-5mm) with a clean neckline usually flatters most faces."
        )
    )

    if "curly" in ht or "coily" in ht:
        product = "Sulfate-free wash (1-2x/week), rich conditioner, curl-defining cream, air-dry or diffuse low."
    elif "wavy" in ht:
        product = "Leave-in conditioner + light matte paste or sea salt spray to enhance natural texture."
    elif "thin" in ht:
        product = "Keep hair shorter/textured with matte texture powder; skip heavy shiny gels."
    else:
        product = "Sea salt spray on damp hair + matte clay or texture powder for natural grit and volume."

    return (
        f"Face Shape: {face_shape.title()} | Hair Type: {hair_type.title()}\n"
        f"- Best Haircuts: {cuts}\n"
        f"- Styling Routine: {product}\n"
        f"- Facial Hair Pairing: {beard}"
    )


@tool
def get_debloat_checklist(timeframe: str) -> str:
    """
    Returns an evidence-based, safe debloating and sharp-look checklist.
    Timeframe examples: 'morning', 'daily', 'event' (24-hour prep).
    """
    tf = timeframe.lower().strip()

    if "morning" in tf or "quick" in tf:
        return (
            "10-Minute Morning Debloat Reset:\n"
            "- Splash face with cold water for 30s or glide a wrapped ice roller gently for 2-3 min\n"
            "- Drink 500ml plain water immediately after waking\n"
            "- Brush teeth + tongue scrape + lip balm\n"
            "- Do 2 sets of 10 gentle chin tucks & roll shoulders back for posture\n"
            "- Light AM skincare + SPF 50+ (avoid heavy greasy creams that add shine)"
        )
    if "event" in tf or "24" in tf or "date" in tf or "photo" in tf:
        return (
            "24-Hour Sharp-Look / Pre-Event Prep:\n"
            "- Keep sodium moderate; skip late-night fast food, instant noodles, and alcohol\n"
            "- Drink 2.5-3L water evenly through the day (don't chug right before sleep)\n"
            "- Add potassium-rich foods: banana, coconut water, spinach, or potato\n"
            "- Get a full 8 hours of sleep (slightly elevated pillow helps reduce morning puffiness)\n"
            "- Morning of: cold water splash, fresh neckline/brow cleanup, clean fitted outfit, 2-3 sprays of fragrance"
        )
    return (
        "Daily Debloat & Facial Definition Checklist:\n"
        "- Water: 2.5-3.5L consistently daily\n"
        "- Electrolytes: Keep junk sodium low & eat potassium-rich whole foods\n"
        "- Sleep: 7-9 hours at a consistent schedule\n"
        "- Posture: Eye-level screens, shoulders back, nasal breathing at rest\n"
        "- Movement: 8k-10k daily steps + sweat session 3-5x/week\n"
        "- Long-term lever: Sustainable lean body fat range sharpens cheekbones & jawline naturally"
    )


@tool
def calculate_glowup_plan(goal: str, budget: str) -> str:
    """
    Creates a structured 30-day looksmaxxing (softmaxxing) roadmap tailored
    to a primary goal (skin, jawline, hair, physique, style, or full glow-up)
    and budget level (student/budget, moderate, premium).
    """
    g = goal.lower().strip()
    b = budget.lower().strip()

    if "budget" in b or "student" in b or "low" in b or "free" in b:
        budget_tip = "Stick to pharmacy basics (gentle cleanser, simple moisturizer, affordable SPF 50+), home workouts/calisthenics, whole foods (eggs, dal, curd, oats), and clean fitted basics."
    elif "premium" in b or "high" in b:
        budget_tip = "Add a barber consultation every 3 weeks, tailored essentials, dermatologist check-in for custom retinoids, a signature fragrance, and structured gym programming."
    else:
        budget_tip = "Invest in solid SPF 50+ + one targeted active, regular quality haircuts, high-protein whole-food diet, well-fitted neutral wardrobe, and a fresh daily fragrance."

    if "skin" in g:
        plan = (
            "Week 1: Nail gentle cleanser + moisturizer + SPF 50+ daily.\n"
            "Week 2: Change pillowcases every 2-3 days; cut excess sugary junk.\n"
            "Week 3: Introduce ONE targeted active (niacinamide, BHA, or adapalene 2x/week).\n"
            "Week 4: Stay consistent, track photos in the same lighting, refine barrier hydration."
        )
    elif "jaw" in g or "debloat" in g or "face" in g:
        plan = (
            "Week 1: Hit 3L water daily, stop late-night high-sodium snacks, clean up brows & neckline.\n"
            "Week 2: Lock in 7.5-8.5 hrs sleep + daily chin tucks & nasal breathing awareness.\n"
            "Week 3: Dial in a mild 300-400 kcal deficit (if cutting) + high protein + 8k+ daily steps.\n"
            "Week 4: Review face-shape haircut & facial hair framing for maximum contrast."
        )
    elif "physique" in g or "body" in g or "gym" in g:
        plan = (
            "Week 1: Start 3-4 full-body/upper-lower workouts focusing on shoulders, lats & incline press.\n"
            "Week 2: Track protein (~1.6-2g/kg) and walk 8,000+ steps daily.\n"
            "Week 3: Apply progressive overload (add reps or small weight) + protect sleep.\n"
            "Week 4: Assess energy, waist measurement, posture, and adjust calories gently."
        )
    elif "hair" in g or "style" in g or "fit" in g:
        plan = (
            "Week 1: Identify your face shape and get a clean, tailored haircut.\n"
            "Week 2: Build a matte styling routine + fix eyebrow/nail/oral hygiene details.\n"
            "Week 3: Audit closet — keep pieces that fit cleanly in neutral colors (black, white, navy, beige, olive).\n"
            "Week 4: Add clean footwear + one simple watch + a fresh everyday fragrance."
        )
    else:
        plan = (
            "Week 1 (Foundation): Sleep 7.5-8.5h, 3L water, basic 3-step skincare + SPF 50+, tongue scrape & floss.\n"
            "Week 2 (Grooming): Face-shape haircut, clean brow stray hairs, crisp beard/stubble neckline, daily posture checks.\n"
            "Week 3 (Frame & Diet): 3-5 workouts/week (prioritize back/shoulders), high protein, cut late-night sodium bloat.\n"
            "Week 4 (Style & Contrast): Well-fitted neutral outfits, clean shoes, subtle fragrance, one targeted skincare active."
        )

    return (
        f"30-Day Hollow AI Roadmap (Goal: {goal.title()} · Budget: {budget.title()})\n\n"
        f"{plan}\n\n"
        f"Budget Strategy: {budget_tip}"
    )


@tool
def send_visual_guide(topic: str) -> str:
    """
    Triggers an inline visual reference chart/card inside the Hollow AI chat.
    Valid topics: 'skincare_layering', 'face_shapes', 'debloat_protocol', 'posture_alignment'.
    """
    t = topic.lower().strip()
    valid = {
        "skincare_layering": "Skincare AM/PM Layering Guide card attached in chat.",
        "face_shapes": "Face Shape & Haircut Reference chart attached in chat.",
        "debloat_protocol": "Debloat & Sharp-Face visual checklist card attached in chat.",
        "posture_alignment": "Head & Neck Posture Alignment diagram attached in chat.",
    }
    for key, msg in valid.items():
        if key in t or key.split("_")[0] in t:
            return f"VISUAL_TOPIC={key} | {msg}"
    return "VISUAL_TOPIC=none | No matching visual card found. Valid topics: skincare_layering, face_shapes, debloat_protocol, posture_alignment."