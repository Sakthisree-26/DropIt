"""
question_schema.py

Defines the INPUT SCHEMA per e-waste category.
"""

# fmt: off
CATEGORY_SCHEMA = {
    "Mobile": {
        "needs_photo": True,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Samsung", "required": True},
            {"key": "model",      "label": "Model Name",     "type": "text",   "placeholder": "e.g. Galaxy S23", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 2", "required": True},
        ],
        "description": "Smartphone / Feature Phone",
    },
    "Laptop": {
        "needs_photo": True,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Dell", "required": True},
            {"key": "model",      "label": "Model",          "type": "text",   "placeholder": "e.g. XPS 15", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 3", "required": True},
        ],
        "description": "Laptop / Notebook / Ultrabook",
    },
    "Television": {
        "needs_photo": True,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. LG", "required": True},
            {"key": "model",      "label": "Model (Optional)","type": "text",   "placeholder": "e.g. C2 OLED", "required": False},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 5", "required": True},
        ],
        "description": "LED / OLED / Smart TV",
    },
    "Washing Machine": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Whirlpool", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 8", "required": True},
        ],
        "description": "Washing Machine / Dryer",
    },
    "Microwave": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Panasonic", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 4", "required": True},
        ],
        "description": "Microwave Oven / OTG",
    },
    "Printer": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. HP", "required": True},
            {"key": "model",      "label": "Model (Optional)","type": "text",   "placeholder": "e.g. LaserJet Pro", "required": False},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 3", "required": True},
        ],
        "description": "Inkjet / Laser / Photo Printer",
    },
    "Keyboard": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Logitech", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 2", "required": True},
        ],
        "description": "Keyboard (PC / Mac / Mechanical)",
    },
    "Mouse": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Razer", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 1", "required": True},
        ],
        "description": "Computer Mouse / Trackpad",
    },
    "PCB": {
        "needs_photo": True,
        "fields": [
            {"key": "brand",      "label": "Brand (Optional)","type": "text",   "placeholder": "e.g. Intel", "required": False},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 4", "required": True},
        ],
        "description": "PCB / Circuit Board / Motherboard",
    },
    "Battery": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand (Optional)","type": "text",   "placeholder": "e.g. Exide", "required": False},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 3", "required": True},
        ],
        "description": "Battery (Phone / Laptop / UPS / Car)",
    },
    "Player": {
        "needs_photo": True,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Sony", "required": True},
            {"key": "model",      "label": "Model (Optional)","type": "text",   "placeholder": "e.g. PlayStation 5", "required": False},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 6", "required": True},
        ],
        "description": "DVD / Blu-Ray / Set-top Box / Gaming Console",
    },
}
