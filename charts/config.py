"""
Configuration for Roblox Charts extraction pipeline.

Contains all constants: API URLs, charts definitions, device types, and country codes.
"""

# =============================================================================
# API Endpoints
# =============================================================================

CHARTS_API_URL = "https://apis.roblox.com/explore-api/v1/get-sort-content"
GAMES_API_URL = "https://games.roblox.com/v1/games"

# =============================================================================
# Rate Limiting (requests per second)
# =============================================================================

CHARTS_RATE_LIMIT = 1.0  # Conservative - adjust after empirical testing
GAMES_RATE_LIMIT = 2.0   # Games API is more lenient with batching

# =============================================================================
# Charts Configuration
# Maps sortId -> (gameSetTargetId, display_name)
# =============================================================================

CHARTS = {
    # Main Charts (10)
    "top-playing-now": (671, "Top Playing Now"),
    "top-paid-access": (669, "Top Paid Access"),
    "top-rated": (670, "Top Rated"),
    "top-trending": (238, "Top Trending"),
    "up-and-coming": (239, "Up-and-Coming"),
    "fun-with-friends": (222, "Fun With Friends"),
    "top-revisited": (237, "Top Revisited"),
    "top-earning": (241, "Top Earning"),
    "most-popular": (223, "Most Popular"),

    # Genre Charts (14)
    "trending-in-rpg": (658, "Trending in RPG"),
    "trending-in-sports-and-racing": (664, "Trending in Sports & Racing"),
    "trending-in-shooter": (660, "Trending in Shooter"),
    "trending-in-action": (651, "Trending in Action"),
    "trending-in-adventure": (652, "Trending in Adventure"),
    "trending-in-entertainment": (654, "Trending in Entertainment"),
    "trending-in-obby-and-platformer": (655, "Trending in Obby & Platformer"),
    "trending-in-party-and-casual": (656, "Trending in Party & Casual"),
    "trending-in-puzzle": (657, "Trending in Puzzle"),
    "trending-in-roleplay-and-avatar-sim": (659, "Trending in Roleplay & Avatar Sim"),
    "trending-in-shopping": (661, "Trending in Shopping"),
    "trending-in-simulation": (662, "Trending in Simulation"),
    "trending-in-strategy": (665, "Trending in Strategy"),
    "trending-in-survival": (666, "Trending in Survival"),
}

# Common gameSetTypeId for all charts
GAME_SET_TYPE_ID = 23

# =============================================================================
# Devices
# Tuple of (api_value, display_name)
# =============================================================================

DEVICES = [
    ("all", "All Devices"),
    # ("low_end_phone", "Entry-level Phone"),
    ("high_end_phone", "Standard Phone"),
    # ("low_end_tablet", "Entry-level Tablet"),
    ("high_end_tablet", "Standard Tablet"),
    ("computer", "Computer"),
    # ("console", "Console"),
    # ("vr", "VR"),
]

# =============================================================================
# Countries
# Tuple of (country_code, display_name)
# =============================================================================

# Active countries (11): Western first-world markets
COUNTRIES = [
    ("all", "All Locations"),
    # ("af", "Afghanistan"),
    # ("ax", "Aland Islands"),
    # ("al", "Albania"),
    # ("dz", "Algeria"),
    # ("as", "American Samoa"),
    # ("ad", "Andorra"),
    # ("ao", "Angola"),
    # ("ai", "Anguilla"),
    # ("aq", "Antarctica"),
    # ("ag", "Antigua and Barbuda"),
    # ("ar", "Argentina"),
    # ("am", "Armenia"),
    # ("aw", "Aruba"),
    # ("ac", "Ascension Island"),
    ("au", "Australia"),
    ("at", "Austria"),
    # ("az", "Azerbaijan"),
    # ("bs", "Bahamas"),
    # ("bh", "Bahrain"),
    # ("bd", "Bangladesh"),
    # ("bb", "Barbados"),
    # ("by", "Belarus"),
    ("be", "Belgium"),
    # ("bz", "Belize"),
    # ("bj", "Benin"),
    # ("bm", "Bermuda"),
    # ("bt", "Bhutan"),
    # ("bo", "Bolivia"),
    # ("bq", "Bonaire, Saint Eustatius and Saba"),
    # ("ba", "Bosnia and Herzegovina"),
    # ("bw", "Botswana"),
    # ("bv", "Bouvet Island"),
    ("br", "Brazil"),
    # ("io", "British Indian Ocean Territory"),
    # ("bn", "Brunei Darussalam"),
    # ("bg", "Bulgaria"),
    # ("bf", "Burkina Faso"),
    # ("bi", "Burundi"),
    # ("kh", "Cambodia"),
    # ("cm", "Cameroon"),
    ("ca", "Canada"),
    # ("cv", "Cape Verde"),
    # ("ky", "Cayman Islands"),
    # ("cf", "Central African Republic"),
    # ("td", "Chad"),
    # ("cl", "Chile"),
    # ("cx", "Christmas Island"),
    # ("cc", "Cocos Islands"),
    # ("co", "Colombia"),
    # ("km", "Comoros"),
    # ("cg", "Congo"),
    # ("cd", "Congo (DRC)"),
    # ("ck", "Cook Islands"),
    # ("cr", "Costa Rica"),
    # ("hr", "Croatia"),
    # ("cu", "Cuba"),
    # ("cw", "Curacao"),
    # ("cy", "Cyprus"),
    # ("cz", "Czech Republic"),
    ("dk", "Denmark"),
    # ("dj", "Djibouti"),
    # ("dm", "Dominica"),
    # ("do", "Dominican Republic"),
    # ("ec", "Ecuador"),
    # ("eg", "Egypt"),
    # ("sv", "El Salvador"),
    # ("gq", "Equatorial Guinea"),
    # ("er", "Eritrea"),
    # ("ee", "Estonia"),
    # ("et", "Ethiopia"),
    # ("fk", "Falkland Islands (Malvinas)"),
    # ("fo", "Faroe Islands"),
    # ("fj", "Fiji"),
    # ("fi", "Finland"),
    ("fr", "France"),
    # ("gf", "French Guiana"),
    # ("pf", "French Polynesia"),
    # ("tf", "French Southern Territories"),
    # ("ga", "Gabon"),
    # ("gm", "Gambia"),
    # ("ge", "Georgia"),
    ("de", "Germany"),
    # ("gh", "Ghana"),
    # ("gi", "Gibraltar"),
    # ("gr", "Greece"),
    # ("gl", "Greenland"),
    # ("gd", "Grenada"),
    # ("gp", "Guadeloupe"),
    # ("gu", "Guam"),
    # ("gt", "Guatemala"),
    # ("gg", "Guernsey"),
    # ("gn", "Guinea"),
    # ("gw", "Guinea-Bissau"),
    # ("gy", "Guyana"),
    # ("ht", "Haiti"),
    # ("hm", "Heard Island and the McDonald Islands"),
    # ("va", "Holy See"),
    # ("hn", "Honduras"),
    # ("hk", "Hong Kong"),
    # ("hu", "Hungary"),
    # ("is", "Iceland"),
    # ("in", "India"),
    # ("id", "Indonesia"),
    # ("ir", "Iran"),
    # ("iq", "Iraq"),
    ("ie", "Ireland"),
    # ("im", "Isle of Man"),
    # ("il", "Israel"),
    ("it", "Italy"),
    # ("ci", "Ivory Coast"),
    # ("jm", "Jamaica"),
    ("jp", "Japan"),
    # ("je", "Jersey"),
    # ("jo", "Jordan"),
    # ("kz", "Kazakhstan"),
    # ("ke", "Kenya"),
    # ("ki", "Kiribati"),
    # ("kr", "South Korea"),
    # ("xk", "Kosovo"),
    # ("kw", "Kuwait"),
    # ("kg", "Kyrgyzstan"),
    # ("la", "Laos"),
    # ("lv", "Latvia"),
    # ("lb", "Lebanon"),
    # ("ls", "Lesotho"),
    # ("lr", "Liberia"),
    # ("ly", "Libya"),
    # ("li", "Liechtenstein"),
    # ("lt", "Lithuania"),
    # ("lu", "Luxembourg"),
    # ("mo", "Macao"),
    # ("mk", "Macedonia"),
    # ("mg", "Madagascar"),
    # ("mw", "Malawi"),
    # ("my", "Malaysia"),
    # ("mv", "Maldives"),
    # ("ml", "Mali"),
    # ("mt", "Malta"),
    # ("mh", "Marshall Islands"),
    # ("mq", "Martinique"),
    # ("mr", "Mauritania"),
    # ("mu", "Mauritius"),
    # ("yt", "Mayotte"),
    # ("mx", "Mexico"),
    # ("fm", "Micronesia"),
    # ("md", "Moldova"),
    # ("mc", "Monaco"),
    # ("mn", "Mongolia"),
    # ("me", "Montenegro"),
    # ("ms", "Montserrat"),
    # ("ma", "Morocco"),
    # ("mz", "Mozambique"),
    # ("mm", "Myanmar"),
    # ("na", "Namibia"),
    # ("nr", "Nauru"),
    # ("np", "Nepal"),
    ("nl", "Netherlands"),
    # ("an", "Netherlands Antilles"),
    # ("nc", "New Caledonia"),
    ("nz", "New Zealand"),
    # ("ni", "Nicaragua"),
    # ("ne", "Niger"),
    # ("ng", "Nigeria"),
    # ("nu", "Niue"),
    # ("nf", "Norfolk Island"),
    # ("mp", "Northern Mariana Islands"),
    # ("no", "Norway"),
    # ("om", "Oman"),
    # ("pk", "Pakistan"),
    # ("pw", "Palau"),
    # ("ps", "Palestine"),
    # ("pa", "Panama"),
    # ("pg", "Papua New Guinea"),
    # ("py", "Paraguay"),
    # ("pe", "Peru"),
    ("ph", "Philippines"),
    # ("pn", "Pitcairn Islands"),
    ("pl", "Poland"),
    ("pt", "Portugal"),
    ("pr", "Puerto Rico"),
    # ("qa", "Qatar"),
    # ("re", "Reunion"),
    # ("ro", "Romania"),
    # ("ru", "Russian Federation"),
    # ("rw", "Rwanda"),
    # ("bl", "Saint Barthelemy"),
    # ("sh", "Saint Helena, Ascension and Tristan da Cunha"),
    # ("kn", "Saint Kitts and Nevis"),
    # ("lc", "Saint Lucia"),
    # ("mf", "Saint Martin"),
    # ("pm", "Saint Pierre and Miquelon"),
    # ("vc", "Saint Vincent and the Grenadines"),
    # ("ws", "Samoa"),
    # ("sm", "San Marino"),
    # ("st", "Sao Tome and Principe"),
    # ("sa", "Saudi Arabia"),
    # ("sn", "Senegal"),
    # ("rs", "Serbia"),
    # ("sc", "Seychelles"),
    # ("sl", "Sierra Leone"),
    ("sg", "Singapore"),
    # ("sx", "Sint Maarten"),
    # ("sk", "Slovakia"),
    # ("si", "Slovenia"),
    # ("sb", "Solomon Islands"),
    # ("so", "Somalia"),
    # ("za", "South Africa"),
    # ("gs", "South Georgia and the South Sandwich Islands"),
    # ("ss", "South Sudan"),
    ("es", "Spain"),
    # ("lk", "Sri Lanka"),
    # ("sd", "Sudan"),
    # ("sr", "Suriname"),
    # ("sj", "Svalbard and Jan Mayen"),
    # ("sz", "Eswatini"),
    # ("se", "Sweden"),
    # ("ch", "Switzerland"),
    # ("sy", "Syria"),
    # ("tw", "Taiwan"),
    # ("tj", "Tajikistan"),
    # ("tz", "Tanzania"),
    # ("th", "Thailand"),
    # ("tl", "Timor-leste"),
    # ("tg", "Togo"),
    # ("tk", "Tokelau"),
    # ("to", "Tonga"),
    # ("tt", "Trinidad and Tobago"),
    # ("tn", "Tunisia"),
    # ("tr", "Turkiye"),
    # ("tm", "Turkmenistan"),
    # ("tc", "Turks and Caicos Islands"),
    # ("tv", "Tuvalu"),
    # ("ug", "Uganda"),
    # ("ua", "Ukraine"),
    # ("ae", "United Arab Emirates"),
    ("gb", "United Kingdom"),
    ("us", "United States"),
    ("um", "United States Minor Outlying Islands"),
    # ("uy", "Uruguay"),
    # ("uz", "Uzbekistan"),
    # ("vu", "Vanuatu"),
    # ("ve", "Venezuela"),
    ("vn", "Vietnam"),
    # ("vg", "British Virgin Islands"),
    ("vi", "U.S. Virgin Islands"),
    # ("wf", "Wallis and Futuna"),
    # ("eh", "Western Sahara"),
    # ("ye", "Yemen"),
    # ("zm", "Zambia"),
    # ("zw", "Zimbabwe"),
]

# =============================================================================
# HTTP Headers
# =============================================================================

DEFAULT_HEADERS = {
    "accept": "application/json",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}

# =============================================================================
# Batching Configuration
# =============================================================================

GAMES_BATCH_SIZE = 50  # Max IDs per games API request (API rejects >50)

# =============================================================================
# Helper Functions
# =============================================================================

def get_chart_target_id(sort_id: str) -> int:
    """Get gameSetTargetId for a chart."""
    return CHARTS[sort_id][0]


def get_chart_display_name(sort_id: str) -> str:
    """Get display name for a chart."""
    return CHARTS[sort_id][1]


def get_device_display_name(device_code: str) -> str:
    """Get display name for a device."""
    for code, name in DEVICES:
        if code == device_code:
            return name
    return device_code


def get_country_display_name(country_code: str) -> str:
    """Get display name for a country."""
    for code, name in COUNTRIES:
        if code == country_code:
            return name
    return country_code


# =============================================================================
# Scope Calculations
# =============================================================================

TOTAL_CHARTS = len(CHARTS)  # 24
TOTAL_DEVICES = len(DEVICES)  # 8
TOTAL_COUNTRIES = len(COUNTRIES)  # 250
TOTAL_COMBINATIONS = TOTAL_CHARTS * TOTAL_DEVICES * TOTAL_COUNTRIES  # 48,000
