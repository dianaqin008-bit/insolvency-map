"""The regions the project covers, in one place so every file agrees."""

CANADA = "Canada"

# East to west, the order the Office of the Superintendent of Bankruptcy uses.
PROVINCES = [
    "Newfoundland and Labrador",
    "Prince Edward Island",
    "Nova Scotia",
    "New Brunswick",
    "Quebec",
    "Ontario",
    "Manitoba",
    "Saskatchewan",
    "Alberta",
    "British Columbia",
]

# The three territories are left out on purpose. They file a handful of
# insolvencies a month (often zero), so a per-capita rate there swings wildly,
# and Nunavut only exists as a separate region from April 1999. Their filings
# are still inside the Canada total.
REGIONS = [CANADA] + PROVINCES
